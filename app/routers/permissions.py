from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.student import Student
from app.core.dependencies import get_current_user
from datetime import datetime

router = APIRouter(prefix="/permissions", tags=["Permissions"])


class StudentPermissions:
    """Student permissions model."""
    def __init__(self, student_id: int):
        self.student_id = student_id
        self.can_view_profile = True
        self.can_view_books = True
        self.can_view_own_borrows = True
        self.can_view_own_history = True
        self.can_request_book = False  # Future feature
        self.permissions = {
            "profile": {
                "view_own": True,
                "update_own": False,  # Currently disabled in schema
                "view_email": True,
                "view_department": True,
            },
            "books": {
                "view_catalog": True,
                "search_books": True,
                "view_availability": True,
                "view_book_details": True,
            },
            "borrowing": {
                "view_active_borrows": True,
                "view_borrow_history": True,
                "borrow_books": False,  # Only admin/librarian can issue
                "return_books": False,  # Only admin/librarian can process return
            },
            "account": {
                "view_account_status": True,
                "view_registration_date": True,
            }
        }


@router.get("/student/{student_id}")
def get_student_permissions(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get permissions for a student.
    
    Students can view their own permissions. Admins/Librarians can view any student's permissions.
    """
    try:
        # Verify student exists
        student = db.query(Student).filter(Student.id == student_id).first()
        if not student:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Student not found"
            )
        
        permissions = StudentPermissions(student_id=student_id)
        
        return {
            "success": True,
            "student_id": student_id,
            "student_name": student.full_name,
            "role": "student",
            "permissions": permissions.permissions,
            "can_perform": {
                "view_profile": permissions.can_view_profile,
                "view_books": permissions.can_view_books,
                "view_own_borrows": permissions.can_view_own_borrows,
                "view_borrow_history": permissions.can_view_own_history,
            }
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving permissions"
        )


@router.get("/admin")
def get_admin_permissions(
    current_user: User = Depends(get_current_user),
):
    """
    Get permissions for an admin user.
    
    Only accessible to authenticated users.
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can view admin permissions"
        )
    
    try:
        admin_permissions = {
            "users": {
                "create_librarian": True,
                "create_admin": True,
                "view_all_users": True,
                "deactivate_user": True,
                "update_user": True,
                "delete_user": True,
            },
            "students": {
                "create_student": True,
                "view_all_students": True,
                "update_student": True,
                "deactivate_student": True,
                "delete_student": True,
                "view_student_details": True,
            },
            "books": {
                "create_book": True,
                "update_book": True,
                "delete_book": True,
                "view_all_books": True,
                "manage_inventory": True,
            },
            "borrowing": {
                "issue_book": True,
                "return_book": True,
                "view_all_borrows": True,
                "view_student_borrows": True,
                "manage_overdue": True,
            },
            "reports": {
                "view_borrowing_reports": True,
                "view_inventory_reports": True,
                "view_user_reports": True,
                "export_data": True,
            }
        }
        
        return {
            "success": True,
            "user_id": current_user.id,
            "username": current_user.username,
            "role": "admin",
            "permissions": admin_permissions,
            "can_perform": {
                "create_users": True,
                "manage_students": True,
                "manage_books": True,
                "manage_borrowing": True,
                "view_reports": True,
            }
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving admin permissions"
        )


@router.get("/librarian")
def get_librarian_permissions(
    current_user: User = Depends(get_current_user),
):
    """
    Get permissions for a librarian user.
    
    Only accessible to authenticated users.
    """
    if current_user.role != "librarian":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only librarians can view librarian permissions"
        )
    
    try:
        librarian_permissions = {
            "students": {
                "create_student": True,
                "view_all_students": True,
                "update_student": True,
                "deactivate_student": False,
                "delete_student": False,
                "view_student_details": True,
            },
            "books": {
                "create_book": True,
                "update_book": True,
                "delete_book": False,
                "view_all_books": True,
                "manage_inventory": True,
            },
            "borrowing": {
                "issue_book": True,
                "return_book": True,
                "view_all_borrows": True,
                "view_student_borrows": True,
                "manage_overdue": True,
            },
            "reports": {
                "view_borrowing_reports": True,
                "view_inventory_reports": True,
                "view_user_reports": False,
                "export_data": False,
            }
        }
        
        return {
            "success": True,
            "user_id": current_user.id,
            "username": current_user.username,
            "role": "librarian",
            "permissions": librarian_permissions,
            "can_perform": {
                "manage_students": True,
                "manage_books": True,
                "manage_borrowing": True,
                "view_reports": True,
            }
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving librarian permissions"
        )
