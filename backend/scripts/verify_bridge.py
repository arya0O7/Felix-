"""End-to-end verification over ASGI (the sandbox forbids binding TCP ports).

Exercises the real lifespan, the real auth dependency, and the real bridge —
only the socket layer is replaced.
"""

import asyncio
import sys

import httpx

sys.path.insert(0, "/Users/arya/Downloads/Hermes X/backend")
sys.path.insert(0, "/Users/arya/Downloads/Hermes X")

from omnitrader.api.server import app as omni_app

from app.main import app as hermes_app

OK, FAIL = "PASS", "FAIL"
results = []


def check(label, condition, detail=""):
    results.append((OK if condition else FAIL, label, detail))
    print(f"[{OK if condition else FAIL}] {label}" + (f" — {detail}" if detail else ""))


async def main():
    transport = httpx.ASGITransport(app=hermes_app)
    omni_transport = httpx.ASGITransport(app=omni_app)

    # Drive both lifespans, then talk to both apps over ASGI.
    async with (
        hermes_app.router.lifespan_context(hermes_app),
        omni_app.router.lifespan_context(omni_app),
        httpx.AsyncClient(transport=transport, base_url="http://hermes") as hx,
        httpx.AsyncClient(transport=omni_transport, base_url="http://omni") as ox,
    ):
        # --- 1. Health of both services ---
        r = await hx.get("/api/v1/health")
        check("hermes GET /api/v1/health -> 200", r.status_code == 200, str(r.status_code))

        r = await ox.get("/health")
        check("omnitrader GET /health -> 200", r.status_code == 200, str(r.status_code))

        # --- 2. Auth is enforced ---
        r = await hx.get("/api/v1/broker/status")
        check(
            "protected route without token -> 401",
            r.status_code == 401,
            str(r.status_code),
        )

        # --- 3. Token minting ---
        r = await hx.post("/api/v1/auth/token", json={"subject": "dev", "role": "admin"})
        check("POST /api/v1/auth/token -> 200", r.status_code == 200, str(r.status_code))
        body = r.json()
        token = body.get("access_token", "")
        check("token has 3 JWT segments", token.count(".") == 2)
        check(
            "token carries 15 dev permissions",
            len(body.get("permissions", [])) == 15,
            f"{len(body.get('permissions', []))}",
        )

        auth = {"Authorization": f"Bearer {token}"}

        # --- 4. Token unlocks protected routes ---
        r = await hx.get("/api/v1/broker/status", headers=auth)
        check("protected route with token -> 200", r.status_code == 200, str(r.status_code))

        r = await hx.get("/api/v1/graph/stats", headers=auth)
        check(
            "permission-gated route with token -> not 401/403",
            r.status_code not in (401, 403),
            str(r.status_code),
        )

        # --- 5. Bad token is rejected ---
        r = await hx.get("/api/v1/broker/status", headers={"Authorization": "Bearer garbage"})
        check("invalid token -> 401", r.status_code == 401, str(r.status_code))

        # --- 6. Bridge with OmniTrader NOT reachable (no server bound) ---
        r = await hx.get("/api/v1/omnitrader/portfolio", headers=auth)
        check(
            "bridge with peer down -> 503 (not 500)",
            r.status_code == 503,
            str(r.status_code),
        )
        detail = r.json().get("detail", {})
        check(
            "503 detail names the service url",
            isinstance(detail, dict) and "service_url" in detail,
            str(detail.get("service_url")),
        )

        r = await hx.get("/api/v1/omnitrader/health", headers=auth)
        check(
            "bridge health endpoint stays 200 when peer down",
            r.status_code == 200 and r.json().get("connected") is False,
            f"{r.status_code} connected={r.json().get('connected')}",
        )

        # Hermes X still healthy after the peer failure.
        r = await hx.get("/api/v1/health")
        check("hermes still healthy after peer failure", r.status_code == 200)

        # --- 7. Bridge wired to the live in-process OmniTrader ---
        from app.api.v1.endpoints import omnitrader as bridge_ep
        from app.omnitrader.client import OmniTraderClient

        live = OmniTraderClient(base_url="http://omni", timeout_seconds=30.0)
        await live._client.aclose()
        live._client = httpx.AsyncClient(
            transport=omni_transport, base_url="http://omni", timeout=30.0
        )
        bridge_ep.set_omnitrader_client(live)

        r = await hx.get("/api/v1/omnitrader/health", headers=auth)
        check(
            "bridge health with peer up -> connected",
            r.status_code == 200 and r.json().get("connected") is True,
            f"{r.status_code} {r.json()}",
        )

        r = await hx.get("/api/v1/omnitrader/portfolio", headers=auth)
        ok = r.status_code == 200
        check("bridge portfolio -> 200", ok, str(r.status_code))
        if ok:
            direct = (await ox.get("/api/portfolio")).json()
            check(
                "bridge payload matches OmniTrader direct call",
                r.json() == direct,
                f"keys={sorted(r.json())[:5]}",
            )

        r = await hx.get("/api/v1/omnitrader/journal?limit=3", headers=auth)
        check("bridge journal -> 200", r.status_code == 200, str(r.status_code))

        r = await hx.get("/api/v1/omnitrader/policies", headers=auth)
        check("bridge policies -> 200", r.status_code == 200, str(r.status_code))

        r = await hx.get("/api/v1/omnitrader/dashboard", headers=auth)
        check("bridge dashboard -> 200", r.status_code == 200, str(r.status_code))

        await live.aclose()

    print()
    failed = [r for r in results if r[0] == FAIL]
    print(f"{len(results) - len(failed)}/{len(results)} checks passed")
    if failed:
        for _, label, detail in failed:
            print(f"  FAILED: {label} — {detail}")
        return 1
    return 0


raise SystemExit(asyncio.run(main()))
