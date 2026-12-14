import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

import config
import models
from database import get_db

SESSION_COOKIE_NAME = config.SESSION_COOKIE_NAME
SESSION_DURATION_DAYS = config.SESSION_DURATION_DAYS


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return hmac.compare_digest(dk.hex(), expected_hex)


def create_user_session(db: Session, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(days=SESSION_DURATION_DAYS)
    session = models.UserSession(
        token=token,
        user_id=user_id,
        expires_at=expires_at
    )
    db.add(session)
    db.commit()
    return token


def delete_user_session(db: Session, token: str) -> None:
    db.query(models.UserSession).filter(models.UserSession.token == token).delete()
    db.commit()


def get_user_from_request(request: Request, db: Session) -> Optional[models.User]:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        return None

    session = db.query(models.UserSession).filter(
        models.UserSession.token == token
    ).first()
    if not session:
        return None

    expires_at = session.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at < datetime.now(timezone.utc):
        db.delete(session)
        db.commit()
        return None

    return db.query(models.User).filter(models.User.id == session.user_id).first()


def get_current_user(
    request: Request,
    db: Session = Depends(get_db)
) -> models.User:
    user = get_user_from_request(request, db)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please log in."
        )
    return user
