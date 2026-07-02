"""Middleware for capturing client IP address."""

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware


class IPAddressMiddleware(BaseHTTPMiddleware):
    """Middleware to capture and store client IP address."""

    async def dispatch(self, request: Request, call_next):
        """Add client IP to request state."""
        # Try to get IP from X-Forwarded-For header (for proxies/load balancers)
        x_forwarded_for = request.headers.get("X-Forwarded-For")
        if x_forwarded_for:
            ip = x_forwarded_for.split(",")[0].strip()
        else:
            # Fallback to direct connection IP
            ip = request.client.host if request.client else "unknown"

        # Store IP in request state for access in route handlers
        request.state.client_ip = ip

        response = await call_next(request)
        return response
