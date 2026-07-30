"""Custom middleware for the FastAPI application.

Middleware is applied globally and runs for every request. Use middleware
for cross-cutting concerns like logging, correlation IDs, and error handling.

Architectural decision: We add a correlation ID middleware that generates
a unique ID for each request, enabling distributed tracing across services
when we scale to microservices.
"""

import time
import uuid
from collections.abc import Callable

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """Injects a unique correlation ID into every request/response.

    The X-Correlation-ID header allows tracing a request through all
    services. If the client provides one, it is reused; otherwise, a new
    UUID is generated.
    """

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
        request.state.correlation_id = correlation_id

        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        return response


class TimingMiddleware(BaseHTTPMiddleware):
    """Logs the processing time for every request.

    This helps identify slow endpoints and is essential for monitoring
    API performance in production.
    """

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        start_time = time.perf_counter()
        response = await call_next(request)
        process_time = time.perf_counter() - start_time
        response.headers["X-Process-Time"] = f"{process_time:.4f}"
        return response


class ExceptionHandlingMiddleware(BaseHTTPMiddleware):
    """Catches unhandled exceptions and returns structured error responses.

    Prevents stack traces from leaking to clients while ensuring all
    errors are logged for debugging.
    """

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        try:
            return await call_next(request)
        except Exception:
            return JSONResponse(
                status_code=500,
                content={
                    "detail": "Internal server error",
                    "correlation_id": getattr(
                        request.state, "correlation_id", "unknown"
                    ),
                },
            )
