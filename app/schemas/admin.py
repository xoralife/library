"""Schemas for admin registration."""

from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Literal, Optional


class AdminRegistrationRequest(BaseModel):
    """Schema for admin registration request."""

    name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Admin full name"
    )
    email: EmailStr = Field(
        ...,
        description="Admin email address"
    )
    username: str = Field(
        ...,
        min_length=3,
        max_length=100,
        description="Admin username (3-100 characters)"
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=100,
        description="Admin password (minimum 8 characters)"
    )
    admin_secret_key: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Secret key to authorize admin creation"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "name": "John Administrator",
                "email": "admin@example.com",
                "username": "admin_user",
                "password": "SecurePassword123!",
                "admin_secret_key": "your-very-long-random-secret"
            }
        }
    }


class AdminRegistrationResponse(BaseModel):
    """Schema for successful admin registration response."""

    success: bool = True
    message: str
    data: Optional[dict] = Field(
        None,
        description="Admin details (id, email, role)"
    )


class AdminErrorResponse(BaseModel):
    """Schema for error response."""

    success: bool = False
    message: str
    error_code: Optional[str] = None


class AdminProfileResponse(BaseModel):
    """Schema for admin profile response."""

    id: int
    name: Optional[str] = None
    username: str
    email: str
    role: Literal["admin", "librarian"]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
