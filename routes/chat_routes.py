"""Agency-initiated direct messages with polling, plus admin read access."""
from flask import (
    Blueprint, abort, g, jsonify, redirect, render_template, request, url_for
)

from auth import approved_required, login_required, role_required
from db import all_rows, one, run
from security import enforce_rate

bp = Blueprint("chat", __name__)


def _thread(thread_id):
    thread = one("SELECT * FROM threads WHERE id = ?", (thread_id,))
    if thread is None:
        abort(404)
    user = g.user
    if user["role"] != "admin" and user["id"] not in (thread["agency_id"], thread["model_id"]):
        abort(403)
    return thread


@bp.post("/messages/start/<int:app_id>")
@login_required
@role_required("agency")
@approved_required
def start(app_id):
    application = one(
        "SELECT a.* FROM applications a JOIN casting_calls c ON c.id = a.call_id "
        "WHERE a.id = ? AND c.agency_id = ?",
        (app_id, g.user["id"]),
    )
    if application is None:
        abort(404)
    enforce_rate("dmstart:%s" % g.user["id"], 40, 3600)
    run(
        "INSERT OR IGNORE INTO threads(agency_id, model_id, created_at) "
        "VALUES(?, ?, strftime('%s','now'))",
        (g.user["id"], application["model_id"]),
    )
    thread = one(
        "SELECT * FROM threads WHERE agency_id = ? AND model_id = ?",
        (g.user["id"], application["model_id"]),
    )
    return redirect(url_for("chat.threads", thread_id=thread["id"]))


@bp.get("/messages")
@bp.get("/messages/<int:thread_id>")
@login_required
def threads(thread_id=None):
    user = g.user
    if user["role"] == "admin":
        rows = all_rows("SELECT * FROM threads ORDER BY id DESC")
    else:
        rows = all_rows(
            "SELECT * FROM threads WHERE agency_id = ? OR model_id = ? ORDER BY id DESC",
            (user["id"], user["id"]),
        )

    items = []
    for row in rows:
        if user["role"] == "admin":
            other = "Agency ↔ model"
        else:
            other_id = row["model_id"] if user["role"] == "agency" else row["agency_id"]
            other_row = one("SELECT name FROM users WHERE id = ?", (other_id,))
            other = other_row["name"] if other_row else "Unknown"
        last = one(
            "SELECT body FROM messages WHERE thread_id = ? ORDER BY id DESC LIMIT 1",
            (row["id"],),
        )
        items.append({
            "id": row["id"], "other": other,
            "target_id": row["model_id"] if user["role"] == "agency" else row["agency_id"],
            "last": last["body"][:80] if last else "",
            "active": thread_id == row["id"],
        })

    messages = []
    active_other = None
    if thread_id is not None:
        thread = _thread(thread_id)
        if user["role"] == "admin":
            active_other = {"name": "Agency ↔ model", "id": None}
        else:
            other_id = thread["model_id"] if user["role"] == "agency" else thread["agency_id"]
            other_row = one("SELECT id, name FROM users WHERE id = ?", (other_id,))
            active_other = {"name": other_row["name"] if other_row else "Unknown", "id": other_id}
        messages = all_rows(
            "SELECT m.*, u.name AS sender_name FROM messages m "
            "JOIN users u ON u.id = m.sender_id WHERE m.thread_id = ? ORDER BY m.id",
            (thread_id,),
        )
    return render_template(
        "chat/list.html", items=items, messages=messages,
        active=thread_id, active_other=active_other,
    )


@bp.get("/messages/<int:thread_id>/poll")
@login_required
def poll(thread_id):
    _thread(thread_id)
    try:
        after = int(request.args.get("after", "0"))
    except (TypeError, ValueError):
        after = 0
    rows = all_rows(
        "SELECT m.*, u.name AS sender_name FROM messages m "
        "JOIN users u ON u.id = m.sender_id "
        "WHERE m.thread_id = ? AND m.id > ? ORDER BY m.id",
        (thread_id, after),
    )
    return jsonify(messages=[
        {
            "id": row["id"],
            "sender": row["sender_name"],
            "body": row["body"],
            "at": row["created_at"],
            "mine": row["sender_id"] == g.user["id"],
        }
        for row in rows
    ])


@bp.post("/messages/<int:thread_id>/send")
@login_required
def send(thread_id):
    thread = _thread(thread_id)
    user = g.user
    if user["role"] not in ("agency", "model") or user["id"] not in (thread["agency_id"], thread["model_id"]):
        abort(403, "Only the two people in this conversation can reply.")
    body = (request.form.get("body") or "").strip()
    if not body or len(body) > 2000:
        abort(400, "Message must be between 1 and 2000 characters.")
    enforce_rate("msgsend:%s" % user["id"], 40, 600)
    run(
        "INSERT INTO messages(thread_id, sender_id, body, created_at) "
        "VALUES(?, ?, ?, strftime('%s','now'))",
        (thread_id, user["id"], body),
    )
    return redirect(url_for("chat.threads", thread_id=thread_id))
