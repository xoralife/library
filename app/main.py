from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from app.database import engine, Base
from app.models.user import User
from app.models.book import Book
from app.models.student import Student
from app.models.borrow import BookBorrow
from app.routers import auth, books, admin, students, borrows, permissions
from app.middleware import IPAddressMiddleware
from app.core.exceptions import setup_exception_handlers


# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Library Management System",
    description="A production-ready REST API for managing a library with JWT authentication, role-based access control, admin registration, and book management",
    version="1.0.0",
    swagger_ui_parameters={"persistAuthorization": True},
)


def custom_openapi():
    """Customize OpenAPI schema with global security requirement."""
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    # Apply global security requirement for protected endpoints
    openapi_schema["security"] = [{"BearerAuth": []}]
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi

# Add middleware (order matters - add IP middleware before other middleware)
app.add_middleware(IPAddressMiddleware)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(books.router)
app.include_router(admin.router, prefix="/admin")
app.include_router(students.router)
app.include_router(borrows.router)
app.include_router(permissions.router)

# Setup exception handlers
setup_exception_handlers(app)


@app.get("/")
def root():
    """Welcome endpoint."""
    return {
        "message": "Welcome to the Library Management System API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc"
    }


@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "ok"}
