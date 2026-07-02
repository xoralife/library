"""Logging utilities for admin operations."""

import logging
from datetime import datetime, timezone
from typing import Optional
from enum import Enum

# Configure logger
logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


class AdminActionStatus(str, Enum):
    """Status of admin action."""
    SUCCESS = "success"
    FAILED = "failed"
    INVALID_SECRET = "invalid_secret"
    DUPLICATE_EMAIL = "duplicate_email"
    DUPLICATE_USERNAME = "duplicate_username"
    VALIDATION_ERROR = "validation_error"
    DATABASE_ERROR = "database_error"
    UNKNOWN_ERROR = "unknown_error"


class AdminLogger:
    """Logger for admin registration attempts."""

    @staticmethod
    def log_admin_registration_attempt(
        email: str,
        ip_address: str,
        status: AdminActionStatus,
        reason: Optional[str] = None,
        username: Optional[str] = None
    ) -> None:
        """
        Log admin registration attempt without sensitive data.

        Args:
            email: Admin email (partial logging)
            ip_address: Client IP address
            status: Success/failure status
            reason: Optional reason for failure
            username: Optional username (if available)

        Note:
            Never logs password, secret key, or hashes
        """
        timestamp = datetime.now(timezone.utc).isoformat()

        # Mask email for privacy (show only domain)
        email_domain = email.split('@')[1] if '@' in email else 'unknown'
        email_masked = f"***@{email_domain}"

        # Build log message
        log_data = {
            "timestamp": timestamp,
            "action": "admin_registration_attempt",
            "email": email_masked,
            "ip_address": ip_address,
            "status": status.value,
            "username": username or "N/A",
        }

        if reason:
            log_data["reason"] = reason

        # Log based on status
        if status == AdminActionStatus.SUCCESS:
            logger.info(f"✓ Admin registration successful: {log_data}")
        else:
            logger.warning(f"✗ Admin registration failed: {log_data}")


class SecurityLogger:
    """Logger for security-related events."""

    @staticmethod
    def log_invalid_secret_attempt(ip_address: str, email: str) -> None:
        """Log invalid secret key attempt."""
        email_domain = email.split('@')[1] if '@' in email else 'unknown'
        logger.warning(
            f"⚠ Invalid admin secret key attempt from {ip_address} "
            f"for email ***@{email_domain}"
        )

    @staticmethod
    def log_suspicious_activity(
        ip_address: str,
        activity: str,
        details: Optional[str] = None
    ) -> None:
        """Log suspicious activity."""
        msg = f"⚠ Suspicious activity from {ip_address}: {activity}"
        if details:
            msg += f" - {details}"
        logger.warning(msg)
