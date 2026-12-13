"""Permission-checked private file delivery. Nothing is served from /static."""
import os

from flask import Blueprint, abort, current_app, g, send_from_directory

from auth import login_required
from db import one

bp = Blueprint("files", __name__)


@bp.get("/f/<int:file_id>")
@login_required
def serve(file_id):
    item = one("SELECT * FROM files WHERE id = ?", (file_id,))
    if item is None:
        abort(404)

    user = g.user
    allowed = False

    if user["role"] == "admin":
        allowed = True                      # proof documents are admin-only
    elif item["owner_id"] == user["id"]:
        allowed = True                      # owners see their own uploads
    elif (
        item["kind"] == "photo"
        and item["status"] == "approved"
        and user["role"] == "agency"
        and user["status"] == "approved"
    ):
        owner = one("SELECT role, status FROM users WHERE id = ?", (item["owner_id"],))
        allowed = bool(owner and owner["role"] == "model" and owner["status"] == "approved")

    if not allowed:
        abort(403)

    response = send_from_directory(
        current_app.config["UPLOAD_DIR"],
        item["filename"],
        mimetype=item["content_type"],
        as_attachment=False,
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "private, max-age=3600"
    return response
