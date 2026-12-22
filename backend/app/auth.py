"""Authentication, profile, password, recovery email, and Gmail 2FA routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from jwt import InvalidTokenError
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .deps import get_current_user
from .emailer import smtp_configured
from .models import User
from .otp import consume_otp, issue_otp
from .schemas import (
    ChangePasswordRequest,
    Disable2FARequest,
    ForgotPasswordRequest,
    LoginRequest,
    ProfileUpdate,
    RecoveryEmailStart,
    RecoveryEmailVerify,
    Resend2FARequest,
    ResetPasswordRequest,
    SecurityStatus,
    SignupRequest,
    TokenResponse,
    TwoFactorChallenge,
    UserPublic,
    Verify2FARequest,
)
from .security import (
    create_access_token,
    create_challenge_token,
    decode_token,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])
THEMES = {"aurora", "midnight", "sunset", "emerald"}


def _norm_email(email: str) -> str:
    return email.strip().lower()


def _public(user: User) -> UserPublic:
    return UserPublic(
        id=user.id, email=user.email, name=user.name, theme_preference=user.theme_preference,
        default_location=user.default_location, recovery_email=user.recovery_email,
        recovery_email_verified=bool(user.recovery_email_verified),
        two_factor_enabled=bool(user.two_factor_enabled),
    )


def _otp_payload(code: str) -> dict:
    return {"dev_otp": code} if settings.auth_dev_expose_otp else {}


@router.post("/signup", response_model=TokenResponse)
def signup(body: SignupRequest, db: Session = Depends(get_db)):
    email = _norm_email(body.email)
    if "@" not in email:
        raise HTTPException(400, "Enter a valid email address.")
    if db.scalars(select(User).where(User.email == email)).first():
        raise HTTPException(409, "An account with this email already exists.")
    user = User(
        email=email, name=(body.name or email.split("@")[0]).strip(),
        password_hash=hash_password(body.password),
        theme_preference="aurora", default_location="Chennai, India",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return TokenResponse(access_token=create_access_token(user.id, user.email), user=_public(user))


@router.post("/login")
def login(body: LoginRequest, db: Session = Depends(get_db)):
    email = _norm_email(body.email)
    user = db.scalars(select(User).where(User.email == email)).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password.")
    if user.two_factor_enabled:
        target = user.recovery_email or user.email
        code = issue_otp(db, user, "login_2fa", target)
        payload = TwoFactorChallenge(
            challenge_token=create_challenge_token(user.id, user.email),
            **_otp_payload(code),
        )
        return payload
    return TokenResponse(access_token=create_access_token(user.id, user.email), user=_public(user))


def _user_from_challenge(db: Session, token: str) -> User:
    try:
        payload = decode_token(token, "2fa")
        user = db.get(User, int(payload["sub"]))
    except (InvalidTokenError, KeyError, ValueError):
        raise HTTPException(401, "This sign-in challenge expired. Please log in again.")
    if not user or not user.two_factor_enabled:
        raise HTTPException(401, "Two-factor authentication is not active for this account.")
    return user


@router.post("/login/verify-2fa", response_model=TokenResponse)
def verify_2fa(body: Verify2FARequest, db: Session = Depends(get_db)):
    user = _user_from_challenge(db, body.challenge_token)
    consume_otp(db, user, "login_2fa", body.code)
    return TokenResponse(access_token=create_access_token(user.id, user.email), user=_public(user))


@router.post("/login/resend-2fa")
def resend_2fa(body: Resend2FARequest, db: Session = Depends(get_db)):
    user = _user_from_challenge(db, body.challenge_token)
    target = user.recovery_email or user.email
    code = issue_otp(db, user, "login_2fa", target, enforce_cooldown=True)
    return {"ok": True, "message": "A new code was sent.", **_otp_payload(code)}


@router.get("/me", response_model=UserPublic)
def me(user: User = Depends(get_current_user)):
    return _public(user)


@router.patch("/profile", response_model=UserPublic)
def update_profile(body: ProfileUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.name is not None:
        user.name = body.name.strip() or user.name
    if body.theme_preference is not None:
        theme = body.theme_preference.strip().lower()
        if theme not in THEMES:
            raise HTTPException(400, "Unknown theme.")
        user.theme_preference = theme
    if body.default_location is not None:
        loc = body.default_location.strip()
        if len(loc) < 2:
            raise HTTPException(400, "Enter a delivery city or area.")
        user.default_location = loc
    db.commit()
    db.refresh(user)
    return _public(user)


@router.get("/security", response_model=SecurityStatus)
def security_status(user: User = Depends(get_current_user)):
    return SecurityStatus(
        two_factor_enabled=bool(user.two_factor_enabled),
        recovery_email=user.recovery_email,
        recovery_email_verified=bool(user.recovery_email_verified),
        smtp_configured=smtp_configured(),
    )


@router.post("/password/change")
def change_password(body: ChangePasswordRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(400, "Current password is incorrect.")
    if body.current_password == body.new_password:
        raise HTTPException(400, "Choose a new password that is different from the current one.")
    user.password_hash = hash_password(body.new_password)
    db.commit()
    return {"ok": True, "message": "Password updated."}


@router.post("/password/forgot")
def forgot_password(body: ForgotPasswordRequest, db: Session = Depends(get_db)):
    email = _norm_email(body.email)
    user = db.scalars(select(User).where(User.email == email)).first()
    # Always look successful to callers, but still send when the account exists.
    if not user:
        return {"ok": True, "message": "If that account exists, a reset code was sent."}
    target = user.recovery_email if user.recovery_email_verified and user.recovery_email else user.email
    code = issue_otp(db, user, "password_reset", target)
    return {"ok": True, "message": "If that account exists, a reset code was sent.", **_otp_payload(code)}


@router.post("/password/reset")
def reset_password(body: ResetPasswordRequest, db: Session = Depends(get_db)):
    email = _norm_email(body.email)
    user = db.scalars(select(User).where(User.email == email)).first()
    if not user:
        raise HTTPException(400, "Invalid email or code.")
    consume_otp(db, user, "password_reset", body.code)
    user.password_hash = hash_password(body.new_password)
    db.commit()
    return {"ok": True, "message": "Password reset. You can sign in with the new password."}


@router.post("/recovery-email/start")
def recovery_start(body: RecoveryEmailStart, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    recovery = _norm_email(body.recovery_email)
    if "@" not in recovery:
        raise HTTPException(400, "Enter a valid recovery Gmail address.")
    user.recovery_email = recovery
    user.recovery_email_verified = False
    db.commit()
    code = issue_otp(db, user, "recovery_verify", recovery)
    return {"ok": True, "message": "A verification code was sent to the recovery email.", **_otp_payload(code)}


@router.post("/recovery-email/verify")
def recovery_verify(body: RecoveryEmailVerify, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not user.recovery_email:
        raise HTTPException(400, "Start recovery-email verification first.")
    consume_otp(db, user, "recovery_verify", body.code)
    user.recovery_email_verified = True
    db.commit()
    return {"ok": True, "message": "Recovery email verified.", "recovery_email": user.recovery_email}


@router.post("/2fa/enable")
def enable_2fa(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not user.recovery_email or not user.recovery_email_verified:
        raise HTTPException(400, "Verify a recovery Gmail address before enabling two-factor authentication.")
    user.two_factor_enabled = True
    db.commit()
    return {"ok": True, "two_factor_enabled": True}


@router.post("/2fa/disable")
def disable_2fa(body: Disable2FARequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(400, "Current password is incorrect.")
    user.two_factor_enabled = False
    db.commit()
    return {"ok": True, "two_factor_enabled": False}
