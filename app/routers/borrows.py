from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_
from app.database import get_db
from app.models.user import User
from app.models.student import Student
from app.models.book import Book
from app.models.borrow import BookBorrow
from app.schemas.borrow import BorrowIssue, BorrowResponse, StudentBorrowHistoryResponse, StudentActiveBorrowResponse
from app.core.dependencies import get_current_user, require_librarian_or_admin
from app.core.exceptions import StudentNotFound, BookNotFound, InsufficientBookCopies, BookNotBorrowed
from datetime import datetime, timedelta, timezone

router = APIRouter(prefix="/borrows", tags=["Book Borrowing"])


@router.post("/issue", response_model=BorrowResponse, status_code=status.HTTP_201_CREATED)
def issue_book(
    borrow_data: BorrowIssue,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_librarian_or_admin),
):
    """
    Issue a book to a student.
    
    Only admins and librarians can issue books. Creates a new borrow record.
    The student gets 14 days (or specified days) to return the book.
    """
    try:
        # Verify student exists and is active
        student = db.query(Student).filter(Student.id == borrow_data.student_id, Student.is_active == 1).first()
        if not student:
            raise StudentNotFound("Student not found or inactive")
        
        # Verify book exists
        book = db.query(Book).filter(Book.id == borrow_data.book_id).first()
        if not book:
            raise BookNotFound("Book not found")
        
        # Check if book has available copies
        if book.quantity <= 0:
            raise InsufficientBookCopies("No copies of this book available")
        
        # Check if student already has this book borrowed (not returned)
        existing_borrow = db.query(BookBorrow).filter(
            and_(
                BookBorrow.student_id == borrow_data.student_id,
                BookBorrow.book_id == borrow_data.book_id,
                BookBorrow.status == "issued"
            )
        ).first()
        
        if existing_borrow:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Student already has this book issued"
            )
        
        # Calculate due date
        issue_date = datetime.now(timezone.utc)
        due_date = issue_date + timedelta(days=borrow_data.due_date_days)
        
        # Create borrow record
        borrow = BookBorrow(
            student_id=borrow_data.student_id,
            book_id=borrow_data.book_id,
            issued_by=current_user.id,
            issue_date=issue_date,
            due_date=due_date,
            status="issued"
        )
        
        # Decrease book quantity
        book.quantity -= 1
        
        db.add(borrow)
        db.commit()
        db.refresh(borrow)
        
        return borrow
    
    except (StudentNotFound, BookNotFound, InsufficientBookCopies):
        raise
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error issuing book"
        )


@router.post("/return/{borrow_id}", response_model=BorrowResponse)
def return_book(
    borrow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_librarian_or_admin),
):
    """
    Mark a borrowed book as returned.
    
    Only admins and librarians can process returns. Updates the book quantity.
    """
    try:
        # Get the borrow record
        borrow = db.query(BookBorrow).filter(BookBorrow.id == borrow_id).first()
        
        if not borrow:
            raise BookNotBorrowed("Borrow record not found")
        
        if borrow.status != "issued":
            raise BookNotBorrowed("This book is not currently issued")
        
        # Get the book
        book = db.query(Book).filter(Book.id == borrow.book_id).first()
        if not book:
            raise BookNotFound("Book not found")
        
        # Update borrow record
        borrow.return_date = datetime.now(timezone.utc)
        borrow.status = "returned"
        
        # Increase book quantity
        book.quantity += 1
        
        db.commit()
        db.refresh(borrow)
        
        return borrow
    
    except (BookNotBorrowed, BookNotFound):
        raise
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error returning book"
        )


@router.get("/student/{student_id}/active", response_model=List[StudentActiveBorrowResponse])
def get_student_active_borrows(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_librarian_or_admin),
):
    """
    Get all active (issued) books for a student.
    
    Only admins and librarians can view other students' borrow records.
    Returns books that are currently borrowed and not yet returned.
    """
    try:
        # Verify student exists
        student = db.query(Student).filter(Student.id == student_id).first()
        if not student:
            raise StudentNotFound("Student not found")
        
        # Get active borrows with book details
        borrows = db.query(BookBorrow).filter(
            BookBorrow.student_id == student_id,
            BookBorrow.status == "issued"
        ).all()
        
        result = []
        for borrow in borrows:
            book = db.query(Book).filter(Book.id == borrow.book_id).first()
            if book:
                # Calculate days remaining
                days_remaining = (borrow.due_date - datetime.now(timezone.utc)).days
                
                result.append(StudentActiveBorrowResponse(
                    id=borrow.id,
                    book_id=book.id,
                    book_title=book.title,
                    author=book.author,
                    issue_date=borrow.issue_date,
                    due_date=borrow.due_date,
                    status="overdue" if days_remaining < 0 else "issued",
                    days_remaining=days_remaining if days_remaining >= 0 else 0
                ))
        
        return result
    
    except StudentNotFound:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving active borrows"
        )


