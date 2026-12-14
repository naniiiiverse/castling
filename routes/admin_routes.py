"""Admin review queue: profiles, new photos and proof documents."""
from flask import Blueprint, abort, g, redirect, render_template, url_for

from auth import admin_required
from db import all_rows, one, run

bp = Blueprint("admin", __name__)


@bp.get("/admin")
@admin_required
def review():
    models = all_rows(
        "SELECT u.id AS uid, u.name, u.email, u.created_at, m.* "
        "FROM users u JOIN models m ON m.user_id = u.id "
        "WHERE u.status = 'pending' ORDER BY u.created_at"
    )
    agencies = all_rows(
        "SELECT u.id AS uid, u.name, u.email, u.created_at, a.* "
        "FROM users u JOIN agencies a ON a.user_id = u.id "
        "WHERE u.status = 'pending' ORDER BY u.created_at"
    )
    photos = all_rows(
        "SELECT f.*, u.name AS owner_name FROM files f "
        "JOIN users u ON u.id = f.owner_id "
        "WHERE f.kind = 'photo' AND f.status = 'pending' ORDER BY f.id"
    )
    calls = all_rows(
        "SELECT c.*, u.name AS agency_name FROM casting_calls c "
        "JOIN users u ON u.id = c.agency_id WHERE c.status = 'pending' ORDER BY c.id"
    )
    reports = all_rows(
        "SELECT r.*, u.name AS reporter_name, t.name AS target_name, c.title AS call_title "
        "FROM reports r "
        "JOIN users u ON u.id = r.reporter_id JOIN users t ON t.id = r.target_id "
        "LEFT JOIN casting_calls c ON c.id = r.call_id "
        "WHERE r.resolved = 0 ORDER BY r.id DESC"
    )
    return render_template(
        "admin/review.html", models=models, agencies=agencies, photos=photos,
        calls=calls, reports=reports,
    )


@bp.post("/admin/<kind>/<int:item_id>/<decision>")
@admin_required
def decide(kind, item_id, decision):
    if decision not in ("approved", "rejected"):
        abort(400, "Unknown decision.")

    if kind == "model":
        row = one("SELECT id FROM users WHERE id = ? AND role = 'model'", (item_id,))
        if row is None:
            abort(404)
        run("UPDATE users SET status = ? WHERE id = ?", (decision, item_id))
    elif kind == "agency":
        row = one("SELECT id FROM users WHERE id = ? AND role = 'agency'", (item_id,))
        if row is None:
            abort(404)
        run("UPDATE users SET status = ? WHERE id = ?", (decision, item_id))
        run(
            "UPDATE files SET status = ? WHERE owner_id = ? AND kind = 'proof'",
            (decision, item_id),
        )
    elif kind == "photo":
        row = one("SELECT id FROM files WHERE id = ? AND kind = 'photo'", (item_id,))
        if row is None:
            abort(404)
        run("UPDATE files SET status = ? WHERE id = ?", (decision, item_id))
    elif kind == "call":
        row = one("SELECT id FROM casting_calls WHERE id = ?", (item_id,))
        if row is None:
            abort(404)
        run("UPDATE casting_calls SET status = ? WHERE id = ?", (decision, item_id))
    else:
        abort(404)

    return redirect(url_for("admin.review"))
