"""api/security_alerts.py — FR133 security alert emails.

Alerts go only to verified accounts that have "Security alerts" switched on in
Profile & Settings. Emails are sent after the response, through FastAPI's
BackgroundTasks, so sign-in and password changes are not slowed by the Gmail API.
"""
from __future__ import annotations

import asyncio
import functools
from typing import Optional

from fastapi import BackgroundTasks
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import get_settings
from db.models.orm_models import AuditLog, User
from services.email import send_security_alert


def _wants_alerts(user: User) -> bool:
    return bool(
        user.email and user.is_verified and getattr(user, "notif_security_alerts", True)
    )


def _queue(bg: Optional[BackgroundTasks], user: User, subject: str, headline: str,
           details: list, ip: Optional[str]) -> None:
    if not _wants_alerts(user):
        return
    # Pass plain values: the ORM object is detached once the request ends.
    args = (user.email, user.first_name or "", subject, headline, details, ip)
    if bg is not None:
        bg.add_task(send_security_alert, *args)
        return
    # No BackgroundTasks: the request ends in an error response, which never runs
    # them. Send from a worker thread instead, without waiting for it.
    try:
        loop = asyncio.get_running_loop()
        fut = loop.run_in_executor(None, functools.partial(send_security_alert, *args))
        _pending.add(fut)
        fut.add_done_callback(_pending.discard)
    except RuntimeError:  # no event loop (not expected inside a request)
        send_security_alert(*args)


# Keeps fire-and-forget sends referenced until they finish
_pending: set = set()


def alert_password_changed(bg: BackgroundTasks, user: User, ip: Optional[str],
                           via_reset: bool = False) -> None:
    how = "with a password reset link" if via_reset else "from Profile & Settings"
    _queue(
        bg, user,
        subject="Your IMPT password was changed",
        headline="Your password was changed",
        details=[
            f"The password for your IMPT account was changed {how}.",
            "Every device that was signed in has been signed out.",
        ],
        ip=ip,
    )


def alert_account_locked(user: User, ip: Optional[str]) -> None:
    """Called on the sign-in that fails with the lockout, so it can't use
    BackgroundTasks (error responses don't run them)."""
    s = get_settings()
    _queue(
        None, user,
        subject="Your IMPT account was locked",
        headline="Too many failed sign-in attempts",
        details=[
            f"Someone entered the wrong password for your account "
            f"{s.LOGIN_MAX_ATTEMPTS} times in a row.",
            f"Sign-in is locked for {s.LOGIN_LOCKOUT_MINUTES} minutes.",
        ],
        ip=ip,
    )


async def is_new_sign_in_ip(db: AsyncSession, user: User, ip: Optional[str]) -> bool:
    """True if the user has signed in before, but never from this IP address.

    Call it before the current sign-in is written to the audit log. A first-ever
    sign-in is not "new" (there is nothing to compare it with).
    """
    if not ip or ip == "unknown":
        return False
    base = (
        select(func.count())
        .select_from(AuditLog)
        .where(AuditLog.user_id == user.id, AuditLog.action == "login")
    )
    previous = await db.scalar(base)
    if not previous:
        return False
    from_this_ip = await db.scalar(base.where(AuditLog.ip_address == ip))
    return not from_this_ip


def alert_new_ip(bg: BackgroundTasks, user: User, ip: Optional[str]) -> None:
    _queue(
        bg, user,
        subject="New sign-in to your IMPT account",
        headline="New sign-in from a new IP address",
        details=[
            "Your IMPT account was just signed in to from an IP address "
            "it hasn't been signed in from before.",
            "If this was you, you don't need to do anything.",
        ],
        ip=ip,
    )
