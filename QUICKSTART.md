# Quick Start Guide - Library Management System

## Setup & Installation

### Prerequisites
- Python 3.14+
- pip package manager

### Installation Steps

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Environment** (`.env` already configured for development)
   ```
   DATABASE_URL=sqlite:///./library.db
   SECRET_KEY=your-super-secret-key-change-this-in-production-12345
   ADMIN_SECRET_KEY=your-super-secret-key-change-this-in-production-12345
   ```

## Running the Application

### Development Server
```bash
uvicorn app.main:app --reload
```
Server will start at `http://localhost:8000`

### API Documentation
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Testing

### Run All Tests
```bash
python -m pytest tests/ -v
```

### Run Specific Test
```bash
python -m pytest tests/test_admin_registration.py::test_admin_registration_success -v
```

### Run with Coverage
```bash
python -m pytest tests/ --cov=app --cov-report=html
```

## API Usage Examples

### 1. Register Admin (First Time)
```bash
curl -X POST http://localhost:8000/admin/register \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Admin User",
    "email": "admin@library.com",
    "username": "admin",
    "password": "SecurePass123!",
    "admin_secret_key": "your-super-secret-key-change-this-in-production-12345"
  }'
```

### 2. Register Librarian
```bash
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "librarian1",
    "email": "librarian@library.com",
    "password": "LibPass123!"
  }'
```

### 3. Login
```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "librarian@library.com",
    "password": "LibPass123!"
  }'
```

### 4. Get Current User Profile (Authenticated)
```bash
curl -X GET http://localhost:8000/auth/me \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

### 5. Create Book (Authenticated)
```bash
curl -X POST http://localhost:8000/books/ \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "The Great Gatsby",
    "author": "F. Scott Fitzgerald",
    "isbn": "9780743273565",
    "publisher": "Scribner",
    "publication_year": 1925,
    "category": "Fiction",
    "quantity": 5
  }'
```

### 6. List Books (Authenticated)
```bash
curl -X GET "http://localhost:8000/books/?skip=0&limit=10" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

## Project Structure

```
backend/
├── app/
│   ├── core/
│   │   ├── config.py          # Configuration settings
│   │   ├── dependencies.py     # Dependency injection
│   │   ├── exceptions.py       # Custom exceptions
│   │   ├── logging.py          # Logging utilities
│   │   └── security.py         # JWT & password hashing
│   ├── models/
│   │   ├── user.py             # User model
│   │   └── book.py             # Book model
│   ├── routers/
│   │   ├── auth.py             # Authentication routes
│   │   ├── admin.py            # Admin routes
│   │   └── books.py            # Book management routes
│   ├── schemas/
│   │   ├── user.py             # User schemas
│   │   └── book.py             # Book schemas
│   ├── database.py             # Database connection
│   └── main.py                 # FastAPI app
├── tests/
│   ├── test_admin_creation.py  # Admin tests
│   └── test_admin_registration.py  # Registration tests
├── alembic/                    # Database migrations
├── requirements.txt            # Dependencies
├── .env                        # Environment variables
└── README.md                   # Documentation
```

## Troubleshooting

### Issue: "Database locked"
**Solution**: Delete `library.db` and restart server (development only)

### Issue: "Invalid token"
**Solution**: Make sure you're including the full token from login response

### Issue: "Admin privileges required"
**Solution**: Use admin account or ask admin to create your role

## Production Deployment

### Before Going Live:

1. **Update Database**
   ```bash
   # Change .env to production MySQL
   DATABASE_URL=mysql+pymysql://user:password@localhost:3306/library_db
   
   # Run migrations
   alembic upgrade head
   ```

2. **Update Secrets**
   ```bash
   # Generate new SECRET_KEY and ADMIN_SECRET_KEY
   # Update in .env or environment variables
   ```

3. **Run Tests**
   ```bash
   python -m pytest tests/ -v
   ```

4. **Deploy with Gunicorn**
   ```bash
   gunicorn app.main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker
   ```

## Support

For issues or questions:
- Check API documentation at `/docs`
- Review test cases in `tests/` directory
- Check logs for error details
- Review `FIX_REPORT.md` for recent fixes

---
**Version**: 1.0.0  
**Status**: Production Ready for Development
