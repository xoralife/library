from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field


class StudentBase(BaseModel):
    """Base schema for student."""
    full_name: str = Field(..., min_length=1, max_length=255)
    roll_number: str = Field(..., min_length=1, max_length=50)
    department: str = Field(..., min_length=1, max_length=100)
    phone_number: str = Field(..., min_length=10, max_length=20)
    email: EmailStr


class StudentCreate(StudentBase):
    """Schema for creating a student."""
    password: str = Field("", min_length=0, max_length=100, description="Student password (optional for admin creation)")

class StudentLogin(BaseModel):
    """Schema for student login."""
    email: EmailStr
    password: str


class StudentUpdate(BaseModel):
    """Schema for updating student information."""
    full_name: Optional[str] = Field(None, min_length=1, max_length=255)
    roll_number: Optional[str] = Field(None, min_length=1, max_length=50)
    department: Optional[str] = Field(None, min_length=1, max_length=100)
    phone_number: Optional[str] = Field(None, min_length=10, max_length=20)
    email: Optional[EmailStr] = None


class StudentResponse(StudentBase):
    """Schema for student response."""
    id: int
    is_active: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class StudentWithBooksResponse(StudentResponse):
    """Schema for student response with borrowed books info."""
    total_books_borrowed: int = 0
    active_borrows: int = 0