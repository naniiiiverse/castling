"""Google login, callback, role selection and logout."""
from flask import Blueprint, abort, current_app, g, redirect, render_template, request, session, url_for

from auth import oauth, upsert_google_user
from db import run

bp = Blueprint("auth", __name__)


@bp.get("/login")
def login():
    if session.get("uid"):
        return redirect(url_for("main.dashboard"))
    if not current_app.config["GOOGLE_CLIENT_ID"]:
        abort(503, "Google login is not configured. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET.")
    return oauth.google.authorize_redirect(url_for("auth.callback", _external=True))


@bp.get("/auth/callback")
def callback():
    try:
        token = oauth.google.authorize_access_token()
        profile = token.get("userinfo") or oauth.google.parse_id_token(token)
    except Exception:
        current_app.logger.exception("Google sign-in callback failed")
        return render_template(
            "auth_error.html",
            detail="Google could not complete the sign-in. Please try again.",
        ), 400
    user = upsert_google_user(profile)
    if user is None:
        return render_template(
            "auth_error.html",
            detail="A verified Google email is required to use Castling.",
        ), 403

    session.clear()
    session["uid"] = user["id"]
    session.permanent = True

    if user["role"] is None:
        return redirect(url_for("auth.choose_role"))
    return redirect(url_for("main.dashboard"))


@bp.route("/choose-role", methods=["GET", "POST"])
def choose_role():
    if getattr(g, "user", None) is None:
        return redirect(url_for("main.home"))
    if g.user["role"] is not None:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        role = request.form.get("role")
        if role not in ("model", "agency"):
            abort(400, "Choose model or agency.")
        run("UPDATE users SET role = ? WHERE id = ?", (role, g.user["id"]))
        return redirect(url_for("main.dashboard"))

    return render_template("choose_role.html")


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("main.home"))
