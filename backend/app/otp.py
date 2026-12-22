"""Issue and verify hashed, single-use 6-digit OTPs."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .emailer import send_otp_email
from .models import AuthOTP, User
from .security import OTP_MAX_ATTEMPTS, OTP_TTL, RESEND_COOLDOWN, generate_otp, hash_otp, verify_otp


def _aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def latest_otp(db: Session, user_id: int, purpose: str) -> AuthOTP | None:
    return db.scalars(
        select(AuthOTP)
        .where(AuthOTP.user_id == user_id, AuthOTP.purpose == purpose)
        .order_by(AuthOTP.created_at.desc())
    ).first()


def issue_otp(db: Session, user: User, purpose: str, target_email: str, *, enforce_cooldown: bool = False) -> str:
    now = datetime.now(timezone.utc)
    if enforce_cooldown:
        prev = latest_otp(db, user.id, purpose)
        created = _aware(prev.created_at) if prev else None
        if created and now - created < RESEND_COOLDOWN and prev and prev.consumed_at is None:
            wait = int((RESEND_COOLDOWN - (now - created)).total_seconds())
            raise HTTPException(status_code=429, detail=f"Please wait {max(wait, 1)} seconds before requesting another code.")

    # Invalidate outstanding codes for this purpose.
    for row in db.scalars(select(AuthOTP).where(
        AuthOTP.user_id == user.id, AuthOTP.purpose == purpose, AuthOTP.consumed_at.is_(None)
    )):
        row.consumed_at = now

    code = generate_otp()
    db.add(AuthOTP(
        user_id=user.id, purpose=purpose, target_email=target_email.lower(),
        code_hash=hash_otp(code), expires_at=now + OTP_TTL, attempts=0,
    ))
    db.commit()
    send_otp_email(target_email, purpose, code)
    return code


def consume_otp(db: Session, user: User, purpose: str, code: str) -> AuthOTP:
    now = datetime.now(timezone.utc)
    row = latest_otp(db, user.id, purpose)
    if not row or row.consumed_at is not None:
        raise HTTPException(status_code=400, detail="No active verification code. Request a new one.")
    expires = _aware(row.expires_at)
    if expires and now > expires:
        raise HTTPException(status_code=400, detail="This code has expired. Request a new one.")
    if row.attempts >= OTP_MAX_ATTEMPTS:
        raise HTTPException(status_code=429, detail="Too many incorrect attempts. Request a new code.")

    if not verify_otp(code, row.code_hash):
        row.attempts += 1
        db.commit()
        remaining = OTP_MAX_ATTEMPTS - row.attempts
        if remaining <= 0:
            raise HTTPException(status_code=429, detail="Too many incorrect attempts. Request a new code.")
        raise HTTPException(status_code=400, detail=f"Incorrect code. {remaining} attempt(s) remaining.")

    row.consumed_at = now
    db.commit()
    return row
