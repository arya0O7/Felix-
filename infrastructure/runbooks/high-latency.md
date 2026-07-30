# Runbook: High Latency

## Symptoms
- API P95 latency exceeds 2s
- Event processing backlog growing
- Slow response times on dashboard

## Steps

### 1. Identify Bottleneck
```bash
# Check API latency
curl http://localhost:8000/api/v1/health/metrics | jq

# Check database slow queries
docker exec hermes-postgres-prod psql -U hermes -d hermes_x -c "
SELECT query, mean_exec_time, calls
FROM pg_stat_statements
ORDER BY mean_exec_time DESC LIMIT 10;"
```

### 2. Check Resource Usage
```bash
docker stats hermes-backend-prod
```

### 3. Scale if Needed
```bash
# Kubernetes
kubectl scale deployment hermes-backend --replicas=4 -n hermes-x

# Docker Compose
docker compose -f docker-compose.prod.yml up -d --scale backend=4
```

### 4. Clear Event Backlog
```bash
# Check queue depth
curl http://localhost:8000/api/v1/health/metrics | jq '.event_queue_depth'
```

### 5. Monitor Recovery
- Watch latency metrics in Grafana
- Verify event processing catches up
- Scale down when normal
