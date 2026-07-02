# Frontend Implementation Guide for AI Agent

## Overview

This guide provides all necessary information for an AI agent to build a professional frontend that integrates with the Library Management System API.

## API Base URL
```
http://localhost:8000
```

## Authentication

### JWT Token Handling
1. User logs in → receives `access_token`
2. Store token in localStorage: `localStorage.setItem('token', access_token)`
3. Send token with every request: `Authorization: Bearer <token>`
4. Token expires after 60 minutes
5. Show "Login Required" when token expires (401 response)

### Login Flow
```
POST /auth/login
{
  "email": "user@example.com",
  "password": "password123"
}

Response:
{
  "access_token": "eyJhbGciOiJIUzI1NiI...",
  "token_type": "bearer"
}
```

## Screens to Build

### 1. Login Page (`/login`)
- Email input field
- Password input field
- "Login" button
- Display error messages
- Success → Redirect to dashboard based on role

**Request**:
```
POST /auth/login
```

**Error Handling**:
- 401: "Incorrect email or password"
- 400: "User account is inactive"

---

### 2. Admin Dashboard (`/admin`)
**Access**: Admin only (401 if not admin)

#### 2a. Librarian Management Tab
- **List Librarians**
  - GET `/admin/librarians/` (with pagination: skip, limit)
  - Show: ID, Username, Email, Status
  - Buttons: View, Edit, Deactivate
  
- **Create Librarian**
  - Form fields: Username, Email, Password
  - POST `/admin/librarians/`
  - Success: Show in list
  - Error: Display validation errors

- **Edit Librarian**
  - GET `/admin/librarians/{id}` (to populate form)
  - PUT `/admin/librarians/{id}`
  - Editable fields: username, email

- **Deactivate Librarian**
  - DELETE `/admin/librarians/{id}`
  - Confirm dialog before delete

#### 2b. Student Management Tab
- **List Students**
  - GET `/students/`
  - Show: ID, Full Name, Roll Number, Department, Email
  - Pagination support
  - Filter by department

- **Create Student**
  - Form fields: Full Name, Roll Number, Department, Phone, Email
  - POST `/students/`
  - Unique validation: Roll Number, Email

- **Edit Student**
  - PUT `/students/{id}`
  - Same fields as create

- **Deactivate Student**
  - DELETE `/students/{id}`

#### 2c. Book Management Tab
- **List Books**
  - GET `/books/` (with pagination)
  - Show: ID, Title, Author, ISBN, Category, Quantity
  - Filter by category
  - Search capability

- **Create Book**
  - Form fields: Title, Author, ISBN, Publisher, Year, Category, Quantity
  - POST `/books/`
  - Unique validation: ISBN
  - Year validation: 1000-2100
  - Quantity validation: >= 0

- **Edit Book**
  - PUT `/books/{id}`
  - Show current quantity
  - Update any field

- **Delete Book**
  - DELETE `/books/{id}`
  - Confirm dialog

#### 2d. Borrowing Management Tab
- **List All Borrows**
  - GET `/borrows/` with optional status filter
  - Show: Borrow ID, Student Name, Book Title, Issue Date, Due Date, Return Date, Status
  - Status options: "issued", "returned", "overdue"
  - Color code: issued (yellow), returned (green), overdue (red)

- **Issue Book**
  - Form: Select Student, Select Book, Due Date (in days, default 14)
  - POST `/borrows/issue`
  - Validate: Student exists & active, Book has quantity > 0
  - Auto-decrease book quantity

- **Return Book**
  - Search for active borrow → Click "Return"
  - POST `/borrows/return/{borrow_id}`
  - Auto-increase book quantity
  - Update status to "returned"

#### 2e. Reports Tab
- **Student Borrowing Summary**
  - Student ID input → GET `/borrows/student/{id}/history`
  - Show table: Book, Issue Date, Due Date, Return Date, Status

- **Overdue Books**
  - GET `/borrows/` with status_filter="overdue"
  - Highlight overdue items
  - Show days overdue

