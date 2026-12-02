"""worker/celery_app.py"""
from __future__ import annotations
import logging

log = logging.getLogger(__name__)


def _is_tls(url: str) -> bool:
    return url.startswith("rediss://")


try:
    from celery import Celery
    from celery.schedules import crontab
    from config.settings import get_settings

    s = get_settings()
    celery_app = Celery(
        "impt",
        broker=s.CELERY_BROKER_URL,
        backend=s.CELERY_RESULT_BACKEND,
        include=["worker.tasks", "worker.cleanup"],
    )
    celery_app.conf.update(
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        timezone="UTC",
        enable_utc=True,
        task_track_started=True,
        task_acks_late=True,
        worker_prefetch_multiplier=1,
        broker_connection_retry_on_startup=True,
        result_expires=86400,
        # A mutation job (especially exhaustive) can run for hours. The Redis
        # broker's default visibility_timeout is 3600s, so any task longer than
        # an hour gets *redelivered* and — with acks_late — re-run, producing an
        # infinite loop that monopolises the worker. Raise it well past the
        # longest possible job so long tasks are never redelivered mid-run.
        broker_transport_options={"visibility_timeout": 86400},
        result_backend_transport_options={"visibility_timeout": 86400},
        # NFR081 and the five-year data retention (worker/cleanup.py).
        # Declared here so the beat container schedules it without importing tasks.
        beat_schedule={
            "daily-file-cleanup": {
                "task": "worker.cleanup.cleanup_old_files",
                "schedule": crontab(hour=3, minute=0),
            },
            # Five-year personal data retention (worker/cleanup.py)
            "daily-data-retention": {
                "task": "worker.cleanup.enforce_data_retention",
                "schedule": crontab(hour=3, minute=30),
            },
        },
    )
    if _is_tls(s.CELERY_BROKER_URL):
        celery_app.conf.update(
            broker_use_ssl={"ssl_cert_reqs": "required"},
            redis_backend_use_ssl={"ssl_cert_reqs": "required"},
        )
        log.info("Celery TLS enabled (Upstash)")

    CELERY_AVAILABLE = True
except Exception as exc:
    log.warning("Celery init failed (%s) — using sync fallback", exc)
    celery_app = None
    CELERY_AVAILABLE = False
