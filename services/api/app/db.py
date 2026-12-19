import os


def database_url() -> str:
    """Async SQLAlchemy URL. Accepts a plain postgres:// URL (e.g. from Neon) too."""
    url = os.environ["DATABASE_URL"]
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+asyncpg://" + url[len(prefix) :]
    return url


_engine = None


async def get_session():
    """One AsyncSession per request; NullPool keeps connections off other event loops."""
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
    from sqlalchemy.pool import NullPool

    global _engine
    if _engine is None:
        _engine = create_async_engine(database_url(), poolclass=NullPool)
    async with AsyncSession(_engine, expire_on_commit=False) as session:
        yield session
