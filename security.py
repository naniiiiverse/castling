"""Cross-cutting protections: CSRF, simple DB-backed rate limits, image checks.

Everything here is standard-library / Flask only, so the dependency list stays
small and pure Python for Railway.
"""
import secrets
import time
from functools import wraps

from flask import abort, request, session
from markupsafe import Markup, escape

from db import get_db

_UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}


# ---------------------------------------------------------------------------
# CSRF
# ---------------------------------------------------------------------------
def csrf_token():
    token = session.get("_csrf")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf"] = token
    return token


def csrf_input():
    # Markup so Jinja does not escape the tag itself; the token is escaped.
    return Markup('<input type="hidden" name="csrf_token" value="%s">' % escape(csrf_token()))


def check_csrf():
    if request.method not in _UNSAFE:
        return
    supplied = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token", "")
    expected = session.get("_csrf", "")
    if not expected or not secrets.compare_digest(str(supplied), str(expected)):
        abort(400, "Invalid or missing CSRF token. Reload the page and try again.")


# ---------------------------------------------------------------------------
# Rate limiting (fixed window, stored in SQLite so it survives restarts)
# ---------------------------------------------------------------------------
def client_key():
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.remote_addr or "unknown"


def enforce_rate(key, limit, window_seconds):
    """Abort with 429 after `limit` hits in a `window_seconds` window."""
    now = int(time.time())
    db = get_db()
    row = db.execute(
        "SELECT window_start, count FROM rate_limits WHERE key = ?", (key,)
    ).fetchone()

    if row is None or now - row["window_start"] >= window_seconds:
        db.execute(
            "INSERT INTO rate_limits(key, window_start, count) VALUES(?, ?, 1) "
            "ON CONFLICT(key) DO UPDATE SET window_start = excluded.window_start, "
            "count = 1",
            (key, now),
        )
    elif row["count"] >= limit:
        abort(429, "Too many requests. Please try again later.")
    else:
        db.execute("UPDATE rate_limits SET count = count + 1 WHERE key = ?", (key,))
    db.commit()


def rate_limit(bucket, limit, window_seconds):
    """Decorator form of :func:`enforce_rate` for a fixed bucket key."""

    def decorate(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            enforce_rate(bucket, limit, window_seconds)
            return fn(*args, **kwargs)

        return wrapped

    return decorate


# ---------------------------------------------------------------------------
# Image validation
# ---------------------------------------------------------------------------
_JPEG = b"\xff\xd8\xff"
_PNG = b"\x89PNG\r\n\x1a\n"


def inspect_image(data, max_bytes):
    """Return (extension, content_type) or abort.

    Browsers resize and re-encode images with canvas before upload, which
    strips EXIF and other metadata. On the server we still verify the real
    file signature and size instead of trusting the declared filename.
    """
    if not data:
        abort(400, "Empty file.")
    if len(data) > max_bytes:
        abort(400, "Image is too large. Please upload a smaller photo.")

    if data.startswith(_JPEG):
        return "jpg", "image/jpeg"
    if data.startswith(_PNG):
        return "png", "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp", "image/webp"
    abort(400, "Only JPEG, PNG or WebP images are allowed.")


def inspect_proof(data, max_bytes):
    """Proof documents may be a PDF or a resized image; metadata is stripped
    in the browser for images. PDFs are only ever shown to admins."""
    if data.startswith(b"%PDF-"):
        if len(data) > max_bytes:
            abort(400, "Document is too large.")
        return "pdf", "application/pdf"
    return inspect_image(data, max_bytes)


def safe_filename(filename):
    """Keep only a safe basename; uploads are stored under a random token."""
    return filename.replace("\\", "/").split("/")[-1][:120]
