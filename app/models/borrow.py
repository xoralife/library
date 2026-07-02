from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum
from app.database import Base


class BookBorrow(Base):
    """Book borrow model for tracking book issuance and return."""

    __tablename__ = "book_borrows"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False, index=True)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=False, index=True)
    issued_by = Column(Integer, ForeignKey("users.id"), nullable=False)  # Admin or Librarian who issued
    issue_date = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    due_date = Column(DateTime, nullable=False)  # When book should be returned
    return_date = Column(DateTime, nullable=True)  # When book was actually returned (null if not returned)
    status = Column(
        Enum("issued", "returned", "overdue"),
        default="issued",
        nullable=False
    )  # issued, returned, overdue
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