@router.get("/student/{student_id}/history", response_model=List[StudentBorrowHistoryResponse])
def get_student_borrow_history(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_librarian_or_admin),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    """
    Get complete borrow history for a student.
    
    Only admins and librarians can view student borrow history.
    Returns both issued and returned books.
    """
    try:
        # Verify student exists
        student = db.query(Student).filter(Student.id == student_id).first()
        if not student:
            raise StudentNotFound("Student not found")
        
        # Get borrow history with book details
        borrows = db.query(BookBorrow).filter(
            BookBorrow.student_id == student_id
        ).offset(skip).limit(limit).all()
        
        result = []
        for borrow in borrows:
            book = db.query(Book).filter(Book.id == borrow.book_id).first()
            if book:
                result.append(StudentBorrowHistoryResponse(
                    id=borrow.id,
                    book_id=book.id,
                    book_title=book.title,
                    issue_date=borrow.issue_date,
                    due_date=borrow.due_date,
                    return_date=borrow.return_date,
                    status=borrow.status
                ))
        
        return result
    
    except StudentNotFound:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving borrow history"
        )


@router.get("/my-borrows/active", response_model=List[StudentActiveBorrowResponse])
def get_my_active_borrows(
    student_id: int = Query(..., gt=0, description="Student ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get student's own active borrowed books.
    
    Students can view their own active borrow records.
    """
    try:
        # Verify student exists
        student = db.query(Student).filter(Student.id == student_id, Student.is_active == 1).first()
        if not student:
            raise StudentNotFound("Student not found or inactive")
        
        # Get active borrows with book details
        borrows = db.query(BookBorrow).filter(
            BookBorrow.student_id == student_id,
            BookBorrow.status == "issued"
        ).all()
        
        result = []
        for borrow in borrows:
            book = db.query(Book).filter(Book.id == borrow.book_id).first()
            if book:
                # Calculate days remaining
                days_remaining = (borrow.due_date - datetime.now(timezone.utc)).days
                
                result.append(StudentActiveBorrowResponse(
                    id=borrow.id,
                    book_id=book.id,
                    book_title=book.title,
                    author=book.author,
                    issue_date=borrow.issue_date,
                    due_date=borrow.due_date,
                    status="overdue" if days_remaining < 0 else "issued",
                    days_remaining=days_remaining if days_remaining >= 0 else 0
                ))
        
        return result
    
    except StudentNotFound:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving your active borrows"
        )


@router.get("/my-borrows/history", response_model=List[StudentBorrowHistoryResponse])
def get_my_borrow_history(
    student_id: int = Query(..., gt=0, description="Student ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    """
    Get student's own complete borrow history.
    
    Students can view their own borrow history (both active and returned).
    """
    try:
        # Verify student exists
        student = db.query(Student).filter(Student.id == student_id, Student.is_active == 1).first()
        if not student:
            raise StudentNotFound("Student not found or inactive")
        
        # Get borrow history with book details
        borrows = db.query(BookBorrow).filter(
            BookBorrow.student_id == student_id
        ).offset(skip).limit(limit).all()
        
        result = []
        for borrow in borrows:
            book = db.query(Book).filter(Book.id == borrow.book_id).first()
            if book:
                result.append(StudentBorrowHistoryResponse(
                    id=borrow.id,
                    book_id=book.id,
                    book_title=book.title,
                    issue_date=borrow.issue_date,
                    due_date=borrow.due_date,
                    return_date=borrow.return_date,
                    status=borrow.status
                ))
        
        return result
    
    except StudentNotFound:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving your borrow history"
        )


@router.get("/", response_model=List[BorrowResponse])
def get_all_borrows(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_librarian_or_admin),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    status_filter: str = Query(None, description="Filter by status: issued, returned, or overdue"),
):
    """
    Get all borrow records.
    
    Only admins and librarians can view all borrow records. Supports pagination and filtering.
    """
    try:
        query = db.query(BookBorrow)
        
        if status_filter:
            query = query.filter(BookBorrow.status == status_filter)
        
        borrows = query.offset(skip).limit(limit).all()
        return borrows
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving borrows"
        )


@router.get("/{borrow_id}", response_model=BorrowResponse)
def get_borrow(
    borrow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_librarian_or_admin),
):
    """
    Get details of a specific borrow record.
    
    Only admins and librarians can view borrow details.
    """
    try:
        borrow = db.query(BookBorrow).filter(BookBorrow.id == borrow_id).first()
        
        if not borrow:
            raise BookNotBorrowed("Borrow record not found")
        
        return borrow
    
    except BookNotBorrowed:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving borrow details"
        )
