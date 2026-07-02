"""Middleware package for the application."""

from app.middleware.ip_middleware import IPAddressMiddleware

__all__ = ["IPAddressMiddleware"]
