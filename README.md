# Library Management System - Backend API

Production-ready REST API for library management with role-based access control, book inventory, and student borrowing system.

## Quick Start

### Install & Run
```bash
pip install -r requirements.txt
cp .env.example .env  # Configure database credentials
python startup.py     # Or: uvicorn app.main:app --reload
```

Server: **http://localhost:8000**

## API Documentation

- **Swagger UI**: http://localhost:8000/docs (Interactive testing)
- **ReDoc**: http://localhost:8000/redoc
- **API Spec**: See `API_SPEC.json` (Machine-readable for AI agents)

## Key Features

✅ JWT Authentication (60-min tokens)
✅ Role-Based Access (Admin, Librarian, Student)
✅ Admin via Secret Key
✅ Student & Book Management  
✅ Book Borrowing & Returns
✅ Inventory Tracking
✅ Zero Crashes (All errors handled)
✅ CORS Configured

## 3 User Roles

| Role | Capabilities |
|------|---|
| **Admin** | Create users, manage all resources |
| **Librarian** | Manage students, books, issue/return |
| **Student** | View profile, books, history |

## Database Setup

```sql
CREATE DATABASE library_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Update `.env`:
```
DATABASE_URL=mysql+pymysql://root:password@localhost:3306/library_db
SECRET_KEY=your-secret-key
ADMIN_SECRET_KEY=your-admin-secret-key
```

## API Endpoints

See `API_SPEC.json` for complete endpoint documentation.

Quick reference:
- **Auth**: `/auth/login`, `/auth/create-admin`, `/auth/me`
- **Books**: `/books` (CRUD)
- **Students**: `/students` (CRUD)
- **Borrowing**: `/borrows/issue`, `/borrows/return/{id}`
- **Permissions**: `/permissions/*`
- **Admin**: `/admin/librarians` (CRUD)

## Testing

```bash
python test_api.py
```

Complete automated test of all features.

## Health Check

```bash
curl http://localhost:8000/health
```

Response: `{"status": "ok"}`

---

**Backend is production-ready. Ready for frontend build!**
