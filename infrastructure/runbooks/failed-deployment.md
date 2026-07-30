# Runbook: Failed Deployment

## Symptoms
- New version failing health checks
- Rolling update stuck in pending
- 5xx errors after deployment

## Steps

### 1. Check Deployment Status
```bash
kubectl get deployment hermes-backend -n hermes-x
kubectl rollout status deployment/hermes-backend -n hermes-x
```

### 2. Rollback to Previous Version
```bash
kubectl rollout undo deployment/hermes-backend -n hermes-x
kubectl rollout status deployment/hermes-backend -n hermes-x
```

### 3. Verify Recovery
```bash
curl http://localhost:8000/api/v1/health/readiness | jq
curl http://localhost:8000/version | jq
```

### 4. Investigate Root Cause
```bash
kubectl logs -l app=hermes-backend -n hermes-x --tail=100
```

### 5. Fix and Redeploy
- Fix the issue in code
- Push to main branch
- CI/CD pipeline triggers new deployment
