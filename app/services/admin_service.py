"""Service for admin registration business logic."""

from typing import Optional, Tuple
import hmac
import hashlib
from sqlalchemy.orm import Session
from passlib.context import CryptContext

from app.core.config import settings
from app.core.exceptions import (
    InvalidAdminSecretKey,
    InvalidInput,
    ConfigurationError,
    DatabaseError,
    DuplicateEmail,
    DuplicateUsername,
)
from app.core.logging import AdminLogger, AdminActionStatus, SecurityLogger
from app.repositories.admin_repository import AdminRepository
from app.models.user import User


# Password context for hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class ValidationHelper:
    """Helper class for input validation."""

    @staticmethod
    def validate_email(email: str) -> Tuple[bool, Optional[str]]:
        """
        Validate email format.

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not email:
            return False, "Email cannot be empty"

        email = email.strip()
        if len(email) > 255:
            return False, "Email is too long (max 255 characters)"

        # Basic email validation
        if '@' not in email or '.' not in email.split('@')[1]:
            return False, "Invalid email format"

        return True, None

    @staticmethod
    def validate_username(username: str) -> Tuple[bool, Optional[str]]:
        """
        Validate username format.

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not username:
            return False, "Username cannot be empty"

        username = username.strip()

        if len(username) < 3:
            return False, "Username must be at least 3 characters"

        if len(username) > 100:
            return False, "Username must not exceed 100 characters"

        # Allow alphanumeric, underscore, and hyphen
        if not all(c.isalnum() or c in '_-' for c in username):
            return False, "Username can only contain letters, numbers, underscores, and hyphens"

        return True, None

    @staticmethod
    def validate_password(password: str) -> Tuple[bool, Optional[str]]:
        """
        Validate password strength.

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not password:
            return False, "Password cannot be empty"

        if len(password) < 8:
            return False, "Password must be at least 8 characters"

        if len(password) > 100:
            return False, "Password must not exceed 100 characters"

        return True, None

    @staticmethod
    def validate_name(name: str) -> Tuple[bool, Optional[str]]:
        """
        Validate full name.

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not name:
            return False, "Name cannot be empty"

        name = name.strip()

        if len(name) < 1:
            return False, "Name cannot be empty"

        if len(name) > 255:
            return False, "Name must not exceed 255 characters"

        return True, None

    @staticmethod
    def sanitize_input(value: str) -> str:
        """Sanitize string input by stripping whitespace."""
        if not isinstance(value, str):
            return str(value)
        return value.strip()


class SecretKeyManager:
    """Manager for admin secret key operations."""

    @staticmethod
    def hash_secret_key(secret_key: str) -> str:
        """
        Hash the admin secret key using PBKDF2 with SHA256.

        Args:
            secret_key: Plain text secret key

        Returns:
            Hashed secret key

        Note:
            Uses constant-time comparison for security.
        """
        # Use PBKDF2 for the secret key (different from password)
        salt = settings.ADMIN_SECRET_KEY.encode()[:32]  # Use config as salt
        hashed = hashlib.pbkdf2_hmac(
            'sha256',
            secret_key.encode('utf-8'),
            salt,
            100000,  # iterations
            dklen=32  # key length
        )
        return hashed.hex()

    @staticmethod
    def verify_secret_key(provided_key: str, expected_key: str) -> bool:
        """
        Verify secret key using constant-time comparison.

        Args:
            provided_key: Secret key provided by user
            expected_key: Expected hashed secret key from config

        Returns:
            True if keys match, False otherwise

        Note:
            Uses hmac.compare_digest for timing attack resistance.
        """
        try:
            provided_hashed = SecretKeyManager.hash_secret_key(provided_key)
            # Expected should be the hash of ADMIN_SECRET_KEY from config
            expected_hashed = SecretKeyManager.hash_secret_key(expected_key)

            return hmac.compare_digest(provided_hashed, expected_hashed)
        except Exception:
            return False

    @staticmethod
    def get_admin_secret_hash() -> str:
        """
        Get the pre-computed hash of the admin secret key from config.

        Returns:
            Hashed admin secret key

        Raises:
            ConfigurationError: If ADMIN_SECRET_KEY is not configured
        """
        if not settings.ADMIN_SECRET_KEY:
            raise ConfigurationError(
                "ADMIN_SECRET_KEY environment variable is not configured"
            )

        return SecretKeyManager.hash_secret_key(settings.ADMIN_SECRET_KEY)


