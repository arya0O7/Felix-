# Runbook: Broker Outage

## Symptoms
- `BROKER_CONNECTION_FAILED` alerts firing
- `ExecutionErrorLogModel` entries with `MT5ConnectionError`
- No new fills in `ExecutionOrderModel`
- Paper trading continues unaffected

## Impact
- Live order execution halted
- Paper trading unaffected
- Market data may still flow via mock provider

## Steps

### 1. Confirm Outage
```bash
# Check broker health
curl -s http://localhost:8000/api/v1/execution/status | jq

# Check recent errors
curl -s "http://localhost:8000/api/v1/execution/errors?limit=10" | jq
```

### 2. Switch to Paper Mode
```bash
# Disable live execution
curl -X PUT http://localhost:8000/api/v1/paper/flags/execution_enabled \
  -H "Content-Type: application/json" -d '{"enabled": false}'

# Verify paper mode active
curl -s http://localhost:8000/api/v1/paper/flags | jq
```

### 3. Cancel Pending Orders
```bash
# List pending orders
curl -s "http://localhost:8000/api/v1/execution/orders?status=submitted" | jq

# For each pending order_id:
curl -X POST "http://localhost:8000/api/v1/execution/orders/{order_id}/cancel"
```

### 4. Monitor Recovery
- Check MT5 connectivity: `curl http://localhost:8000/api/v1/execution/status`
- Wait for `broker_status: connected`
- Re-enable live execution when confirmed stable

### 5. Resume Live Trading
```bash
curl -X PUT http://localhost:8000/api/v1/paper/flags/execution_enabled \
  -H "Content-Type: application/json" -d '{"enabled": true}'
```

## Escalation
- If outage exceeds 30 minutes, notify operations lead
- If caused by broker maintenance, check scheduled windows in `MarketStatusModel`
