"""Gmail SMTP helper. Fails closed when SMTP is not configured (unless AUTH_DEV_EXPOSE_OTP)."""
from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from fastapi import HTTPException

from .config import settings

log = logging.getLogger(__name__)

# Tests can replace this with a mock that records outbound mail.
send_impl = None


def smtp_configured() -> bool:
    return settings.smtp_configured


def send_otp_email(to_email: str, purpose: str, code: str) -> None:
    subjects = {
        "password_reset": "ReviewLens password reset code",
        "recovery_verify": "ReviewLens recovery email verification",
        "login_2fa": "ReviewLens sign-in verification code",
    }
    bodies = {
        "password_reset": f"Your ReviewLens password reset code is {code}. It expires in 12 minutes.",
        "recovery_verify": f"Your ReviewLens recovery-email verification code is {code}. It expires in 12 minutes.",
        "login_2fa": f"Your ReviewLens sign-in code is {code}. It expires in 12 minutes.",
    }
    subject = subjects.get(purpose, "ReviewLens verification code")
    body = bodies.get(purpose, f"Your ReviewLens code is {code}. It expires in 12 minutes.")

    if send_impl is not None:
        send_impl(to_email, subject, body, code, purpose)
        return

    if not smtp_configured():
        if settings.auth_dev_expose_otp:
            log.warning("SMTP not configured; OTP for %s (%s) exposed because AUTH_DEV_EXPOSE_OTP=true", to_email, purpose)
            return
        raise HTTPException(
            status_code=503,
            detail="Email delivery is not configured. Set SMTP_HOST, SMTP_USER and SMTP_PASSWORD to send Gmail codes.",
        )

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.smtp_from or settings.smtp_user
    msg["To"] = to_email
    msg.set_content(body)

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
            if settings.smtp_use_tls:
                smtp.starttls()
            smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(msg)
    except HTTPException:
        raise
    except Exception as exc:
        log.exception("SMTP send failed")
        raise HTTPException(status_code=503, detail=f"Could not send email via Gmail SMTP: {exc}") from exc
