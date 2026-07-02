"""Repository pattern for admin operations."""

from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from app.models.user import User
from app.core.exceptions import (
    DatabaseError,
    DuplicateEmail,
    DuplicateUsername,
)


class AdminRepository:
    """Repository for admin database operations."""

    @staticmethod
    def create_admin(
        db: Session,
        username: str,
        email: str,
        hashed_password: str,
        name: Optional[str] = None,
    ) -> User:
        """
        Create a new admin user in the database.

        Args:
            db: Database session
            username: Admin username
            email: Admin email
            hashed_password: Hashed password
            name: Admin full name (optional)

        Returns:
            Created User object

        Raises:
            DuplicateEmail: If email already exists
            DuplicateUsername: If username already exists
            DatabaseError: On database operation failure
        """
        try:
            # Check if email already exists
            existing_email = db.query(User).filter(User.email == email).first()
            if existing_email:
                raise DuplicateEmail(f"Email '{email}' is already registered")

            # Check if username already exists
            existing_username = db.query(User).filter(User.username == username).first()
            if existing_username:
                raise DuplicateUsername(f"Username '{username}' is already registered")

            # Create new admin user
            admin_user = User(
                username=username,
                email=email,
                hashed_password=hashed_password,
                role="admin",
                is_active=True,
                name=name,
            )

            db.add(admin_user)
            db.commit()
            db.refresh(admin_user)

            return admin_user

        except IntegrityError as e:
            db.rollback()
            if "email" in str(e).lower():
                raise DuplicateEmail(f"Email '{email}' is already registered") from e
            elif "username" in str(e).lower():
                raise DuplicateUsername(f"Username '{username}' is already registered") from e
            else:
                raise DatabaseError("Database constraint violation") from e

        except (DuplicateEmail, DuplicateUsername):
            # Re-raise our custom exceptions
            raise

        except SQLAlchemyError as e:
            db.rollback()
            raise DatabaseError(f"Database operation failed: {str(e)}") from e

        except Exception as e:
            db.rollback()
            raise DatabaseError(f"Unexpected database error: {str(e)}") from e

    @staticmethod
    def get_admin_by_email(db: Session, email: str) -> Optional[User]:
        """Get admin by email."""
        try:
            return db.query(User).filter(
                User.email == email,
                User.role == "admin"
            ).first()
        except SQLAlchemyError as e:
            raise DatabaseError(f"Failed to fetch admin by email: {str(e)}") from e

    @staticmethod
    def get_admin_by_username(db: Session, username: str) -> Optional[User]:
        """Get admin by username."""
        try:
            return db.query(User).filter(
                User.username == username,
                User.role == "admin"
            ).first()
        except SQLAlchemyError as e:
            raise DatabaseError(f"Failed to fetch admin by username: {str(e)}") from e

    @staticmethod
    def admin_exists(db: Session) -> bool:
        """Check if any admin user exists."""
        try:
            admin = db.query(User).filter(User.role == "admin").first()
            return admin is not None
        except SQLAlchemyError as e:
            raise DatabaseError(f"Failed to check admin existence: {str(e)}") from e

    @staticmethod
    def count_admins(db: Session) -> int:
        """Count total number of admins."""
        try:
            return db.query(User).filter(User.role == "admin").count()
        except SQLAlchemyError as e:
            raise DatabaseError(f"Failed to count admins: {str(e)}") from e