- **Inventory Report**
  - GET `/books/`
  - Show books with low quantity (< 3)
  - List by category

---

### 3. Librarian Dashboard (`/librarian`)
**Access**: Librarian only

#### 3a. Student Management
- Same as Admin (List, Create, Edit, Deactivate)

#### 3b. Book Management
- Same as Admin (List, Create, Edit - no delete permission)

#### 3c. Issue/Return Books
- Same as Admin

#### 3d. Student Borrowing Records
- GET `/borrows/student/{id}/history`
- Show student's complete borrowing history

---

### 4. Student Portal (`/student`)
**Access**: Student with student_id parameter

#### 4a. My Profile Tab
- GET `/students/me?student_id={id}`
- Display: Full Name, Roll Number, Department, Email, Phone
- Show: Active Borrows Count, Total Books Borrowed
- Edit button (limited fields)

#### 4b. My Books Tab
- GET `/borrows/my-borrows/active?student_id={id}`
- Show: Book Title, Author, Issue Date, Due Date, Days Remaining
- Color code: Green if days remaining > 7, Yellow if 3-7, Red if < 3
- Status indicator: "Due Soon" if < 7 days

#### 4c. Borrowing History Tab
- GET `/borrows/my-borrows/history?student_id={id}`
- Show: Book Title, Issue Date, Due Date, Return Date, Status
- Pagination support

#### 4d. Available Books Tab
- GET `/books/` (show all books)
- Display: Title, Author, ISBN, Category, Quantity Available
- Filter by category
- Search functionality

---

### 5. Admin Registration Page (`/register-admin`)
**Access**: Before first admin created

- Form fields: Username, Email, Password, Secret Key
- POST `/auth/create-admin`
- Show: "Admin created successfully" or error
- Redirect to login on success

---

## Error Handling

