"""db/database.py"""
from __future__ import annotations
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from config.settings import get_settings

settings = get_settings()

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# Columns added after the production database was created. create_all() only
# creates missing tables, not missing columns, and this database's Alembic history
# is empty, so the API adds them itself on start. Each statement is idempotent.
_ADDED_COLUMNS_POSTGRES = [
    # FR133 — notification preferences (scripts/migrations/006_notification_prefs.py)
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS notif_session_complete BOOLEAN NOT NULL DEFAULT TRUE",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS notif_security_alerts BOOLEAN NOT NULL DEFAULT TRUE",
]


async def create_tables():
    from sqlalchemy import text
    from db.models import orm_models  # noqa — registers all models
    from db.models.orm_models import Base
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        if conn.dialect.name == "postgresql":
            for stmt in _ADDED_COLUMNS_POSTGRES:
                await conn.execute(text(stmt))
        elif conn.dialect.name == "sqlite":  # local development database
            rows = (await conn.execute(text("PRAGMA table_info(users)"))).fetchall()
            have = {r[1] for r in rows}
            for name in ("notif_session_complete", "notif_security_alerts"):
                if name not in have:
                    await conn.execute(text(
                        f"ALTER TABLE users ADD COLUMN {name} BOOLEAN NOT NULL DEFAULT 1"
                    ))
