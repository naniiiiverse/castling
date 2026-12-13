"""Account deletion. SQLite foreign keys remove related rows; we remove files."""
import os

from flask import (
    Blueprint, abort, current_app, flash, g, redirect, render_template, request, session, url_for
)

from auth import login_required
from db import all_rows, run

bp = Blueprint("account", __name__)


@bp.route("/account/delete", methods=["GET", "POST"])
@login_required
def delete():
    if g.user["role"] == "admin":
        abort(403, "Admin accounts cannot be deleted from this page.")
    if request.method == "POST":
        if request.form.get("confirm") != "DELETE":
            abort(400, "Type DELETE to confirm.")
        files = all_rows("SELECT filename FROM files WHERE owner_id = ?", (g.user["id"],))
        run("DELETE FROM users WHERE id = ?", (g.user["id"],))
        for item in files:
            path = os.path.join(current_app.config["UPLOAD_DIR"], item["filename"])
            if os.path.exists(path):
                os.remove(path)
        session.clear()
        flash("Your account and uploaded files have been deleted.")
        return redirect(url_for("main.home"))
    return render_template("account/delete.html")
