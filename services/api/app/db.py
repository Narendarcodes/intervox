import os


def database_url() -> str:
    """Async SQLAlchemy URL. Accepts a plain postgres:// URL too."""
    url = os.environ["DATABASE_URL"]
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+asyncpg://" + url[len(prefix) :]
    return url
