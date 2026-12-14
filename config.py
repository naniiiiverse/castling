"""Configuration loaded only from the environment (Railway Variables or .env).

No credential is stored in this repository.
"""
import os

from dotenv import load_dotenv

load_dotenv()


def _int(name, default):
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-insecure-change-me")

    GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
    GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")

    ADMIN_EMAILS = {
        email.strip().lower()
        for email in os.environ.get("ADMIN_EMAILS", "").split(",")
        if email.strip()
    }

    DATA_DIR = os.environ.get("DATA_DIR", os.path.join(os.getcwd(), "data"))
    DATABASE = os.path.join(DATA_DIR, "castling.sqlite3")
    UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")

    MAX_UPLOAD_BYTES = _int("MAX_UPLOAD_BYTES", 5 * 1024 * 1024)
    MAX_CONTENT_LENGTH = MAX_UPLOAD_BYTES + (1024 * 1024)

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "0") == "1"
    PREFERRED_URL_SCHEME = "https" if SESSION_COOKIE_SECURE else "http"
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 24 * 30

    CHAI_UPI_LINK = os.environ.get("CHAI_UPI_LINK", "")
    GOOGLE_SITE_VERIFICATION = os.environ.get("GOOGLE_SITE_VERIFICATION", "")
    BING_SITE_VERIFICATION = os.environ.get("BING_SITE_VERIFICATION", "")
    GRIEVANCE_NAME = os.environ.get("GRIEVANCE_NAME", "Grievance Officer")
    GRIEVANCE_EMAIL = os.environ.get("GRIEVANCE_EMAIL", "")
    EFFECTIVE_DATE = os.environ.get("EFFECTIVE_DATE", "[to be added]")

    DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"