class AdminRegistrationService:
    """Service for admin registration operations."""

    @staticmethod
    def validate_registration_data(
        email: str,
        username: str,
        password: str,
        name: str,
        admin_secret_key: str,
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate all registration input data.

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Validate email
        is_valid, error_msg = ValidationHelper.validate_email(email)
        if not is_valid:
            return False, error_msg

        # Validate username
        is_valid, error_msg = ValidationHelper.validate_username(username)
        if not is_valid:
            return False, error_msg

        # Validate password
        is_valid, error_msg = ValidationHelper.validate_password(password)
        if not is_valid:
            return False, error_msg

        # Validate name
        is_valid, error_msg = ValidationHelper.validate_name(name)
        if not is_valid:
            return False, error_msg

        # Validate secret key
        if not admin_secret_key or not admin_secret_key.strip():
            return False, "Admin secret key cannot be empty"

        return True, None

    @staticmethod
    def register_admin(
        db: Session,
        email: str,
        username: str,
        password: str,
        name: str,
        admin_secret_key: str,
        ip_address: str = "unknown",
    ) -> Tuple[bool, Optional[User], str]:
        """
        Register a new admin user with comprehensive validation and security checks.

        Args:
            db: Database session
            email: Admin email
            username: Admin username
            password: Admin password
            name: Admin full name
            admin_secret_key: Secret key for authorization
            ip_address: Client IP address for logging

        Returns:
            Tuple of (success, user_object, message)

        Note:
            - Validates all inputs
            - Verifies admin secret key
            - Hashes password
            - Creates admin in database
            - Logs the attempt
        """
        # Sanitize inputs
        email = ValidationHelper.sanitize_input(email).lower()
        username = ValidationHelper.sanitize_input(username)
        name = ValidationHelper.sanitize_input(name)
        admin_secret_key = ValidationHelper.sanitize_input(admin_secret_key)

        try:
            # Validate all input data
            is_valid, error_msg = AdminRegistrationService.validate_registration_data(
                email, username, password, name, admin_secret_key
            )
            if not is_valid:
                AdminLogger.log_admin_registration_attempt(
                    email=email,
                    ip_address=ip_address,
                    status=AdminActionStatus.VALIDATION_ERROR,
                    reason=error_msg,
                    username=username,
                )
                return False, None, error_msg

            # Verify admin secret key
            try:
                if not SecretKeyManager.verify_secret_key(
                    admin_secret_key,
                    settings.ADMIN_SECRET_KEY
                ):
                    SecurityLogger.log_invalid_secret_attempt(ip_address, email)
                    AdminLogger.log_admin_registration_attempt(
                        email=email,
                        ip_address=ip_address,
                        status=AdminActionStatus.INVALID_SECRET,
                        reason="Invalid admin secret key",
                        username=username,
                    )
                    return False, None, "Invalid admin secret key"
            except ConfigurationError as e:
                AdminLogger.log_admin_registration_attempt(
                    email=email,
                    ip_address=ip_address,
                    status=AdminActionStatus.UNKNOWN_ERROR,
                    reason="Configuration error",
                    username=username,
                )
                return False, None, "Server configuration error. Please contact administrator."

            # Hash password
            hashed_password = pwd_context.hash(password)

            # Create admin in database
            try:
                admin_user = AdminRepository.create_admin(
                    db=db,
                    username=username,
                    email=email,
                    hashed_password=hashed_password,
                    name=name,
                )

                # Log successful registration
                AdminLogger.log_admin_registration_attempt(
                    email=email,
                    ip_address=ip_address,
                    status=AdminActionStatus.SUCCESS,
                    username=username,
                )

                return True, admin_user, "Admin created successfully"

            except DuplicateEmail:
                AdminLogger.log_admin_registration_attempt(
                    email=email,
                    ip_address=ip_address,
                    status=AdminActionStatus.DUPLICATE_EMAIL,
                    reason="Email already registered",
                    username=username,
                )
                return False, None, f"Email '{email}' is already registered"

            except DuplicateUsername:
                AdminLogger.log_admin_registration_attempt(
                    email=email,
                    ip_address=ip_address,
                    status=AdminActionStatus.DUPLICATE_USERNAME,
                    reason="Username already registered",
                    username=username,
                )
                return False, None, f"Username '{username}' is already registered"

            except DatabaseError as e:
                AdminLogger.log_admin_registration_attempt(
                    email=email,
                    ip_address=ip_address,
                    status=AdminActionStatus.DATABASE_ERROR,
                    reason=str(e),
                    username=username,
                )
                return False, None, "Database error occurred. Please try again."

        except Exception as e:
            # Log unexpected errors
            AdminLogger.log_admin_registration_attempt(
                email=email,
                ip_address=ip_address,
                status=AdminActionStatus.UNKNOWN_ERROR,
                reason=str(e),
                username=username,
            )
            return False, None, "An unexpected error occurred. Please try again."
