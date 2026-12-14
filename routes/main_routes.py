"""Public pages and the signed-in dashboard shell."""
from flask import Blueprint, g, redirect, render_template, url_for

from auth import login_required
from db import one

bp = Blueprint("main", __name__)


@bp.get("/")
def home():
    return render_template("home.html")


@bp.get("/healthz")
def healthz():
    return "ok", 200, {"Content-Type": "text/plain"}


@bp.get("/dashboard")
@login_required
def dashboard():
    user = g.user
    stats = {}
    if user["role"] in ("model", "agency"):
        table = "models" if user["role"] == "model" else "agencies"
        if one("SELECT 1 FROM %s WHERE user_id = ?" % table, (user["id"],)) is None:
            return redirect(url_for("profile.setup"))
    elif user["role"] == "admin":
        stats = {
            "models": one("SELECT COUNT(*) AS c FROM users WHERE role = 'model' AND status = 'pending'")["c"],
            "agencies": one("SELECT COUNT(*) AS c FROM users WHERE role = 'agency' AND status = 'pending'")["c"],
            "photos": one("SELECT COUNT(*) AS c FROM files WHERE kind = 'photo' AND status = 'pending'")["c"],
            "calls": one("SELECT COUNT(*) AS c FROM casting_calls WHERE status = 'pending'")["c"],
            "reports": one("SELECT COUNT(*) AS c FROM reports WHERE resolved = 0")["c"],
        }
    return render_template("dashboard.html", stats=stats)


@bp.get("/about")
def about():
    return render_template("about.html")


@bp.get("/legal")
def legal():
    # Full Terms, Privacy and Grievance Officer copy lands in Phase 5.
    return render_template("legal.html")
