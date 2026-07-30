# API Documentation

## Base URL

- **Development**: `http://localhost:8000/api/v1`
- **Production**: Configured via environment variables

## Endpoints

### Health Check

#### `GET /health/health`
Liveness probe — confirms the process is running.

**Response** `200 OK`
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "services": {
    "api": "up"
  }
}
```

#### `GET /health/ready`
Readiness probe — checks dependent service connectivity.

**Response** `200 OK`
```json
{
  "status": "ready",
  "version": "0.1.0",
  "services": {
    "api": "up",
    "database": "pending",
    "redis": "pending"
  }
}
```

## Error Responses

All error responses follow a consistent format:

```json
{
  "detail": "Error description",
  "correlation_id": "uuid-for-tracing"
}
```

## Interactive Documentation

- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)
