from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Literal


class UserBase(BaseModel):
    """Base user schema."""
    username: str = Field(..., min_length=3, max_length=100, description="Username must be 3-100 characters")
    email: EmailStr


class UserCreate(UserBase):
    """Schema for creating a new user."""
    password: str = Field(..., min_length=8, max_length=100, description="Password must be at least 8 characters")


class UserLogin(BaseModel):
    """Schema for user login."""
    email: EmailStr
    password: str


class UserResponse(UserBase):
    """Schema for user response (without password)."""
    id: int
    role: Literal["admin", "librarian"]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    """Schema for updating a user (admin only)."""
    username: str | None = Field(None, min_length=3, max_length=100)
    email: EmailStr | None = None
    role: Literal["admin", "librarian"] | None = None
    is_active: bool | None = None


class UserProfileUpdate(BaseModel):
    """Schema for updating own profile (current user)."""
    username: str | None = Field(None, min_length=3, max_length=100)
    email: EmailStr | None = None
    password: str | None = Field(None, min_length=8, max_length=100, description="New password")


class Token(BaseModel):
    """Schema for JWT token response."""
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """Schema for token payload data."""
    user_id: int
    username: str
    role: str


class StudentAuthResponse(BaseModel):
    """Schema for student auth response (used by /auth/me)."""
    id: int
    username: str
    email: str
    role: str = "student"
    is_active: bool
    full_name: str
    roll_number: str
    department: str

    model_config = {"from_attributes": True}