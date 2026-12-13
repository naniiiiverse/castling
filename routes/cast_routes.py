"""Casting calls, applications and the agency's applicant review screen."""
import time
from datetime import date, datetime

from flask import (
    Blueprint, abort, current_app, flash, g, redirect, render_template, request, url_for
)

from auth import approved_required, login_required, role_required
from db import all_rows, one, run
from security import enforce_rate

bp = Blueprint("cast", __name__)

WEEK_SECONDS = 7 * 24 * 60 * 60
MAX_WEEKLY_APPLIES = 5


def _weekly_used(model_id):
    cutoff = int(time.time()) - WEEK_SECONDS
    return one(
        "SELECT COUNT(*) AS c FROM application_log WHERE model_id = ? AND created_at >= ?",
        (model_id, cutoff),
    )["c"]


@bp.get("/castings")
@login_required
def board():
    calls = all_rows(
        "SELECT c.*, u.name AS agency_name FROM casting_calls c "
        "JOIN users u ON u.id = c.agency_id "
        "WHERE c.status = 'approved' ORDER BY c.shoot_date, c.id"
    )
    my_apps = {}
    if g.user["role"] == "model":
        for row in all_rows("SELECT * FROM applications WHERE model_id = ?", (g.user["id"],)):
            my_apps[row["call_id"]] = row
    return render_template(
        "cast/board.html", calls=calls, my_apps=my_apps,
        weekly_used=_weekly_used(g.user["id"]) if g.user["role"] == "model" else None,
        today=date.today().isoformat(),
    )


@bp.route("/castings/new", methods=["GET", "POST"])
@login_required
@role_required("agency")
@approved_required
def new_call():
    error = None
    if request.method == "POST":
        f = request.form
        try:
            shoot_date = date.fromisoformat(f.get("shoot_date", ""))
            last_date = date.fromisoformat(f.get("last_date", ""))
            datetime.strptime(f.get("shoot_time", ""), "%H:%M")
            needed = int(f.get("needed", ""))
        except (TypeError, ValueError):
            error = "Check the date, time and number needed."
        else:
            if last_date > shoot_date:
                error = "Last date to apply must be on or before the shoot date."
            elif needed < 1 or needed > 500:
                error = "Enter a number needed between 1 and 500."
            elif not f.get("title", "").strip() or not f.get("venue", "").strip():
                error = "Role and exact venue are required."
            elif not f.get("pay", "").strip():
                error = "State the pay, or write 'Unpaid'."
            elif f.get("pay", "").strip().lower() != "unpaid" and not any(
                ch.isdigit() for ch in f["pay"]
            ):
                error = "Pay must be an amount, or write 'Unpaid'."

        if error is None:
            run(
                "INSERT INTO casting_calls(agency_id, title, shoot_date, shoot_time, area, "
                "venue, lead, needed, last_date, pay, status, created_at) "
                "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', strftime('%s','now'))",
                (
                    g.user["id"], f["title"].strip(), shoot_date.isoformat(),
                    f["shoot_time"], f.get("area", "").strip(), f["venue"].strip(),
                    f.get("lead", "").strip(), needed, last_date.isoformat(),
                    f["pay"].strip(),
                ),
            )
            flash("Casting call sent for admin review.")
            return redirect(url_for("cast.board"))

    return render_template("cast/new.html", error=error)


@bp.post("/castings/<int:call_id>/apply")
@login_required
@role_required("model")
@approved_required
def apply(call_id):
    enforce_rate("apply:%s" % g.user["id"], 20, 600)
    call = one("SELECT * FROM casting_calls WHERE id = ? AND status = 'approved'", (call_id,))
    if call is None:
        abort(404)
    if call["last_date"] < date.today().isoformat():
        flash("Applications for this casting have closed.")
        return redirect(url_for("cast.board"))
    if one(
        "SELECT 1 FROM applications WHERE call_id = ? AND model_id = ?",
        (call_id, g.user["id"]),
    ):
        flash("You have already applied to this casting.")
        return redirect(url_for("cast.board"))
    if _weekly_used(g.user["id"]) >= MAX_WEEKLY_APPLIES:
        flash("You have used all 5 applications for the last 7 days.")
        return redirect(url_for("cast.board"))

    now = int(time.time())
    run(
        "INSERT INTO applications(call_id, model_id, status, created_at) "
        "VALUES(?, ?, 'applied', ?)",
        (call_id, g.user["id"], now),
    )
    run(
        "INSERT INTO application_log(model_id, call_id, created_at) VALUES(?, ?, ?)",
        (g.user["id"], call_id, now),
    )
    flash("Application sent.")
    return redirect(url_for("cast.board"))


@bp.post("/applications/<int:app_id>/withdraw")
@login_required
@role_required("model")
def withdraw(app_id):
    row = one(
        "SELECT * FROM applications WHERE id = ? AND model_id = ? AND status = 'applied'",
        (app_id, g.user["id"]),
    )
    if row is None:
        abort(404)
    run("DELETE FROM applications WHERE id = ?", (app_id,))
    # The application_log row is intentionally kept: the weekly count stays.
    flash("Application withdrawn. It still counts towards your 7-day limit.")
    return redirect(url_for("cast.board"))


@bp.get("/castings/<int:call_id>/applicants")
@login_required
@role_required("agency")
@approved_required
def applicants(call_id):
    call = one("SELECT * FROM casting_calls WHERE id = ? AND agency_id = ?", (call_id, g.user["id"]))
    if call is None:
        abort(404)
    rows = all_rows(
        "SELECT a.*, u.name AS model_name, m.* FROM applications a "
        "JOIN users u ON u.id = a.model_id JOIN models m ON m.user_id = a.model_id "
        "WHERE a.call_id = ? ORDER BY a.created_at DESC",
        (call_id,),
    )
    photos = {}
    for row in rows:
        photos[row["model_id"]] = all_rows(
            "SELECT id FROM files WHERE owner_id = ? AND kind = 'photo' "
            "AND status = 'approved' LIMIT 1",
            (row["model_id"],),
        )
    return render_template("cast/applicants.html", call=call, rows=rows, photos=photos)


@bp.post("/applications/<int:app_id>/status/<status>")
@login_required
@role_required("agency")
@approved_required
def set_status(app_id, status):
    if status not in ("shortlisted", "selected", "not selected"):
        abort(400, "Unknown status.")
    row = one(
        "SELECT a.* FROM applications a JOIN casting_calls c ON c.id = a.call_id "
        "WHERE a.id = ? AND c.agency_id = ?",
        (app_id, g.user["id"]),
    )
    if row is None:
        abort(404)
    run("UPDATE applications SET status = ? WHERE id = ?", (status, app_id))
    return redirect(url_for("cast.applicants", call_id=row["call_id"]))
