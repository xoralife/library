import unittest
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.database import Base
from app.models.user import User
from app.core.security import get_password_hash, verify_password, create_access_token
from app.schemas.user import UserLogin
from datetime import timedelta


class AdminCreationTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        self.session = self.SessionLocal()

    def tearDown(self):
        self.session.close()
        Base.metadata.drop_all(bind=self.engine)

    def test_login_with_email_and_password_payload(self):
        user = User(
            name="Login User",
            username="loginuser",
            email="login@example.com",
            hashed_password=get_password_hash("StrongPass123!"),
            role="librarian",
            is_active=True,
        )
        self.session.add(user)
        self.session.commit()

        login_data = UserLogin(email="login@example.com", password="StrongPass123!")
        user_fetched = self.session.query(User).filter(User.email == login_data.email).first()
        
        self.assertIsNotNone(user_fetched)
        self.assertTrue(verify_password(login_data.password, user_fetched.hashed_password))
        
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        token = create_access_token(
            data={
                "user_id": user_fetched.id,
                "username": user_fetched.username,
                "role": user_fetched.role
            },
            expires_delta=access_token_expires,
        )
        
        self.assertIsNotNone(token)
        self.assertTrue(len(token) > 0)

    def test_create_admin_with_valid_credentials(self):
        admin = User(
            name="Admin User",
            username="adminuser",
            email="admin@example.com",
            hashed_password=get_password_hash("StrongPass123!"),
            role="admin",
            is_active=True,
        )
        self.session.add(admin)
        self.session.commit()

        saved_admin = self.session.query(User).filter(User.email == "admin@example.com").first()
        self.assertIsNotNone(saved_admin)
        self.assertEqual(saved_admin.role, "admin")

    def test_admin_password_hashing(self):
        password = "StrongPass123!"
        hashed = get_password_hash(password)
        
        self.assertNotEqual(password, hashed)
        self.assertTrue(verify_password(password, hashed))
        self.assertFalse(verify_password("WrongPassword", hashed))


if __name__ == "__main__":
    unittest.main()
