"""XM MT5 Broker Adapter — production-grade MetaTrader5 integration.

Uses MetaTrader5 Python package for real market data and trading.
All credentials come from environment variables — never hard-coded.
Server name may contain spaces (e.g., "XMGlobal-MT5 2").
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import os
from datetime import UTC, datetime, timedelta

from app.broker.connection_manager import ConnectionManager, ConnectionState
from app.broker.contracts.broker import (
    BrokerAccountInfo,
    BrokerConfig,
    BrokerHealth,
    BrokerMetrics,
    BrokerOrderRequest,
    BrokerOrderResult,
    BrokerPosition,
    BrokerSymbol,
    BrokerTick,
)
from app.broker.events import BrokerEventPublisher
from app.core.config import get_settings

logger = logging.getLogger(__name__)

# Try to import MetaTrader5 — gracefully degraded if not installed
try:
    import MetaTrader5 as mt5
    MT5_AVAILABLE = True
except ImportError:
    MT5_AVAILABLE = False
    logger.warning("MetaTrader5 package not installed. Using mock mode.")


class XMMT5Adapter:
    """XM MetaTrader 5 broker adapter.

    Connects to XM Demo/Real servers. Supports authentication, market data,
    order execution, position sync, and automatic reconnection with
    exponential backoff.

    NEVER logs or exposes credentials.
    """

    def __init__(self, event_publisher: BrokerEventPublisher) -> None:
        self._pub = event_publisher
        self.conn = ConnectionManager(event_publisher)
        self._config: BrokerConfig | None = None
        self._account: BrokerAccountInfo | None = None
        self._symbols: dict[str, BrokerSymbol] = {}
        self._last_tick: dict[str, BrokerTick] = {}
        self._total_orders = 0
        self._successful_orders = 0
        self._failed_orders = 0
        self._tick_count = 0
        self._mt5_initialized = False

    # --- Configuration ---

    def load_config_from_env(self) -> BrokerConfig:
        """Load broker config from application settings / environment.

        Prefers HERMES_-prefixed settings (HERMES_MT5_LOGIN, ...) so that
        backend/.env works; falls back to unprefixed MT5_* process env vars
        for backwards compatibility. Fails startup with a clear message if
        any required value is missing.
        """
        settings = get_settings()

        def resolve(prefixed: str, unprefixed: str) -> str:
            return str(getattr(settings, prefixed, "") or "").strip() or os.environ.get(unprefixed, "").strip()

        login_str = resolve("mt5_login", "MT5_LOGIN")
        password = getattr(settings, "mt5_password", "") or os.environ.get("MT5_PASSWORD", "")
        server = resolve("mt5_server", "MT5_SERVER")
        path = getattr(settings, "mt5_path", None) or os.environ.get("MT5_PATH")
        timeout_setting = getattr(settings, "mt5_timeout_ms", None)
        timeout_str = str(timeout_setting) if timeout_setting is not None else os.environ.get("MT5_TIMEOUT", "60000")
        reconnect_setting = getattr(settings, "mt5_reconnect_interval_ms", None)
        reconnect_str = (
            str(reconnect_setting)
            if reconnect_setting is not None
            else os.environ.get("MT5_RECONNECT_INTERVAL", "5000")
        )
        mode = str(getattr(settings, "broker_mode", "") or "") or os.environ.get("BROKER_MODE", "demo")

        errors = []
        if not login_str:
            errors.append("MT5_LOGIN missing")
        if not password:
            errors.append("MT5_PASSWORD missing")
        if not server:
            errors.append("MT5_SERVER missing")

        try:
            int(login_str)
        except (ValueError, TypeError):
            errors.append(f"MT5_LOGIN invalid: {login_str!r}")

        if errors:
            raise ValueError("Broker config errors: " + "; ".join(errors))

        self._config = BrokerConfig(
            login=int(login_str),
            password=password,
            server=server,
            path=path,
            timeout_ms=int(timeout_str),
            reconnect_interval_ms=int(reconnect_str),
            mode=mode,
        )
        # Zero out password reference immediately
        password = ""
        return self._config

    # --- Connection ---

    async def connect(self) -> bool:
        """Connect and authenticate with XM MT5 server."""
        if not self._config:
            self.load_config_from_env()

        cfg = self._config
        conn = self.conn

        conn.set_state(ConnectionState.CONNECTING)
        logger.info("Connecting to MT5 server: %s", cfg.server)

        try:
            if MT5_AVAILABLE:
                success = await self._mt5_connect(cfg)
            else:
                success = await self._mock_connect(cfg)

            if success:
                conn.set_state(ConnectionState.CONNECTED)
                await self._sync_account()
                await self._sync_symbols()
                await self._pub.publish_connected(cfg.login, cfg.server)
                return True
            else:
                conn.set_state(ConnectionState.AUTH_FAILED)
                return False
        except Exception as e:
            conn.set_state(ConnectionState.DISCONNECTED)
            await self._pub.publish_error(str(e))
            return False

    async def disconnect(self) -> bool:
        """Disconnect from MT5."""
        self.conn.stop_reconnect()
        if MT5_AVAILABLE and self._mt5_initialized:
            with contextlib.suppress(Exception):
                mt5.shutdown()
        self.conn.set_state(ConnectionState.DISCONNECTED)
        self._mt5_initialized = False
        await self._pub.publish_disconnected("shutdown")
        return True

    async def _mt5_connect(self, cfg: BrokerConfig) -> bool:
        """Real MetaTrader5 library connection."""
        if self._mt5_initialized:
            mt5.shutdown()
            self._mt5_initialized = False

        initialized = mt5.initialize(
            path=cfg.path,
            login=cfg.login,
            password=cfg.password,
            server=cfg.server,
            timeout=int(cfg.timeout_ms),
        )
        if not initialized:
            error = mt5.last_error()
            logger.error("MT5 initialize failed: %s", error)
            return False

        self._mt5_initialized = True
        authorized = mt5.login(
            login=cfg.login,
            password=cfg.password,
            server=cfg.server,
        )
        if not authorized:
            error = mt5.last_error()
            logger.error("MT5 login failed: %s", error)
            mt5.shutdown()
            self._mt5_initialized = False
            return False

        return True

    async def _mock_connect(self, cfg: BrokerConfig) -> bool:
        """Mock connection for development/testing."""
        logger.info("Mock MT5 connect: login=%d server=%s", cfg.login, cfg.server)
        await asyncio.sleep(0.1)
        return True

    # --- Account ---

    async def _sync_account(self) -> None:
        """Synchronize account info from broker."""
        if MT5_AVAILABLE and self._mt5_initialized:
            info = mt5.account_info()
            if info:
                self._account = BrokerAccountInfo(
                    login=info.login,
                    server=info.server,
                    balance=info.balance,
                    equity=info.equity,
                    margin=info.margin or 0.0,
                    margin_free=info.margin_free or 0.0,
                    margin_level=info.margin_level or 0.0,
                    profit=info.profit or 0.0,
                    currency=info.currency or "USD",
                    leverage=info.leverage or 100,
                    name=info.name or "",
                    is_demo="demo" in (info.server or "").lower(),
                )
        else:
            self._account = BrokerAccountInfo(
                login=self._config.login if self._config else 0,
                server=self._config.server if self._config else "mock",
                balance=100000.0, equity=100000.0, margin=0.0,
                margin_free=100000.0, margin_level=0.0, profit=0.0,
                is_demo=True,
            )

        if self._account:
            await self._pub.publish_account_updated(self._account.model_dump())

    async def get_account(self) -> BrokerAccountInfo | None:
        return self._account

    # --- Symbols ---

    async def _sync_symbols(self) -> None:
        """Discover and cache available symbols."""
        if MT5_AVAILABLE and self._mt5_initialized:
            symbols = mt5.symbols_get()
            if symbols:
                for s in symbols:
                    self._symbols[s.name] = BrokerSymbol(
                        name=s.name,
                        contract_size=s.trade_contract_size or 100000,
                        digits=s.digits or 5,
                        tick_size=s.trade_tick_size or 0.00001,
                        point_value=float(s.trade_tick_value) if hasattr(s, "trade_tick_value") and s.trade_tick_value else 1.0,
                        volume_min=float(s.volume_min) if hasattr(s, "volume_min") and s.volume_min else 0.01,
                        volume_max=float(s.volume_max) if hasattr(s, "volume_max") and s.volume_max else 100.0,
                        volume_step=float(s.volume_step) if hasattr(s, "volume_step") and s.volume_step else 0.01,
                        freeze_level=s.freeze_level or 0,
                        stop_level=s.stop_level or 0,
                        spread_raw=float(s.spread) if hasattr(s, "spread") and s.spread else 0.0,
                    )

    async def get_symbols(self) -> list[BrokerSymbol]:
        return list(self._symbols.values())

    # --- Market Data ---

    async def get_tick(self, symbol: str) -> BrokerTick | None:
        """Get latest tick for a symbol."""
        if MT5_AVAILABLE and self._mt5_initialized:
            tick = mt5.symbol_info_tick(symbol)
            if tick:
                bt = BrokerTick(
                    symbol=symbol,
                    bid=float(tick.bid),
                    ask=float(tick.ask),
                    last=float(tick.last),
                    volume=float(tick.volume or 0),
                    timestamp=datetime.fromtimestamp(tick.time, tz=UTC) if tick.time else datetime.now(UTC),
                )
                self._last_tick[symbol] = bt
                self._tick_count += 1
                return bt

        # Mock tick when MT5 unavailable
        import random
        base_prices = {"XAUUSD": 2400, "EURUSD": 1.08, "GBPUSD": 1.27, "USDJPY": 157.0,
                       "BTCUSD": 117000, "US30": 44000, "AUDUSD": 0.65, "USDCAD": 1.36}
        base = base_prices.get(symbol, 100.0)
        spread = base * 0.0001
        bid = base + (random.random() - 0.5) * base * 0.0003
        ask = bid + spread
        bt = BrokerTick(
            symbol=symbol, bid=round(bid, 5), ask=round(ask, 5),
            last=round(bid, 5), volume=random.randint(50, 500),
            timestamp=datetime.now(UTC),
        )
        self._last_tick[symbol] = bt
        self._tick_count += 1
        return bt

    def _mock_candles(self, symbol: str, timeframe: int, count: int) -> list[dict]:
        """Generate realistic mock candles for development when MT5 is unavailable."""
        import random
        base_prices = {"XAUUSD": 2400, "EURUSD": 1.08, "GBPUSD": 1.27, "USDJPY": 157.0,
                       "BTCUSD": 117000, "US30": 44000, "AUDUSD": 0.65, "USDCAD": 1.36}
        base = base_prices.get(symbol, 100.0)
        candles = []
        now = datetime.now(UTC)
        for i in range(count):
            t = now - timedelta(minutes=(count - i) * timeframe)
            drift = (random.random() - 0.48) * (base * 0.002)
            o = base + drift
            c = o + (random.random() - 0.48) * (base * 0.001)
            h = max(o, c) + random.random() * (base * 0.0005)
            lo = min(o, c) - random.random() * (base * 0.0005)
            candles.append({
                "symbol": symbol, "timeframe": str(timeframe),
                "timestamp": t.isoformat(),
                "open": round(o, 5), "high": round(h, 5),
                "low": round(lo, 5), "close": round(c, 5),
                "volume": random.randint(50, 2000),
            })
            base = c
        return candles

    async def get_candles(self, symbol: str, timeframe: int = 15,
                          count: int = 100) -> list[dict]:
        """Get historical candles from MT5."""
        if not (MT5_AVAILABLE and self._mt5_initialized):
            return self._mock_candles(symbol, timeframe, count)

        tf_map = {1: mt5.TIMEFRAME_M1, 5: mt5.TIMEFRAME_M5, 15: mt5.TIMEFRAME_M15,
                  30: mt5.TIMEFRAME_M30, 60: mt5.TIMEFRAME_H1, 240: mt5.TIMEFRAME_H4,
                  1440: mt5.TIMEFRAME_D1}
        mt5_tf = tf_map.get(timeframe, mt5.TIMEFRAME_M15)

        rates = mt5.copy_rates_from_pos(symbol, mt5_tf, 0, count)
        if rates is None:
            return []

        return [
            {"symbol": symbol, "timeframe": str(timeframe),
             "timestamp": datetime.fromtimestamp(r.time, tz=UTC).isoformat(),
             "open": r.open, "high": r.high, "low": r.low, "close": r.close,
             "volume": int(r.tick_volume) if hasattr(r, "tick_volume") and r.tick_volume else 0}
            for r in rates
        ]

    # --- Order Execution ---

    async def place_order(self, request: BrokerOrderRequest) -> BrokerOrderResult:
        """Place a trade order on MT5 with validation."""
        self._total_orders += 1

        if MT5_AVAILABLE and self._mt5_initialized:
            return await self._mt5_place_order(request)
        return await self._mock_place_order(request)

    async def _mt5_place_order(self, request: BrokerOrderRequest) -> BrokerOrderResult:
        """Place order using MetaTrader5 library."""
        order_type_map = {
            "buy": mt5.ORDER_TYPE_BUY,
            "sell": mt5.ORDER_TYPE_SELL,
            "buy_limit": mt5.ORDER_TYPE_BUY_LIMIT,
            "sell_limit": mt5.ORDER_TYPE_SELL_LIMIT,
            "buy_stop": mt5.ORDER_TYPE_BUY_STOP,
            "sell_stop": mt5.ORDER_TYPE_SELL_STOP,
        }
        mt5_type = order_type_map.get(request.order_type)
        if mt5_type is None:
            return BrokerOrderResult(
                ticket=0, order_id="", symbol=request.symbol,
                order_type=request.order_type, volume=request.volume,
                price=request.price or 0.0, stop_loss=request.stop_loss,
                take_profit=request.take_profit, status="rejected",
                error=f"Unknown order type: {request.order_type}",
                timestamp=datetime.now(UTC),
            )

        price = request.price or 0.0
        if request.order_type in ("buy", "sell") and not price:
            tick = await self.get_tick(request.symbol)
            if tick:
                price = tick.ask if request.order_type == "buy" else tick.bid

        sl = request.stop_loss or 0.0
        tp = request.take_profit or 0.0

        req = {
            "action": mt5.TRADE_ACTION_DEAL if request.order_type in ("buy", "sell") else mt5.TRADE_ACTION_PENDING,
            "symbol": request.symbol,
            "volume": request.volume,
            "type": mt5_type,
            "price": price,
            "sl": sl,
            "tp": tp,
            "deviation": 20,
            "magic": request.magic or 123456,
            "comment": request.comment or "Hermes X",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        if request.expiration:
            req["type_time"] = mt5.ORDER_TIME_SPECIFIED
            req["expiration"] = int(request.expiration.timestamp())

        result = mt5.order_send(req)
        if result is None:
            return BrokerOrderResult(
                ticket=0, order_id="", symbol=request.symbol,
                order_type=request.order_type, volume=request.volume,
                price=price, stop_loss=request.stop_loss,
                take_profit=request.take_profit, status="failed",
                error="MT5 returned None", timestamp=datetime.now(UTC),
            )

        if result.retcode != mt5.TRADE_RETCODE_DONE:
            self._failed_orders += 1
            return BrokerOrderResult(
                ticket=0, order_id="", symbol=request.symbol,
                order_type=request.order_type, volume=request.volume,
                price=price, stop_loss=request.stop_loss,
                take_profit=request.take_profit, status="rejected",
                error=str(result.retcode),
                timestamp=datetime.now(UTC),
            )

        self._successful_orders += 1
        order_result = BrokerOrderResult(
            ticket=result.order,
            order_id=f"mt5_{result.order}",
            symbol=request.symbol,
            order_type=request.order_type,
            volume=request.volume,
            price=float(result.price),
            stop_loss=request.stop_loss,
            take_profit=request.take_profit,
            status="filled",
            timestamp=datetime.now(UTC),
        )
        await self._pub.publish_order_filled(order_result.model_dump())
        return order_result

    async def _mock_place_order(self, request: BrokerOrderRequest) -> BrokerOrderResult:
        """Mock order placement for testing."""
        await asyncio.sleep(0.05)
        import random
        ticket = random.randint(1000000, 9999999)
        self._successful_orders += 1
        return BrokerOrderResult(
            ticket=ticket, order_id=f"mck_{ticket}",
            symbol=request.symbol, order_type=request.order_type,
            volume=request.volume,
            price=request.price or 100.0,
            stop_loss=request.stop_loss, take_profit=request.take_profit,
            status="filled", timestamp=datetime.now(UTC),
        )

    async def cancel_order(self, ticket: int) -> bool:
        """Cancel a pending order."""
        if MT5_AVAILABLE and self._mt5_initialized:
            req = {"action": mt5.TRADE_ACTION_REMOVE, "order": ticket}
            result = mt5.order_send(req)
            return result is not None and result.retcode == mt5.TRADE_RETCODE_DONE
        return True

    async def modify_position(self, ticket: int, sl: float | None = None,
                              tp: float | None = None) -> bool:
        """Modify SL/TP on an open position."""
        if MT5_AVAILABLE and self._mt5_initialized:
            req = {
                "action": mt5.TRADE_ACTION_SLTP,
                "position": ticket,
                "sl": sl or 0.0,
                "tp": tp or 0.0,
            }
            result = mt5.order_send(req)
            return result is not None and result.retcode == mt5.TRADE_RETCODE_DONE
        return True

    # --- Positions ---

    async def get_positions(self) -> list[BrokerPosition]:
        """Get all open positions from broker."""
        if MT5_AVAILABLE and self._mt5_initialized:
            positions = mt5.positions_get()
            if positions:
                return [
                    BrokerPosition(
                        ticket=p.ticket, symbol=p.symbol,
                        side="buy" if p.type == mt5.ORDER_TYPE_BUY else "sell",
                        volume=float(p.volume),
                        price_open=float(p.price_open),
                        price_current=float(p.price_current),
                        stop_loss=float(p.sl) if p.sl else None,
                        take_profit=float(p.tp) if p.tp else None,
                        profit=float(p.profit),
                        swap=float(p.swap) if hasattr(p, "swap") and p.swap else 0.0,
                        commission=float(p.commission) if hasattr(p, "commission") and p.commission else 0.0,
                        open_time=datetime.fromtimestamp(p.time, tz=UTC) if p.time else datetime.now(UTC),
                        comment=p.comment or "",
                        magic=p.magic or 0,
                    )
                    for p in positions
                ]
        return []

    # --- Health ---

    def get_health(self) -> BrokerHealth:
        """Get current broker health status."""
        return BrokerHealth(
            state=self.conn.state,
            connected_at=self.conn._connected_at if hasattr(self.conn, '_connected_at') else None,
            uptime_seconds=self.conn.uptime_seconds,
            reconnect_count=self.conn._reconnect_count if hasattr(self.conn, '_reconnect_count') else 0,
            last_error=self.conn._last_error if hasattr(self.conn, '_last_error') else None,
            symbols_available=len(self._symbols),
        )

    def get_metrics(self) -> BrokerMetrics:
        """Get broker performance metrics."""
        return BrokerMetrics(
            connection_state=self.conn.state.value if self.conn.state else "unknown",
            uptime_hours=self.conn.uptime_seconds / 3600 if self.conn.uptime_seconds else 0.0,
            reconnect_count=self.conn._reconnect_count if hasattr(self.conn, '_reconnect_count') else 0,
            total_orders=self._total_orders,
            successful_orders=self._successful_orders,
            failed_orders=self._failed_orders,
            tick_count=self._tick_count,
            last_tick_at=datetime.now(UTC) if self._tick_count > 0 else None,
        )

    async def resync(self) -> dict:
        """Full resync of account, symbols, positions, orders."""
        await self._sync_account()
        await self._sync_symbols()
        positions = await self.get_positions()
        return {
            "account_synced": self._account is not None,
            "symbols_count": len(self._symbols),
            "positions_count": len(positions),
        }
