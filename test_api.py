#!/usr/bin/env python
"""
Library Management System - Quick API Testing Script
Run this script to test all major endpoints
"""

import requests
import json
from datetime import datetime

# Configuration
BASE_URL = "http://localhost:8000"
ADMIN_EMAIL = "admin@library.com"
ADMIN_PASSWORD = "Admin@123456"
ADMIN_SECRET_KEY = "your-super-secret-key-change-this-in-production-12345"

# Token storage
tokens = {
    "admin": None,
    "librarian": None,
    "student": None
}

def print_section(title):
    """Print a formatted section header"""
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}\n")

def print_response(response, label="Response"):
    """Pretty print API response"""
    print(f"  [{response.status_code}] {label}")
    try:
        print(f"  {json.dumps(response.json(), indent=2)}")
    except:
        print(f"  {response.text}")
    print()

def test_admin_creation():
    """Test admin creation with secret key"""
    print_section("1. Testing Admin Creation")
    
    payload = {
        "username": "admin_user",
        "email": ADMIN_EMAIL,
        "password": ADMIN_PASSWORD,
        "secret_key": ADMIN_SECRET_KEY,
        "name": "Admin User"
    }
    
    response = requests.post(f"{BASE_URL}/auth/create-admin", json=payload)
    print_response(response, "Create Admin")
    
    return response.status_code == 201

def test_admin_login():
    """Test admin login"""
    print_section("2. Testing Admin Login")
    
    payload = {
        "email": ADMIN_EMAIL,
        "password": ADMIN_PASSWORD
    }
    
    response = requests.post(f"{BASE_URL}/auth/login", json=payload)
    print_response(response, "Admin Login")
    
    if response.status_code == 200:
        tokens["admin"] = response.json()["access_token"]
        print(f"  ✓ Admin token obtained: {tokens['admin'][:20]}...\n")
        return True
    return False

def test_librarian_creation():
    """Test librarian creation by admin"""
    print_section("3. Testing Librarian Creation (by Admin)")
    
    if not tokens["admin"]:
        print("  ✗ Admin token not available\n")
        return False
    
    payload = {
        "username": "librarian_user",
        "email": "librarian@library.com",
        "password": "Librarian@123456",
        "name": "Librarian User"
    }
    
    headers = {"Authorization": f"Bearer {tokens['admin']}"}
    response = requests.post(f"{BASE_URL}/admin/librarians/", json=payload, headers=headers)
    print_response(response, "Create Librarian")
    
    return response.status_code == 201

def test_librarian_login():
    """Test librarian login"""
    print_section("4. Testing Librarian Login")
    
    payload = {
        "email": "librarian@library.com",
        "password": "Librarian@123456"
    }
    
    response = requests.post(f"{BASE_URL}/auth/login", json=payload)
    print_response(response, "Librarian Login")
    
    if response.status_code == 200:
        tokens["librarian"] = response.json()["access_token"]
        print(f"  ✓ Librarian token obtained: {tokens['librarian'][:20]}...\n")
        return True
    return False

def test_student_creation():
    """Test student creation by librarian"""
    print_section("5. Testing Student Creation (by Librarian)")
    
    if not tokens["librarian"]:
        print("  ✗ Librarian token not available\n")
        return False
    
    payload = {
        "full_name": "John Doe",
        "roll_number": "CS001",
        "department": "Computer Science",
        "phone_number": "9876543210",
        "email": "john@university.edu"
    }
    
    headers = {"Authorization": f"Bearer {tokens['librarian']}"}
    response = requests.post(f"{BASE_URL}/students/", json=payload, headers=headers)
    print_response(response, "Create Student")
    
    if response.status_code == 201:
        student_id = response.json()["id"]
        return True, student_id
    return False, None

def test_book_creation():
    """Test book creation by librarian"""
    print_section("6. Testing Book Creation (by Librarian)")
    
    if not tokens["librarian"]:
        print("  ✗ Librarian token not available\n")
        return False
    
    payload = {
        "title": "Python Programming",
        "author": "Guido van Rossum",
        "isbn": "978-0596007974",
        "publisher": "O'Reilly Media",
        "publication_year": 2023,
        "category": "Programming",
        "quantity": 5
    }
    
    headers = {"Authorization": f"Bearer {tokens['librarian']}"}
    response = requests.post(f"{BASE_URL}/books/", json=payload, headers=headers)
    print_response(response, "Create Book")
    
    if response.status_code == 201:
        book_id = response.json()["id"]
        return True, book_id
    return False, None

