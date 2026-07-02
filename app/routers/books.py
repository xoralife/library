from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.database import get_db
from app.models.user import User
from app.models.book import Book
from app.schemas.book import BookCreate, BookResponse, BookUpdate
from app.core.dependencies import require_librarian_or_admin, get_current_user

router = APIRouter(prefix="/books", tags=["Books"])


@router.post("/", response_model=BookResponse, status_code=status.HTTP_201_CREATED)
def create_book(
    book: BookCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_librarian_or_admin),
):
    """
    Create a new book.

    Both admins and librarians can create books.
    Validates ISBN uniqueness, publication year, and quantity.
    """
    try:
        # Check if ISBN already exists
        existing_book = db.query(Book).filter(Book.isbn == book.isbn).first()
        if existing_book:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="ISBN already exists"
            )

        # Validate publication year
        if book.publication_year > 2100 or book.publication_year < 1000:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Publication year must be between 1000 and 2100"
            )

        # Validate quantity
        if book.quantity < 0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Quantity cannot be negative"
            )

        db_book = Book(
            title=book.title,
            author=book.author,
            isbn=book.isbn,
            publisher=book.publisher,
            publication_year=book.publication_year,
            category=book.category,
            quantity=book.quantity,
            created_by=current_user.id,
        )
        db.add(db_book)
        db.commit()
        db.refresh(db_book)
        return db_book
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error creating book"
        )


@router.get("/", response_model=List[BookResponse])
def get_all_books(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    category: str = Query(None, description="Filter by category"),
):
    """
    Get all books with pagination.

    Any authenticated user (admin, librarian, student) can view all books.
    Supports filtering by category.
    """
    try:
        query = db.query(Book)
        
        if category:
            query = query.filter(Book.category == category)
        
        books = query.offset(skip).limit(limit).all()
        return books
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving books"
        )


@router.get("/{book_id}", response_model=BookResponse)
def get_book(
    book_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    """
    Get a specific book by ID.

    Any authenticated user (admin, librarian, student) can view book details.
    """
    try:
        book = db.query(Book).filter(Book.id == book_id).first()
        if not book:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Book not found"
            )
        return book
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving book"
        )


@router.put("/{book_id}", response_model=BookResponse)
def update_book(
    book_id: int,
    book_update: BookUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_librarian_or_admin),
):
    """
    Update a book.

    Both admins and librarians can update books.
    Ensures ISBN remains unique and data integrity.
    """
    try:
        book = db.query(Book).filter(Book.id == book_id).first()
        if not book:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Book not found"
            )

        # Check ISBN uniqueness if being updated
        if book_update.isbn and book_update.isbn != book.isbn:
            existing_book = db.query(Book).filter(Book.isbn == book_update.isbn).first()
            if existing_book:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="ISBN already exists"
                )

        # Update fields
        update_data = book_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            if value is not None:
                setattr(book, field, value)

        db.commit()
        db.refresh(book)
        return book
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error updating book"
        )


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(
    book_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_librarian_or_admin),
):
    """
    Delete a book.

    Both admins and librarians can delete books.
    """
    try:
        book = db.query(Book).filter(Book.id == book_id).first()
        if not book:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Book not found"
            )
        db.delete(book)
        db.commit()
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error deleting book"
        )
