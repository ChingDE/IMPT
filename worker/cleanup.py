"""worker/cleanup.py — removal of uploaded project files.

NFR081  Uploaded project files are deleted FILE_RETENTION_DAYS (default 90) after
        they were last uploaded or used in a test run. Runs daily at 03:00 UTC
        from Celery beat (see beat_schedule in worker/celery_app.py).
FR132   Deleting an account deletes the account's uploaded files; deleting a
        session deletes that session's files.
RA 10173  Personal data is kept for at most DATA_RETENTION_YEARS (default 5) from
        collection: accounts are deleted with all their data that long after
        registration, and security logs that long after they were recorded.
        Runs daily at 03:30 UTC (enforce_data_retention).

Uploads live at <UPLOAD_DIR>/<user_id>/<session_id>/source. The sandbox runs PIT
as root, so build output inside an upload (target/, reports/) belongs to root and
the app's own user (UID 1001) can't delete it. remove_tree() falls back to
deleting through a sandbox container, as the adapters already do for their work
folders.
"""
from __future__ import annotations

import logging
import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import List, Optional, Tuple

log = logging.getLogger(__name__)

FOSS_TMP = Path("/app/foss-tmp")
_SAFE_PART = re.compile(r"^[A-Za-z0-9_-][A-Za-z0-9._-]*$")


def _upload_root() -> Path:
    from config.settings import get_settings
    return Path(get_settings().UPLOAD_DIR)


def _host_roots() -> List[Tuple[Path, Optional[str]]]:
    """Container folder -> the same folder on the host (set for the worker)."""
    return [
        (_upload_root().resolve(), os.environ.get("HOST_UPLOADS_PATH")),
        (FOSS_TMP.resolve(), os.environ.get("HOST_TMP_PATH")),
    ]


def remove_tree(path) -> bool:
    """Delete a folder and everything in it. Returns True if it is gone."""
    path = Path(path)
    if not path.exists():
        return True
    shutil.rmtree(path, ignore_errors=True)
    if not path.exists():
        return True

    # Root-owned leftovers: delete them from a sandbox container.
    target = path.resolve()
    for root, host in _host_roots():
        if not host:
            continue
        try:
            rel = target.relative_to(root)
        except ValueError:
            continue
        if not rel.parts or not all(_SAFE_PART.match(p) for p in rel.parts):
            log.warning("remove_tree: refusing unusual path %s", path)
            return False
        try:
            subprocess.run(
                ["docker", "run", "--rm", "-v", f"{host}:/w", "impt-sandbox:latest",
                 "rm", "-rf", f"/w/{rel.as_posix()}"],
                check=False, timeout=300, capture_output=True,
            )
        except Exception as exc:
            log.warning("remove_tree: sandbox delete failed for %s: %s", path, exc)
        break

    gone = not path.exists()
    if not gone:
        log.warning("remove_tree: could not fully delete %s", path)
    return gone


def _valid_id(value: str) -> bool:
    return bool(value) and bool(_SAFE_PART.match(value)) and value not in (".", "..")


def delete_user_files(user_id: str) -> bool:
    """FR132: delete every file uploaded by this account."""
    if not _valid_id(user_id):
        return False
    ok = remove_tree(_upload_root() / user_id)
    log.info("delete_user_files: user=%s removed=%s", user_id, ok)
    return ok


def delete_session_files(user_id: str, session_id: str) -> bool:
    """Delete the files uploaded for one session."""
    if not (_valid_id(user_id) and _valid_id(session_id)):
        return False
    user_dir = _upload_root() / user_id
    ok = remove_tree(user_dir / session_id)
    try:
        if user_dir.is_dir() and not any(user_dir.iterdir()):
            user_dir.rmdir()
    except OSError:
        pass
    return ok


def _last_used(session_dir: Path) -> float:
    """Newest modification time of the session folder and its source folder.

    Uploading or re-uploading rewrites source/, and a test run adds build output
    to it, so this is the last time the files were uploaded or tested."""
    times = [session_dir.stat().st_mtime]
    src = session_dir / "source"
    if src.is_dir():
        times.append(src.stat().st_mtime)
    return max(times)


