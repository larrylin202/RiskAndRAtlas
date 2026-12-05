import os
from dotenv import load_dotenv

load_dotenv()


def _sqlalchemy_url(url):
    """Hosts (Supabase) hand out postgres:// or postgresql:// URLs, which
    SQLAlchemy maps to psycopg2; we use psycopg 3."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


class Config:
    # .env variables
    SECRET_KEY = os.getenv("SECRET_KEY", "fallback-dev-key")
    #DATABASE_URI = os.getenv("DATABASE_URI", "mongodb://localhost:27017/rr_atlas")
    AIRNOW_API_KEY = os.getenv("AIRNOW_API_KEY")
    NOAA_USER_AGENT = os.getenv("NOAA_USER_AGENT", "(RRAtlas, dev@example.com)")
    REDIS_URL = os.getenv("REDIS_URL")
    SQLALCHEMY_DATABASE_URI = _sqlalchemy_url(os.getenv(
        "DATABASE_URI", "postgresql+psycopg://rr:rr@localhost:5432/rr_atlas"
    ))
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,  # hosted DBs drop idle connections
        "connect_args": {"connect_timeout": 5},
    }
    # refresh hazard feeds in the background when they're older than this (services/refresh.py)
    AUTO_INGEST = os.getenv("AUTO_INGEST", "true").lower() == "true"
    INGEST_STALE_MINUTES = int(os.getenv("INGEST_STALE_MINUTES", "10"))
    NOMINATIM_BASE_URL = os.getenv("NOMINATIM_BASE_URL") or 'https://nominatim.openstreetmap.org'
    NOMINATIM_USER_AGENT = os.getenv("NOMINATIM_USER_AGENT")
    NOMINATIM_TIMEOUT = float(os.getenv("NOMINATIM_TIMEOUT") or 10)

    # geocode settings
    MAX_QUERY_LENGTH = 200
    MAX_RESULTS = 5

    # cache settings
    MIN_SECONDS_BETWEEN_CALLS = 1.0
    MAX_WAIT_SECONDS = 3.0
    MAX_CACHE_SIZE = 100
    CACHE_SECONDS = 6 * 60 * 60 # 6 hours

    #Deploy
    FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "*")
