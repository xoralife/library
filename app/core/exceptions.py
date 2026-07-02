"""Custom exceptions for the application."""
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
import logging
from typing import Any

logger = logging.getLogger(__name__)


class AdminRegistrationError(Exception):
    """Base exception for admin registration errors."""
    pass


class InvalidAdminSecretKey(AdminRegistrationError):
    """Raised when the admin secret key is invalid."""
    pass


class AdminAlreadyExists(AdminRegistrationError):
    """Raised when trying to create an admin with duplicate email or username."""
    pass


class DuplicateEmail(AdminRegistrationError):
    """Raised when email is already registered."""
    pass


class DuplicateUsername(AdminRegistrationError):
    """Raised when username is already registered."""
    pass


class InvalidInput(AdminRegistrationError):
    """Raised when input validation fails."""
    pass


class DatabaseError(AdminRegistrationError):
    """Raised when database operations fail."""
    pass


class ConfigurationError(AdminRegistrationError):
    """Raised when configuration is missing or invalid."""
    pass


class BookNotFound(Exception):
    """Raised when book is not found."""
    pass


class StudentNotFound(Exception):
    """Raised when student is not found."""
    pass


class InsufficientBookCopies(Exception):
    """Raised when book has no available copies."""
    pass


class BookNotBorrowed(Exception):
    """Raised when trying to return a book that's not borrowed."""
    pass


def setup_exception_handlers(app: FastAPI) -> None:
    """Setup global exception handlers for the application."""

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        """Handle validation errors with proper response format."""
        errors = []
        for error in exc.errors():
            errors.append({
                "field": ".".join(str(x) for x in error["loc"][1:]),
                "message": error["msg"],
                "type": error["type"]
            })
        
        logger.warning(f"Validation error from {request.client}: {errors}")
        
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "success": False,
                "message": "Validation error",
                "errors": errors
            }
        )

    @app.exception_handler(BookNotFound)
    async def book_not_found_handler(request: Request, exc: BookNotFound) -> JSONResponse:
        """Handle book not found errors."""
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={
                "success": False,
                "message": str(exc) or "Book not found"
            }
        )

    @app.exception_handler(StudentNotFound)
    async def student_not_found_handler(request: Request, exc: StudentNotFound) -> JSONResponse:
        """Handle student not found errors."""
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={
                "success": False,
                "message": str(exc) or "Student not found"
            }
        )

    @app.exception_handler(InsufficientBookCopies)
    async def insufficient_copies_handler(request: Request, exc: InsufficientBookCopies) -> JSONResponse:
        """Handle insufficient book copies error."""
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "success": False,
                "message": str(exc) or "Insufficient book copies available"
            }
        )

    @app.exception_handler(BookNotBorrowed)
    async def book_not_borrowed_handler(request: Request, exc: BookNotBorrowed) -> JSONResponse:
        """Handle book not borrowed error."""
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "success": False,
                "message": str(exc) or "This book was not borrowed by this student"
            }
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        """Handle any unhandled exception to prevent server crash."""
        logger.error(f"Unhandled exception: {type(exc).__name__}: {str(exc)}", exc_info=exc)
        
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "message": "An unexpected error occurred. Please try again later.",
                "error_type": type(exc).__name__
            }
        )
