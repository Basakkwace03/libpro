"""Explicit administrator bootstrap utility.
 
Usage:
    Set BOOTSTRAP_ADMIN=true, ADMIN_EMAIL and ADMIN_PASSWORD in the environment,
    then run: python create_admin.py
 
The script never contains a default administrator password and never resets an
existing administrator's password automatically.
"""
 
import importlib
 
from config.settings import (
    ADMIN_EMAIL,
    ADMIN_FULL_NAME,
    ADMIN_PASSWORD,
    BOOTSTRAP_ADMIN,
)
from database import SessionLocal
from auth.hashing import hash_password
 
MODEL_MODULES = [
    "models.user",
    "models.book",
    "models.borrow",
    "models.borrow_request",
    "models.return_request",
    "models.reservation",
    "models.fine",
    "models.notification",
    "models.member",
]
 
for module_name in MODEL_MODULES:
    try:
        importlib.import_module(module_name)
    except ModuleNotFoundError:
        pass
 
from models.user import User
 
 
def create_admin():
    if not BOOTSTRAP_ADMIN:
        raise RuntimeError(
            "Administrator bootstrap is disabled. Set BOOTSTRAP_ADMIN=true "
            "for this one-time operation."
        )
 
    db = SessionLocal()
    try:
        existing_admin = db.query(User).filter(User.email == ADMIN_EMAIL).first()
        if existing_admin:
            if str(existing_admin.role or "").upper() not in {"ADMIN", "ADMINISTRATOR"}:
                raise RuntimeError(
                    "ADMIN_EMAIL already belongs to a non-administrator account."
                )
            print("Administrator already exists; no password was changed.")
            return
 
        admin = User(
            full_name=ADMIN_FULL_NAME,
            email=ADMIN_EMAIL,
            password_hash=hash_password(ADMIN_PASSWORD),
            role="ADMIN",
            is_active=True,
        )
        db.add(admin)
        db.commit()
        print("Administrator account created successfully.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
 
 
if __name__ == "__main__":
    create_admin()
