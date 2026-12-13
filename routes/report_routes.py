"""User reports and admin enforcement (bans)."""
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from auth import admin_required, login_required
from db import all_rows, one, run
from security import enforce_rate

bp = Blueprint("report", __name__)

REASONS = ["Fake profile", "Fake casting or scam", "Harassment", "Nudity or explicit content",
           "Impersonation", "Asked for money", "Other"]


@bp.post("/report/<int:target_id>")
@login_required
def create(target_id):
    target = one("SELECT id FROM users WHERE id = ?", (target_id,))
    if target is None or target_id == g.user["id"]:
        abort(404)
    reason = request.form.get("reason", "")
    if reason not in REASONS:
        abort(400, "Choose a report reason.")
    details = (request.form.get("details") or "").strip()[:1000]
    enforce_rate("report:%s" % g.user["id"], 10, 3600)
    run(
        "INSERT INTO reports(reporter_id, target_id, reason, details, created_at) "
        "VALUES(?, ?, ?, ?, strftime('%s','now'))",
        (g.user["id"], target_id, reason, details),
    )
    flash("Report sent to the admin team.")
    return redirect(url_for("main.dashboard"))


@bp.get("/report/<int:target_id>")
@login_required
def form(target_id):
    target = one("SELECT id, name FROM users WHERE id = ?", (target_id,))
    if target is None or target_id == g.user["id"]:
        abort(404)
    return render_template("report/form.html", target=target, reasons=REASONS)


@bp.post("/admin/ban/<int:user_id>")
@admin_required
def ban(user_id):
    if user_id == g.user["id"]:
        abort(400, "You cannot ban your own admin account.")
    target = one("SELECT id FROM users WHERE id = ?", (user_id,))
    if target is None:
        abort(404)
    run("UPDATE users SET status = 'banned' WHERE id = ?", (user_id,))
    run("UPDATE casting_calls SET status = 'removed' WHERE agency_id = ?", (user_id,))
    flash("Account banned and their casting calls removed.")
    return redirect(url_for("admin.review"))


@bp.post("/admin/report/<int:report_id>/resolve")
@admin_required
def resolve(report_id):
    run("UPDATE reports SET resolved = 1 WHERE id = ?", (report_id,))
    return redirect(url_for("admin.review"))
