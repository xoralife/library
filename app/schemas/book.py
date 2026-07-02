from datetime import datetime
from pydantic import BaseModel, Field


class BookBase(BaseModel):
    """Base book schema."""
    title: str = Field(..., min_length=1, max_length=255, description="Book title")
    author: str = Field(..., min_length=1, max_length=255, description="Author name")
    isbn: str = Field(..., min_length=5, max_length=20, description="ISBN must be unique")
    publisher: str = Field(..., min_length=1, max_length=255, description="Publisher name")
    publication_year: int = Field(..., ge=1000, le=2100, description="Publication year")
    category: str = Field(..., min_length=1, max_length=100, description="Book category")
    quantity: int = Field(..., ge=0, description="Quantity cannot be negative")


class BookCreate(BookBase):
    """Schema for creating a new book."""
    pass


class BookUpdate(BaseModel):
    """Schema for updating a book."""
    title: str | None = Field(None, min_length=1, max_length=255)
    author: str | None = Field(None, min_length=1, max_length=255)
    isbn: str | None = Field(None, min_length=5, max_length=20)
    publisher: str | None = Field(None, min_length=1, max_length=255)
    publication_year: int | None = Field(None, ge=1000, le=2100)
    category: str | None = Field(None, min_length=1, max_length=100)
    quantity: int | None = Field(None, ge=0)


class BookResponse(BookBase):
    """Schema for book response."""
    id: int
    created_by: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}