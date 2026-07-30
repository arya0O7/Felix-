# Runbook: Security Incident

## Symptoms
- Unexpected API access patterns
- Unauthorized configuration changes
- Suspicious database queries

## Steps

### 1. Identify Scope
```bash
# Check recent audit logs
curl -s "http://localhost:8000/api/v1/audit/records?limit=50" | jq

# Check for unauthorized access
grep "401\|403" /var/log/hermes/access.log | tail -20
```

### 2. Rotate Credentials
```bash
# Rotate database password
docker exec hermes-postgres-prod psql -U hermes -c "ALTER USER hermes PASSWORD 'new_secure_password';"

# Update secrets
kubectl create secret generic hermes-secrets --from-literal=POSTGRES_PASSWORD=new_secure_password --dry-run=client -o yaml | kubectl apply -f -
```

### 3. Review Access
- Check all API keys in environment
- Review recent user activity in `UserModel`
- Check for any config changes in `ConfigVersionModel`

### 4. Contain
```bash
# If active attack: scale down to 0
kubectl scale deployment hermes-backend --replicas=0 -n hermes-x

# After investigation: restore
kubectl scale deployment hermes-backend --replicas=2 -n hermes-x
```

### 5. Report
- Document incident in `SystemAlertModel`
- Create audit record
- Notify security team
