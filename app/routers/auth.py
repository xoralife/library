from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import timedelta
from pydantic import BaseModel, EmailStr, Field
from app.database import get_db
from app.models.user import User
from app.models.student import Student
from app.schemas.user import UserCreate, UserLogin, Token, UserResponse, UserProfileUpdate, StudentAuthResponse
from app.schemas.student import StudentCreate, StudentResponse
from app.core.security import verify_password, create_access_token, get_password_hash
from app.core.config import settings
from app.core.dependencies import get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


class AdminCreateRequest(BaseModel):
    """Request schema for creating the first admin with secret key."""
    username: str = Field(..., min_length=3, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=100)
    secret_key: str = Field(..., description="Secret key from .env file")


@router.post("/create-admin", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_first_admin(admin_request: AdminCreateRequest, db: Session = Depends(get_db)):
    """
    Create the first admin user with secret key.

    - Only works if no admin exists in the system
    - Requires correct secret key from .env
    - After first admin is created, subsequent admins can only be created by existing admins
    """
    # Check if admin already exists
    existing_admin = db.query(User).filter(User.role == "admin").first()
    if existing_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin already exists. Contact existing admin to create new admins."
        )

    # Verify secret key
    if admin_request.secret_key != settings.ADMIN_SECRET_KEY:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid secret key"
        )

    # Check if username or email already exists
    existing_user = db.query(User).filter(
        (User.username == admin_request.username) | (User.email == admin_request.email)
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email already registered"
        )

    # Validate password
    if len(admin_request.password) < 8:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Password must be at least 8 characters"
        )

    # Create first admin user
    db_admin = User(
        username=admin_request.username,
        email=admin_request.email,
        hashed_password=get_password_hash(admin_request.password),
        role="admin",
        is_active=True,
    )

    db.add(db_admin)
    db.commit()
    db.refresh(db_admin)
    return db_admin


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """
    Register a new librarian user.

    Only admins can create other admins. Normal registration creates librarians.
    """
    # Check if username or email already exists
    existing_user = db.query(User).filter(
        (User.username == user_data.username) | (User.email == user_data.email)
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email already registered"
        )

    # Validate password
    if len(user_data.password) < 8:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Password must be at least 8 characters"
        )

    # Create new librarian user
    db_user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=get_password_hash(user_data.password),
        role="librarian",
        is_active=True,
    )

    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


@router.post("/login", response_model=Token)
def login(login_data: UserLogin, db: Session = Depends(get_db)):
    """
    Login with email and password.

    Supports admin, librarian, and student accounts.
    Returns a JWT token valid for the configured duration.
    """
    user = db.query(User).filter(User.email == login_data.email).first()
    student = None
    if not user:
        student = db.query(Student).filter(Student.email == login_data.email).first()

    if user:
        if not verify_password(login_data.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User account is inactive"
            )
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"user_id": user.id, "username": user.username, "role": user.role},
            expires_delta=access_token_expires,
        )
        return {"access_token": access_token, "token_type": "bearer"}

    if student:
        if not student.hashed_password or not verify_password(login_data.password, student.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if not student.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Student account is inactive"
            )
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"user_id": student.id, "username": student.full_name, "role": "student"},
            expires_delta=access_token_expires,
        )
        return {"access_token": access_token, "token_type": "bearer"}

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Incorrect email or password",
        headers={"WWW-Authenticate": "Bearer"},
    )


@router.post("/register-student", response_model=StudentResponse, status_code=status.HTTP_201_CREATED)
def register_student(student_data: StudentCreate, db: Session = Depends(get_db)):
    """
    Register a new student.

    Public endpoint for student self-registration.
    """
    try:
        existing = db.query(Student).filter(
            (Student.email == student_data.email) | (Student.roll_number == student_data.roll_number)
        ).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email or roll number already registered"
            )
        hashed = get_password_hash(student_data.password) if student_data.password else None
        db_student = Student(
            full_name=student_data.full_name,
            roll_number=student_data.roll_number,
            department=student_data.department,
            phone_number=student_data.phone_number,
            email=student_data.email,
            hashed_password=hashed,
            is_active=1,
        )
        db.add(db_student)
        db.commit()
        db.refresh(db_student)
        return db_student
    except HTTPException:
        raise
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred. Please try again later."
        )


@router.get("/me")
def get_current_user_profile(current_user = Depends(get_current_user)):
    """
    Get current authenticated user's profile.
    Supports admin, librarian, and student accounts.
    """
    if hasattr(current_user, "roll_number"):
        return {
            "id": current_user.id,
            "username": current_user.full_name,
            "email": current_user.email,
            "role": "student",
            "is_active": bool(current_user.is_active),
            "full_name": current_user.full_name,
            "roll_number": current_user.roll_number,
            "department": current_user.department,
        }
    return current_user


@router.put("/me", response_model=UserResponse)
def update_current_user_profile(
    profile_update: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update current user's own profile (username, email, or password).

    - Admin can update their own profile
    - Librarian can update their own profile
    - Cannot change role or is_active status
    """
    # Check if username is being changed and if it's already taken
    if profile_update.username and profile_update.username != current_user.username:
        existing_user = db.query(User).filter(User.username == profile_update.username).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username already taken"
            )

    # Check if email is being changed and if it's already taken
    if profile_update.email and profile_update.email != current_user.email:
        existing_user = db.query(User).filter(User.email == profile_update.email).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already registered"
            )

    # Update username if provided
    if profile_update.username:
        current_user.username = profile_update.username

    # Update email if provided
    if profile_update.email:
        current_user.email = profile_update.email

    # Update password if provided
    if profile_update.password:
        if len(profile_update.password) < 8:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Password must be at least 8 characters"
            )
        current_user.hashed_password = get_password_hash(profile_update.password)

    db.commit()
    db.refresh(current_user)
    return current_user