### HTTP Status Codes
- **200**: Success
- **201**: Created
- **400**: Bad Request (validation error, duplicate, etc.)
- **401**: Unauthorized (invalid token, not logged in)
- **403**: Forbidden (insufficient permissions)
- **404**: Not Found (resource doesn't exist)
- **409**: Conflict (duplicate email, ISBN, roll_number, username)
- **422**: Validation Error
- **500**: Server Error

### Error Response Format
```json
{
  "success": false,
  "message": "Error message",
  "errors": [
    {
      "field": "email",
      "message": "Invalid email format"
    }
  ]
}
```

### Display Strategy
- Show error messages in red toast notifications
- Field-level errors below input fields
- 401 errors → Redirect to login
- 403 errors → Show "Access Denied" message
- 404 errors → Show "Not found" message

---

## Data Models

### User
```json
{
  "id": 1,
  "username": "admin",
  "email": "admin@example.com",
  "role": "admin",
  "is_active": true,
  "created_at": "2024-01-01T12:00:00",
  "updated_at": "2024-01-01T12:00:00"
}
```

### Student
```json
{
  "id": 1,
  "full_name": "John Doe",
  "roll_number": "CS001",
  "department": "Computer Science",
  "phone_number": "9876543210",
  "email": "john@university.edu",
  "is_active": 1,
  "total_books_borrowed": 3,
  "active_borrows": 2,
  "created_at": "2024-01-01T12:00:00",
  "updated_at": "2024-01-01T12:00:00"
}
```

### Book
```json
{
  "id": 1,
  "title": "Python Programming",
  "author": "Guido van Rossum",
  "isbn": "978-0596007974",
  "publisher": "O'Reilly",
  "publication_year": 2023,
  "category": "Programming",
  "quantity": 5,
  "created_by": 1,
  "created_at": "2024-01-01T12:00:00",
  "updated_at": "2024-01-01T12:00:00"
}
```

### Borrow
```json
{
  "id": 1,
  "student_id": 1,
  "book_id": 1,
  "issued_by": 1,
  "issue_date": "2024-01-01T12:00:00",
  "due_date": "2024-01-15T12:00:00",
  "return_date": null,
  "status": "issued",
  "created_at": "2024-01-01T12:00:00",
  "updated_at": "2024-01-01T12:00:00"
}
```

---

## UI/UX Patterns

### Navigation
- **Admin**: Dashboard > Librarians | Students | Books | Borrowing | Reports | Logout
- **Librarian**: Dashboard > Students | Books | Borrowing | Logout
- **Student**: Portal > Profile | My Books | History | Available Books | Logout

### Forms
- Use required field indicators (*)
- Show validation errors immediately below fields
- Disable submit button while loading
- Show success message after submission
- Clear form on success

### Tables
- Show pagination: "Showing X to Y of Z"
- Next/Previous buttons
- Jump to page input
- Sort by column (optional)
- Row hover effects

### Lists
- Show "No records found" when empty
- Loading skeleton screens
- Infinite scroll (optional) or pagination

### Modals
- Confirm dialogs for delete operations
- Show loading state during requests
- Disable buttons during processing
- Close on success

### Notifications
- **Success**: Green toast, auto-dismiss after 3s
- **Error**: Red toast, manual dismiss
- **Info**: Blue toast, auto-dismiss after 5s
- **Warning**: Yellow toast

### Color Coding
- **Green**: Success, Available, Active
- **Red**: Error, Overdue, Inactive
- **Yellow**: Warning, Due Soon (< 7 days)
- **Blue**: Info, In Progress

---

## API Integration Checklist

### Authentication
- [ ] Implement login form
- [ ] Store JWT token securely
- [ ] Add token to all requests
- [ ] Handle token expiration
- [ ] Implement logout (clear token)

### Admin Dashboard
- [ ] Librarian CRUD
- [ ] Student CRUD
- [ ] Book CRUD
- [ ] Issue/Return book
- [ ] View borrowing records
- [ ] Reports

### Librarian Dashboard
- [ ] Student CRUD (no delete)
- [ ] Book CRUD (no delete)
- [ ] Issue/Return book
- [ ] View borrowing records

### Student Portal
- [ ] View own profile
- [ ] View active borrowed books
- [ ] View borrowing history
- [ ] Browse available books

### Error Handling
- [ ] Validate all inputs
- [ ] Show error messages
- [ ] Handle 401/403 properly
- [ ] Handle 404 errors
- [ ] Handle network errors

### Permissions
- [ ] Check user role
- [ ] Hide/Show menu items based on role
- [ ] Disable/Enable buttons based on permissions
- [ ] Redirect unauthorized access

---

## Example API Calls

### Login
```javascript
POST /auth/login
{
  "email": "admin@library.com",
  "password": "Admin@123456"
}
```

### Create Student
```javascript
POST /students/
Authorization: Bearer <token>
{
  "full_name": "John Doe",
  "roll_number": "CS001",
  "department": "Computer Science",
  "phone_number": "9876543210",
  "email": "john@university.edu"
}
```

### Issue Book
```javascript
POST /borrows/issue
Authorization: Bearer <token>
{
  "student_id": 1,
  "book_id": 1,
  "due_date_days": 14
}
```

### Get Student Books
```javascript
GET /borrows/my-borrows/active?student_id=1
Authorization: Bearer <token>
```

### Return Book
```javascript
POST /borrows/return/1
Authorization: Bearer <token>
```

---

## Performance Optimization

1. **Pagination**: Always use skip/limit
2. **Caching**: Cache user role in localStorage
3. **Lazy Loading**: Load data on demand
4. **Debouncing**: Debounce search inputs
5. **Error Recovery**: Implement retry logic

---

## Testing Workflow

1. Create Admin account (secret key required)
2. Login as Admin
3. Create Librarian account
4. Login as Librarian
5. Create Student
6. Create Book
7. Issue book to student
8. Login as Student
9. View borrowed books
10. Librarian returns book

---

**This guide provides all information needed to build a complete, professional frontend!**