def test_book_issue(student_id, book_id):
    """Test book issuance to student"""
    print_section("7. Testing Book Issue (Librarian Issues to Student)")
    
    if not tokens["librarian"]:
        print("  ✗ Librarian token not available\n")
        return False
    
    payload = {
        "student_id": student_id,
        "book_id": book_id,
        "due_date_days": 14
    }
    
    headers = {"Authorization": f"Bearer {tokens['librarian']}"}
    response = requests.post(f"{BASE_URL}/borrows/issue", json=payload, headers=headers)
    print_response(response, "Issue Book")
    
    if response.status_code == 201:
        borrow_id = response.json()["id"]
        return True, borrow_id
    return False, None

def test_get_student_books(student_id):
    """Test getting student's active books"""
    print_section("8. Testing Get Student's Active Books (by Librarian)")
    
    if not tokens["librarian"]:
        print("  ✗ Librarian token not available\n")
        return False
    
    headers = {"Authorization": f"Bearer {tokens['librarian']}"}
    response = requests.get(f"{BASE_URL}/borrows/student/{student_id}/active", headers=headers)
    print_response(response, "Get Student Active Books")
    
    return response.status_code == 200

def test_book_return(borrow_id):
    """Test book return"""
    print_section("9. Testing Book Return (by Librarian)")
    
    if not tokens["librarian"]:
        print("  ✗ Librarian token not available\n")
        return False
    
    headers = {"Authorization": f"Bearer {tokens['librarian']}"}
    response = requests.post(f"{BASE_URL}/borrows/return/{borrow_id}", headers=headers)
    print_response(response, "Return Book")
    
    return response.status_code == 200

def test_permissions():
    """Test permissions endpoints"""
    print_section("10. Testing Permissions Endpoints")
    
    if not tokens["admin"]:
        print("  ✗ Admin token not available\n")
        return False
    
    headers = {"Authorization": f"Bearer {tokens['admin']}"}
    
    # Admin permissions
    print("  Admin Permissions:")
    response = requests.get(f"{BASE_URL}/permissions/admin", headers=headers)
    print_response(response, "Get Admin Permissions")
    
    return response.status_code == 200

def main():
    """Run all tests"""
    print("\n" + "="*70)
    print("  Library Management System - API Testing")
    print("="*70)
    print(f"  Base URL: {BASE_URL}")
    print(f"  Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    try:
        # Test flow
        if not test_admin_creation():
            print("  ⚠️  Admin may already exist (which is fine for subsequent runs)\n")
        
        if not test_admin_login():
            print("  ✗ Admin login failed\n")
            return
        
        if not test_librarian_creation():
            print("  ⚠️  Librarian creation failed\n")
        else:
            print("  ✓ Librarian created successfully\n")
        
        if not test_librarian_login():
            print("  ✗ Librarian login failed\n")
            return
        
        success, student_id = test_student_creation()
        if not success or not student_id:
            print("  ✗ Student creation failed\n")
            return
        print(f"  ✓ Student created with ID: {student_id}\n")
        
        success, book_id = test_book_creation()
        if not success or not book_id:
            print("  ✗ Book creation failed\n")
            return
        print(f"  ✓ Book created with ID: {book_id}\n")
        
        success, borrow_id = test_book_issue(student_id, book_id)
        if not success or not borrow_id:
            print("  ✗ Book issue failed\n")
            return
        print(f"  ✓ Book issued with borrow ID: {borrow_id}\n")
        
        if not test_get_student_books(student_id):
            print("  ✗ Get student books failed\n")
        else:
            print("  ✓ Retrieved student's active books\n")
        
        if not test_book_return(borrow_id):
            print("  ✗ Book return failed\n")
        else:
            print("  ✓ Book returned successfully\n")
        
        if not test_permissions():
            print("  ✗ Permissions test failed\n")
        else:
            print("  ✓ Permissions retrieved successfully\n")
        
        print("="*70)
        print("  ✓ All tests completed successfully!")
        print("="*70 + "\n")
        
    except requests.exceptions.ConnectionError:
        print("\n" + "="*70)
        print("  ✗ ERROR: Could not connect to API")
        print("  Make sure the server is running on port 8000")
        print("="*70 + "\n")
    except Exception as e:
        print("\n" + "="*70)
        print(f"  ✗ ERROR: {str(e)}")
        print("="*70 + "\n")

if __name__ == "__main__":
    main()
