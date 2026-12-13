"""Google sign-in via Authlib, current-user loading, permission decorators."""
import time
from functools import wraps

from authlib.integrations.flask_client import OAuth
from flask import abort, current_app, g, redirect, request, session, url_for

from db import get_db

oauth = OAuth()


def init_oauth(app):
    oauth.init_app(app)
    oauth.register(
        name="google",
        client_id=app.config["GOOGLE_CLIENT_ID"],
        client_secret=app.config["GOOGLE_CLIENT_SECRET"],
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope": "openid email profile"},
    )


def load_user():
    uid = session.get("uid")
    if not uid:
        return None
    return get_db().execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()


def set_current_user():
    g.user = load_user()


def is_admin_email(email):
    return (email or "").strip().lower() in current_app.config["ADMIN_EMAILS"]


def upsert_google_user(profile):
    """Create or refresh a user from a verified Google ID token."""
    sub = profile.get("sub")
    email = (profile.get("email") or "").strip().lower()
    if not sub or not email or not profile.get("email_verified"):
        return None

    db = get_db()
    row = db.execute("SELECT * FROM users WHERE google_sub = ?", (sub,)).fetchone()
    now = int(time.time())
    name = (profile.get("name") or "").strip()

    if row is None:
        role = "admin" if is_admin_email(email) else None
        status = "approved" if role == "admin" else "pending"
        cur = db.execute(
            "INSERT INTO users(google_sub, email, name, role, status, created_at) "
            "VALUES(?, ?, ?, ?, ?, ?)",
            (sub, email, name, role, status, now),
        )
        db.commit()
        return db.execute("SELECT * FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()

    # Never change an existing role: one role per account. An admin email that
    # signs in before choosing a role is promoted, nothing else is overwritten.
    if row["role"] is None and is_admin_email(email):
        db.execute("UPDATE users SET role = 'admin', status = 'approved' WHERE id = ?", (row["id"],))
    db.execute("UPDATE users SET email = ?, name = ? WHERE id = ?", (email, name, row["id"]))
    db.commit()
    return db.execute("SELECT * FROM users WHERE id = ?", (row["id"],)).fetchone()


# ---------------------------------------------------------------------------
# Route guards
# ---------------------------------------------------------------------------
def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if getattr(g, "user", None) is None:
            return redirect(url_for("main.home"))
        return fn(*args, **kwargs)

    return wrapped


def role_required(*roles):
    def decorate(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            user = getattr(g, "user", None)
            if user is None:
                return redirect(url_for("main.home"))
            if user["role"] not in roles:
                abort(403, "You do not have permission to view this page.")
            return fn(*args, **kwargs)

        return wrapped

    return decorate


def approved_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        user = getattr(g, "user", None)
        if user is None:
            return redirect(url_for("main.home"))
        if user["status"] != "approved":
            abort(403, "Your account has not been approved yet.")
        return fn(*args, **kwargs)

    return wrapped


def admin_required(fn):
    return role_required("admin")(fn)
