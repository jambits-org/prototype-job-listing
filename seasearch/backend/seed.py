"""
Seed script: ensures a default admin account exists.
No more demo data — real data comes from actual usage.
"""
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from db import SessionLocal, engine, Base
import models  # noqa – registers all ORM models
from models import User
from auth import hash_password


DEFAULT_ADMIN_EMAIL = "admin@jambits.io"
DEFAULT_ADMIN_PASSWORD = "admin123"  # Change in production
DEFAULT_ADMIN_NAME = "Jambits Admin"


def ensure_admin(db=None):
    """Create default admin if no admin exists. Safe to call on every startup."""
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True

    try:
        admin_exists = db.query(User).filter_by(role="admin").first()
        if admin_exists:
            print("Seed: admin already exists, skipping.")
            return

        print("Seed: creating default admin account...")
        admin = User(
            id=str(uuid.uuid4()),
            name=DEFAULT_ADMIN_NAME,
            email=DEFAULT_ADMIN_EMAIL,
            password_hash=hash_password(DEFAULT_ADMIN_PASSWORD),
            role="admin",
            company="Jambits",
            avatar_initials="JA",
            status="active",
        )
        db.add(admin)
        db.commit()
        print(f"  ✓ Admin created: {DEFAULT_ADMIN_EMAIL} / {DEFAULT_ADMIN_PASSWORD}")
        print("  ⚠ Change the default password after first login!")

    finally:
        if close_db:
            db.close()


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    ensure_admin()