def cleanup_old_files(retention_days: Optional[int] = None) -> dict:
    """NFR081: delete uploads not uploaded or tested within the retention period,
    and Stryker sandbox folders in foss-tmp older than 24 hours."""
    from config.settings import get_settings
    days = retention_days if retention_days is not None else get_settings().FILE_RETENTION_DAYS
    now = time.time()
    cutoff = now - days * 86400
    removed_sessions = 0
    removed_tmp = 0

    root = _upload_root()
    if root.is_dir():
        for user_dir in root.iterdir():
            if not user_dir.is_dir():
                continue
            try:
                for session_dir in user_dir.iterdir():
                    if session_dir.is_dir() and _last_used(session_dir) < cutoff:
                        if remove_tree(session_dir):
                            removed_sessions += 1
                if not any(user_dir.iterdir()):
                    user_dir.rmdir()
            except OSError as exc:
                log.warning("cleanup_old_files: could not clean %s: %s", user_dir, exc)

    # Stryker sandbox copies inside the FOSS work folders (not the projects)
    if FOSS_TMP.is_dir():
        for d in FOSS_TMP.iterdir():
            try:
                if d.is_dir() and now - d.stat().st_mtime > 86400:
                    for sd in d.glob(".stryker-tmp/sandbox-*"):
                        if remove_tree(sd):
                            removed_tmp += 1
            except OSError as exc:
                log.warning("cleanup_old_files: could not clean %s: %s", d, exc)

    log.info("cleanup_old_files: removed %d session upload folders, %d sandbox folders",
             removed_sessions, removed_tmp)
    return {"deleted_session_uploads": removed_sessions, "deleted_sandbox_dirs": removed_tmp}


def _years_before(when, years: int):
    try:
        return when.replace(year=when.year - years)
    except ValueError:  # 29 February
        return when.replace(year=when.year - years, day=28)


def enforce_data_retention(years: Optional[int] = None) -> dict:
    """Delete personal data older than the retention period (default 5 years).

    - Accounts registered more than `years` ago are deleted with all their data:
      profile, sessions, jobs and results, saved profiles, tokens, security logs
      and uploaded files. Administrator accounts run the system and are kept.
    - Security log entries recorded more than `years` ago are deleted, including
      ones not linked to an account (for example, failed sign-ins).
    """
    from datetime import datetime
    import sqlalchemy as sa
    from sqlalchemy.orm import Session
    from config.settings import get_settings
    from db.models.orm_models import AuditLog, SavedProfile, User

    s = get_settings()
    years = years if years is not None else s.DATA_RETENTION_YEARS
    cutoff = _years_before(datetime.utcnow(), years)
    removed_users: List[str] = []
    removed_logs = 0

    engine = sa.create_engine(s.DATABASE_URL_SYNC, pool_pre_ping=True)
    try:
        with Session(engine) as db:
            expired = db.scalars(
                sa.select(User).where(User.created_at < cutoff, User.role != "admin")
            ).all()
            for user in expired:
                uid = user.id
                # Not linked from User in the ORM, so remove explicitly
                db.execute(sa.delete(SavedProfile).where(SavedProfile.owner_id == uid))
                # ORM cascades: tokens, sessions -> jobs -> mutant records, audit logs
                db.delete(user)
                db.commit()
                removed_users.append(uid)
            res = db.execute(sa.delete(AuditLog).where(AuditLog.created_at < cutoff))
            removed_logs = res.rowcount or 0
            db.commit()
    finally:
        engine.dispose()

    for uid in removed_users:
        delete_user_files(uid)

    log.info("enforce_data_retention: cutoff %s, deleted %d accounts and %d old log entries",
             cutoff.date(), len(removed_users), removed_logs)
    return {"cutoff": cutoff.isoformat(), "deleted_accounts": len(removed_users),
            "deleted_log_entries": removed_logs}


# ── Celery registration ──────────────────────────────────────────────────────
try:
    from worker.celery_app import celery_app, CELERY_AVAILABLE
except Exception:  # pragma: no cover
    celery_app, CELERY_AVAILABLE = None, False

if celery_app is not None and CELERY_AVAILABLE:
    celery_app.task(name="worker.cleanup.cleanup_old_files")(cleanup_old_files)
    celery_app.task(name="worker.cleanup.delete_user_files")(delete_user_files)
    celery_app.task(name="worker.cleanup.delete_session_files")(delete_session_files)
    celery_app.task(name="worker.cleanup.enforce_data_retention")(enforce_data_retention)


def run_in_background(name: str, *args) -> None:
    """Called by the API: hand a deletion to the worker, which has the host
    paths and Docker access needed for root-owned files. Without Celery (local
    development), run it in a thread instead."""
    funcs = {
        "delete_user_files": delete_user_files,
        "delete_session_files": delete_session_files,
    }
    try:
        if celery_app is not None and CELERY_AVAILABLE:
            celery_app.send_task(f"worker.cleanup.{name}", args=list(args))
            return
    except Exception as exc:
        log.warning("Celery dispatch of %s failed (%s); using a thread", name, exc)
    threading.Thread(target=funcs[name], args=args, daemon=True).start()
