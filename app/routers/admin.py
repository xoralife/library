from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserResponse, UserUpdate
from app.schemas.admin import (
    AdminRegistrationRequest,
    AdminRegistrationResponse,
    AdminErrorResponse,
)
from app.core.security import get_password_hash
from app.core.dependencies import require_admin
from app.services.admin_service import AdminRegistrationService
from app.core.exceptions import ConfigurationError

router = APIRouter(tags=["Admin"])


# ==================== ADMIN REGISTRATION ====================


@router.post(
    "/register",
    response_model=AdminRegistrationResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"model": AdminErrorResponse, "description": "Validation error"},
        403: {"model": AdminErrorResponse, "description": "Invalid secret key"},
        409: {"model": AdminErrorResponse, "description": "Duplicate email/username"},
        500: {"model": AdminErrorResponse, "description": "Server error"},
    },
)
def register_admin(
    request: Request,
    registration_data: AdminRegistrationRequest,
    db: Session = Depends(get_db),
) -> AdminRegistrationResponse:
    """
    Register a new admin account.

    This endpoint allows admin account creation with a secret key. The secret key must match
    the ADMIN_SECRET_KEY configured in the environment variables.

    **Security Requirements:**
    - The admin_secret_key must match the configured ADMIN_SECRET_KEY
    - Password must be at least 8 characters
    - Username must be 3-100 characters (alphanumeric, underscore, hyphen)
    - Email must be unique
    - Username must be unique

    **Request Body:**
    - name: Admin full name
    - email: Admin email address (must be unique)
    - username: Admin username (must be unique, 3-100 characters)
    - password: Admin password (minimum 8 characters)
    - admin_secret_key: Secret key for authorization

    **Response:**
    - On success: Returns admin details (id, email, role)
    - On failure: Returns error message with appropriate HTTP status code

    **Logging:**
    All registration attempts are logged with IP address, timestamp, and status.
    Sensitive data (passwords, secrets) are never logged.

    **Examples:**

    Success (201):
    ```json
    {
        "success": true,
        "message": "Admin created successfully",
        "data": {
            "id": 1,
            "email": "admin@example.com",
            "role": "admin"
        }
    }
    ```

    Failure (403):
    ```json
    {
        "success": false,
        "message": "Invalid admin secret key"
    }
    ```
    """
    try:
        # Get client IP address from request
        client_ip = request.state.client_ip if hasattr(request.state, "client_ip") else "unknown"

        # Register admin
        success, user, message = AdminRegistrationService.register_admin(
            db=db,
            email=registration_data.email,
            username=registration_data.username,
            password=registration_data.password,
            name=registration_data.name,
            admin_secret_key=registration_data.admin_secret_key,
            ip_address=client_ip,
        )

        if success and user:
            return AdminRegistrationResponse(
                success=True,
                message=message,
                data={
                    "id": user.id,
                    "email": user.email,
                    "role": user.role,
                }
            )
        else:
            # Determine appropriate status code based on error message
            if "secret key" in message.lower():
                error_status = status.HTTP_403_FORBIDDEN
            elif "duplicate" in message.lower() or "already registered" in message.lower():
                error_status = status.HTTP_409_CONFLICT
            elif "configuration" in message.lower():
                error_status = status.HTTP_500_INTERNAL_SERVER_ERROR
            else:
                error_status = status.HTTP_400_BAD_REQUEST

            raise HTTPException(
                status_code=error_status,
                detail=message,
            )

    except HTTPException:
        raise
    except ConfigurationError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Server configuration error. Please contact administrator.",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred. Please try again.",
        )


# ==================== LIBRARIAN MANAGEMENT ====================

librarian_router = APIRouter(prefix="/librarians", tags=["Admin - Librarians"])


@librarian_router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_librarian(
    librarian_data: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Create a new librarian.

    Only admins can create librarians.
    """
    # Check if username or email already exists
    existing_user = db.query(User).filter(
        (User.username == librarian_data.username) | (User.email == librarian_data.email)
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email already registered"
        )

    # Validate password
    if len(librarian_data.password) < 8:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Password must be at least 8 characters"
        )

    db_librarian = User(
        username=librarian_data.username,
        email=librarian_data.email,
        hashed_password=get_password_hash(librarian_data.password),
        role="librarian",
        is_active=True,
    )

    db.add(db_librarian)
    db.commit()
    db.refresh(db_librarian)
    return db_librarian


@librarian_router.get("/", response_model=List[UserResponse])
def get_all_librarians(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
):
    """
    Get all librarians with pagination.

    Only admins can view all librarians.
    """
    librarians = db.query(User).filter(User.role == "librarian").offset(skip).limit(limit).all()
    return librarians


@librarian_router.get("/{librarian_id}", response_model=UserResponse)
def get_librarian(
    librarian_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Get a specific librarian by ID.

    Only admins can view librarian details.
    """
    librarian = db.query(User).filter(
        (User.id == librarian_id) & (User.role == "librarian")
    ).first()

    if not librarian:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Librarian not found"
        )

    return librarian


@librarian_router.put("/{librarian_id}", response_model=UserResponse)
def update_librarian(
    librarian_id: int,
    librarian_update: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Update a librarian.

    Only admins can update librarians. Cannot change librarian role to admin.
    """
    librarian = db.query(User).filter(
        (User.id == librarian_id) & (User.role == "librarian")
    ).first()

    if not librarian:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Librarian not found"
        )

    # Check if trying to change role to admin (not allowed)
    if librarian_update.role == "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot change librarian role to admin"
        )

    # Check username/email uniqueness if being updated
    if librarian_update.username and librarian_update.username != librarian.username:
        existing_user = db.query(User).filter(User.username == librarian_update.username).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username already registered"
            )

    if librarian_update.email and librarian_update.email != librarian.email:
        existing_user = db.query(User).filter(User.email == librarian_update.email).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already registered"
            )

    # Update fields
    update_data = librarian_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is not None:
            setattr(librarian, field, value)

    db.commit()
    db.refresh(librarian)
    return librarian


@librarian_router.delete("/{librarian_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_librarian(
    librarian_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Delete a librarian.

    Only admins can delete librarians.
    """
    librarian = db.query(User).filter(
        (User.id == librarian_id) & (User.role == "librarian")
    ).first()

    if not librarian:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Librarian not found"
        )

    db.delete(librarian)
    db.commit()


# Include librarian router with prefix
router.include_router(librarian_router, prefix="/librarians")
