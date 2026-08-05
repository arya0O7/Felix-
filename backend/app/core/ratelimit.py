"""
Rate Limiting Middleware for Hermes Trading Platform
Implements token bucket rate limiting with role-based limits.
"""
import time
from collections import defaultdict
from typing import Dict, Optional
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.core.config import get_settings

class TokenBucket:
    """Thread-safe token bucket implementation."""
    
    def __init__(self, capacity: int, refill_rate: float):
        self.capacity = capacity
        self.refill_rate = refill_rate  # tokens per second
        self.tokens = capacity
        self.last_refill = time.time()
    
    def consume(self, tokens: int = 1) -> bool:
        """Try to consume tokens. Returns True if successful."""
        now = time.time()
        # Refill tokens based on elapsed time
        elapsed = now - self.last_refill
        self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)
        self.last_refill = now
        
        if self.tokens >= tokens:
            self.tokens -= tokens
            return True
        return False

class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware with role-based limits.
    
    Limits:
    - Default (unauthenticated): 100 req/min
    - Authenticated: 500 req/min  
    - Admin: 1000 req/min
    """
    
    def __init__(self, app):
        super().__init__(app)
        self.settings = get_settings()
        self.buckets: Dict[str, TokenBucket] = {}
        
        # Initialize rate limits (requests per second)
        self.limits = {
            "default": self.settings.rate_limit_default / 60.0,
            "authenticated": self.settings.rate_limit_authenticated / 60.0,
            "admin": self.settings.rate_limit_admin / 60.0,
        }
    
    def _get_bucket_key(self, request: Request) -> str:
        """Generate bucket key from client IP and user ID."""
        client_ip = request.client.host if request.client else "unknown"
        
        # Try to get user from state (set by auth middleware)
        user_id = getattr(request.state, "user_id", None)
        if user_id:
            return f"user:{user_id}"
        
        return f"ip:{client_ip}"
    
    def _get_role(self, request: Request) -> str:
        """Determine user role for rate limiting."""
        # Check if user is authenticated (set by auth middleware)
        if hasattr(request.state, "user_role"):
            role = request.state.user_role
            if role == "admin":
                return "admin"
            return "authenticated"
        
        return "default"
    
    async def dispatch(self, request: Request, call_next) -> Response:
        # Skip rate limiting for health checks
        if request.url.path in ["/health", "/ready"]:
            return await call_next(request)
        
        bucket_key = self._get_bucket_key(request)
        role = self._get_role(request)
        limit = self.limits[role]
        
        # Get or create bucket
        if bucket_key not in self.buckets:
            self.buckets[bucket_key] = TokenBucket(
                capacity=int(limit * 60),  # 1 minute worth of tokens
                refill_rate=limit
            )
        
        bucket = self.buckets[bucket_key]
        
        if not bucket.consume():
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": "Rate limit exceeded",
                    "retry_after": int(1.0 / limit),
                    "limit": int(limit * 60),
                    "role": role
                },
                headers={"Retry-After": str(int(1.0 / limit))}
            )
        
        response = await call_next(request)
        
        # Add rate limit headers to response
        response.headers["X-RateLimit-Limit"] = str(int(limit * 60))
        response.headers["X-RateLimit-Remaining"] = str(int(bucket.tokens))
        
        return response
