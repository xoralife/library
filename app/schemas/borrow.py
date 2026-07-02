from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class BorrowIssue(BaseModel):
    """Schema for issuing a book to a student."""
    student_id: int = Field(..., gt=0)
    book_id: int = Field(..., gt=0)
    due_date_days: int = Field(default=14, ge=1, le=365, description="Number of days until book is due")


class BorrowReturn(BaseModel):
    """Schema for returning a borrowed book."""
    pass


class BorrowResponse(BaseModel):
    """Schema for borrow record response."""
    id: int
    student_id: int
    book_id: int
    issued_by: int
    issue_date: datetime
    due_date: datetime
    return_date: Optional[datetime] = None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class StudentBorrowHistoryResponse(BaseModel):
    """Schema for student's borrow history."""
    id: int
    book_id: int
    book_title: str
    issue_date: datetime
    due_date: datetime
    return_date: Optional[datetime] = None
    status: str


class StudentActiveBorrowResponse(BaseModel):
    """Schema for student's active borrows."""
    id: int
    book_id: int
    book_title: str
    author: str
    issue_date: datetime
    due_date: datetime
    status: str
    days_remaining: Optional[int] = None