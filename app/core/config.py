import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Application configuration settings."""

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", "mysql+pymysql://root:@localhost:3306/library_db"
    )
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
    ADMIN_SECRET_KEY: str = os.getenv("ADMIN_SECRET_KEY", "your-super-secret-key-change-this-in-production-12345")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

    # First admin credentials for initial setup
    FIRST_ADMIN_USERNAME: str = os.getenv("FIRST_ADMIN_USERNAME", "admin")
    FIRST_ADMIN_EMAIL: str = os.getenv("FIRST_ADMIN_EMAIL", "admin@library.com")
    FIRST_ADMIN_PASSWORD: str = os.getenv("FIRST_ADMIN_PASSWORD", "Admin@123456")


settings = Settings()
