from datetime import datetime, timedelta
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.book import Book
from app.models.student import Student
from app.models.borrow import BorrowRecord
from app.models.user import User
from app.core.config import settings


def issue_book(
    db: Session, student_id: int, book_id: int, issued_by: User
) -> BorrowRecord:
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Book not found"
        )

    if book.available_copies <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="No copies available"
        )

    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Student not found"
        )

    issue_date = datetime.utcnow()
    due_date = issue_date + timedelta(days=settings.BORROW_DURATION_DAYS)

    borrow_record = BorrowRecord(
        student_id=student_id,
        book_id=book_id,
        issued_by=issued_by.id,
        issue_date=issue_date,
        due_date=due_date,
        status="issued",
    )

    db.add(borrow_record)
    book.available_copies -= 1
    db.commit()
    db.refresh(borrow_record)

    return borrow_record


def return_book(db: Session, borrow_id: int) -> BorrowRecord:
    borrow_record = db.query(BorrowRecord).filter(BorrowRecord.id == borrow_id).first()
    if not borrow_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Borrow record not found"
        )

    if borrow_record.status == "returned":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Book already returned"
        )

    book = db.query(Book).filter(Book.id == borrow_record.book_id).first()
    if book:
        book.available_copies += 1

    borrow_record.status = "returned"
    borrow_record.return_date = datetime.utcnow()
    db.commit()
    db.refresh(borrow_record)

    return borrow_record