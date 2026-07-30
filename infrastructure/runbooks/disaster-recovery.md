# Runbook: Disaster Recovery

## Prerequisites
- Automated backups enabled (PostgreSQL WAL archiving)
- Backup location accessible
- Recovery time objective (RTO): 4 hours
- Recovery point objective (RPO): 1 hour

## Steps

### 1. Assess Damage
```bash
# Check database integrity
docker exec hermes-postgres-prod pg_isready -U hermes

# Check backup availability
ls -la /backups/postgres/
```

### 2. Restore Database
```bash
# Stop application
docker compose -f docker-compose.prod.yml stop backend

# Restore from latest backup
docker exec -i hermes-postgres-prod pg_restore -U hermes -d hermes_x < /backups/postgres/latest.dump

# Verify restoration
docker exec hermes-postgres-prod psql -U hermes -d hermes_x -c "SELECT COUNT(*) FROM graph_nodes;"
```

### 3. Restore Configuration
```bash
# Restore config versions
docker exec hermes-postgres-prod psql -U hermes -d hermes_x -c "
SELECT * FROM config_versions ORDER BY created_at DESC LIMIT 5;"
```

### 4. Restart Services
```bash
docker compose -f docker-compose.prod.yml up -d backend frontend
```

### 5. Verify Recovery
```bash
# Health check
curl http://localhost:8000/api/v1/health | jq

# Verify knowledge graph
curl http://localhost:8000/api/v1/graph/analytics/overview | jq

# Verify market intelligence
curl http://localhost:8000/api/v1/intelligence/stats | jq
```

### 6. Post-Recovery
- Run replay journal rebuild if needed
- Verify all connectors are healthy
- Document incident timeline
