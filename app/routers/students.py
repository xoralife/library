from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.database import get_db
from app.models.user import User
from app.models.student import Student
from app.models.book import Book
from app.models.borrow import BookBorrow
from app.schemas.student import StudentCreate, StudentResponse, StudentUpdate, StudentWithBooksResponse
from app.core.dependencies import get_current_user, require_librarian_or_admin
from app.core.exceptions import StudentNotFound
from datetime import datetime, timezone

router = APIRouter(prefix="/students", tags=["Students"])


@router.post("/", response_model=StudentResponse, status_code=status.HTTP_201_CREATED)
def create_student(
    student_data: StudentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_librarian_or_admin),
):
    """
    Create a new student.
    
    Only admins and librarians can create students.
    """
    try:
        # Check if email or roll number already exists
        existing_student = db.query(Student).filter(
            or_(Student.email == student_data.email, Student.roll_number == student_data.roll_number)
        ).first()

        if existing_student:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email or roll number already registered"
            )

        db_student = Student(
            full_name=student_data.full_name,
            roll_number=student_data.roll_number,
            department=student_data.department,
            phone_number=student_data.phone_number,
            email=student_data.email,
            is_active=1,
        )

        db.add(db_student)
        db.commit()
        db.refresh(db_student)
        return db_student
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error creating student"
        )


@router.get("/", response_model=List[StudentResponse])
def get_all_students(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_librarian_or_admin),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    department: str = Query(None, description="Filter by department"),
):
    """
    Get all students.
    
    Only admins and librarians can view all students. Supports pagination and filtering.
    """
    try:
        query = db.query(Student).filter(Student.is_active == 1)
        
        if department:
            query = query.filter(Student.department == department)
        
        students = query.offset(skip).limit(limit).all()
        return students
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving students"
        )


@router.get("/me", response_model=StudentWithBooksResponse)
def get_my_profile(
    student_id: int = Query(..., gt=0, description="Student ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get student's own profile (students can view their own profile).
    """
    try:
        student = db.query(Student).filter(Student.id == student_id, Student.is_active == 1).first()
        
        if not student:
            raise StudentNotFound("Student not found or inactive")
        
        # Count total books borrowed and active borrows
        total_borrowed = db.query(BookBorrow).filter(BookBorrow.student_id == student_id).count()
        active_borrows = db.query(BookBorrow).filter(
            BookBorrow.student_id == student_id,
            BookBorrow.status == "issued"
        ).count()
        
        response = StudentWithBooksResponse(
            **{**student.__dict__, "total_books_borrowed": total_borrowed, "active_borrows": active_borrows}
        )
        return response
    
    except StudentNotFound:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving profile"
        )


@router.get("/{student_id}", response_model=StudentWithBooksResponse)
def get_student(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_librarian_or_admin),
):
    """
    Get a specific student's profile.
    
    Only admins and librarians can view student profiles.
    """
    try:
        student = db.query(Student).filter(Student.id == student_id).first()
        
        if not student:
            raise StudentNotFound("Student not found")
        
        # Count total books borrowed and active borrows
        total_borrowed = db.query(BookBorrow).filter(BookBorrow.student_id == student_id).count()
        active_borrows = db.query(BookBorrow).filter(
            BookBorrow.student_id == student_id,
            BookBorrow.status == "issued"
        ).count()
        
        response = StudentWithBooksResponse(
            **{**student.__dict__, "total_books_borrowed": total_borrowed, "active_borrows": active_borrows}
        )
        return response
    
    except StudentNotFound:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving student"
        )


@router.put("/{student_id}", response_model=StudentResponse)
def update_student(
    student_id: int,
    student_update: StudentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_librarian_or_admin),
):
    """
    Update a student's information.
    
    Only admins and librarians can update student information.
    """
    try:
        student = db.query(Student).filter(Student.id == student_id).first()
        
        if not student:
            raise StudentNotFound("Student not found")
        
        # Check if email is being changed and is unique
        if student_update.email and student_update.email != student.email:
            existing = db.query(Student).filter(Student.email == student_update.email).first()
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Email already registered"
                )
        
        # Check if roll number is being changed and is unique
        if student_update.roll_number and student_update.roll_number != student.roll_number:
            existing = db.query(Student).filter(Student.roll_number == student_update.roll_number).first()
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Roll number already registered"
                )
        
        # Update fields
        update_data = student_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            if value is not None:
                setattr(student, field, value)
        
        student.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(student)
        return student
    
    except (StudentNotFound, HTTPException):
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error updating student"
        )


@router.delete("/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_student(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_librarian_or_admin),
):
    """
    Delete (deactivate) a student.
    
    Only admins and librarians can delete students. Marks the student as inactive instead of hard delete.
    """
    try:
        student = db.query(Student).filter(Student.id == student_id).first()
        
        if not student:
            raise StudentNotFound("Student not found")
        
        student.is_active = 0
        db.commit()
    
    except StudentNotFound:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error deleting student"
        )
