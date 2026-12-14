"""Castling application factory.

Run locally:  flask --app app run
Run in prod:  gunicorn "app:create_app()" --bind 0.0.0.0:$PORT
"""
import hashlib
import json
import os
from datetime import date, datetime

from flask import Flask, g, render_template, send_from_directory, url_for

from auth import init_oauth, set_current_user
from config import Config
from db import close_db, init_db, one
from routes.admin_routes import bp as admin_bp
from routes.account_routes import bp as account_bp
from routes.auth_routes import bp as auth_bp
from routes.cast_routes import bp as cast_bp
from routes.chat_routes import bp as chat_bp
from routes.file_routes import bp as files_bp
from routes.main_routes import bp as main_bp
from routes.profile_routes import bp as profile_bp
from routes.report_routes import bp as report_bp
from security import check_csrf, csrf_input


def _asset_version(static_folder):
    """Hash our static files so a new deploy always busts browser/SW caches."""
    digest = hashlib.sha1()
    for rel in ("css/style.css", "js/theme.js", "js/upload.js", "icons/icon.svg", "sw.js"):
        path = os.path.join(static_folder, rel)
        if os.path.exists(path):
            with open(path, "rb") as handle:
                digest.update(handle.read())
    return digest.hexdigest()[:10]


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    version = _asset_version(app.static_folder)

    os.makedirs(app.config["DATA_DIR"], exist_ok=True)
    os.makedirs(app.config["UPLOAD_DIR"], exist_ok=True)

    init_db(app)
    init_oauth(app)

    app.teardown_appcontext(close_db)
    app.before_request(check_csrf)
    app.before_request(set_current_user)

    @app.context_processor
    def inject_globals():
        user = getattr(g, "user", None)
        applicants_href = url_for("cast.board")
        if user is not None and user["role"] == "agency":
            call = one(
                "SELECT id FROM casting_calls WHERE agency_id = ? ORDER BY id DESC LIMIT 1",
                (user["id"],),
            )
            if call is not None:
                applicants_href = url_for("cast.applicants", call_id=call["id"])
        return {
            "csrf_input": csrf_input,
            "user": user,
            "chai_link": app.config["CHAI_UPI_LINK"],
            "applicants_href": applicants_href,
            "effective_date": app.config["EFFECTIVE_DATE"],
            "grievance_name": app.config["GRIEVANCE_NAME"],
            "grievance_email": app.config["GRIEVANCE_EMAIL"],
            "asset_version": version,
        }

    @app.after_request
    def no_cache_html(response):
        if response.mimetype == "text/html":
            response.headers["Cache-Control"] = "no-cache, must-revalidate"
        return response

    @app.get("/clearcache")
    def clearcache():
        return """<!doctype html><html><head><meta charset="utf-8">
<title>Refreshing Castling…</title></head><body><p>Refreshing Castling…</p>
<script>
(async function () {
  if ('caches' in window) {
    var keys = await caches.keys();
    await Promise.all(keys.map(function (k) { return caches.delete(k); }));
  }
  if ('serviceWorker' in navigator) {
    var regs = await navigator.serviceWorker.getRegistrations();
    await Promise.all(regs.map(function (r) { return r.unregister(); }));
  }
  location.replace('/');
})();
</script></body></html>"""

    @app.get("/manifest.webmanifest")
    def manifest():
        return send_from_directory(
            app.static_folder, "manifest.webmanifest",
            mimetype="application/manifest+json",
        )

    @app.get("/sw.js")
    def service_worker():
        response = send_from_directory(
            app.static_folder, "sw.js", mimetype="application/javascript"
        )
        response.headers["Service-Worker-Allowed"] = "/"
        response.headers["Cache-Control"] = "no-cache"
        return response

    @app.template_filter("shorttime")
    def shorttime_filter(value):
        try:
            return datetime.fromtimestamp(int(value)).strftime("%H:%M")
        except (TypeError, ValueError, OSError, OverflowError):
            return ""

    @app.template_filter("fromjson")
    def fromjson_filter(value):
        try:
            return json.loads(value)
        except (TypeError, ValueError):
            return []

    @app.template_filter("age")
    def age_filter(dob_text):
        try:
            dob = date.fromisoformat(dob_text)
        except (TypeError, ValueError):
            return ""
        today = date.today()
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(429)
    @app.errorhandler(503)
    def handle_error(error):
        code = getattr(error, "code", 500)
        return render_template("error.html", code=code, message=error.description), code

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(cast_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(report_bp)
    app.register_blueprint(account_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(files_bp)
    return app


if __name__ == "__main__":
    create_app().run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5000")),
        debug=Config.DEBUG,
    )
