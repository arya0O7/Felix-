# Runbook: Database Failure

## Symptoms
- `DATABASE_CONNECTION_FAILED` alerts
- 500 errors on API endpoints
- Health check status: degraded

## Impact
- All stateful operations halt
- Event processing continues in-memory until bus fills

## Steps

### 1. Confirm Outage
```bash
docker exec hermes-postgres-prod pg_isready -U hermes
```

### 2. Check Logs
```bash
docker logs hermes-postgres-prod --tail=50
```

### 3. Restart Database
```bash
docker compose -f docker-compose.prod.yml restart postgres
```

### 4. Verify Recovery
```bash
# Wait for health check
until docker exec hermes-postgres-prod pg_isready -U hermes; do sleep 2; done

# Verify app reconnects
curl http://localhost:8000/api/v1/health/ready | jq
```

### 5. Run Migrations if Needed
```bash
docker exec hermes-backend-prod alembic upgrade head
```
