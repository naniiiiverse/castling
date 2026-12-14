"""Model and agency profiles, photo/proof uploads, and self profile view."""
import json
import os
import secrets
import time
from datetime import date

from flask import (
    Blueprint, abort, current_app, g, jsonify, redirect, render_template, request, url_for
)

from auth import login_required, role_required
from db import all_rows, one, run
from security import enforce_rate, inspect_image, inspect_proof

bp = Blueprint("profile", __name__)

HAIR = ["Black", "Brown", "Dyed", "Other"]
CATEGORIES = [
    "Editorial", "Fashion", "Commercial", "Bridal",
    "Catalogue", "Runway", "Digital", "Portfolio",
]


def _age(dob_text):
    try:
        dob = date.fromisoformat(dob_text)
    except (TypeError, ValueError):
        return None
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


def _int_field(text, default=None, minimum=0, maximum=100000):
    if text in (None, ""):
        return default
    try:
        value = int(text)
    except (TypeError, ValueError):
        raise ValueError("Enter a whole number.")
    if not minimum <= value <= maximum:
        raise ValueError("Number is out of range.")
    return value


@bp.route("/profile/setup", methods=["GET", "POST"])
@login_required
def setup():
    role = g.user["role"]
    if role == "admin":
        return redirect(url_for("main.dashboard"))
    if role == "model":
        return _model_setup()
    if role == "agency":
        return _agency_setup()
    return redirect(url_for("auth.choose_role"))


def _model_setup():
    existing = one("SELECT * FROM models WHERE user_id = ?", (g.user["id"],))
    error = None
    if request.method == "POST":
        f = request.form
        age = _age(f.get("dob", ""))
        if age is None:
            error = "Enter a valid date of birth."
        elif age < 18:
            error = "You must be 18 or older to join Castling."
        else:
            try:
                height = _int_field(f.get("height"), minimum=80, maximum=250)
                weight = _int_field(f.get("weight"), minimum=20, maximum=300)
            except ValueError as exc:
                error = str(exc)
            else:
                photo_ids = request.form.getlist("photo_ids")
                if not photo_ids:
                    error = "Add at least one photo before sending your profile."
                else:
                    try:
                        photo_ints = [int(x) for x in photo_ids]
                    except (TypeError, ValueError):
                        photo_ints = []
                    placeholders = ",".join("?" for _ in photo_ints) or "NULL"
                    owned = all_rows(
                        "SELECT id FROM files WHERE owner_id = ? AND kind = 'photo' "
                        "AND id IN (%s)" % placeholders,
                        (g.user["id"], *photo_ints),
                    )
                    if len(photo_ints) != len(photo_ids) or len(owned) != len(photo_ids):
                        error = "One of the photos could not be found."

        if error is None:
            categories = json.dumps([c for c in CATEGORIES if c in f.getlist("categories")])
            values = (
                f.get("dob"), f.get("area", "").strip(), height,
                f.get("hair", ""), f.get("experience", ""),
                f.get("languages", "").strip(), categories,
                f.get("social", "").strip(), weight,
                f.get("skin", "").strip() or None,
                f.get("video_url", "").strip(), f.get("intro", "").strip(),
            )
            run(
                "INSERT INTO models(user_id, dob, area, height_cm, hair, experience, "
                "languages, categories, social, weight_kg, skin_tone, video_url, intro, submitted_at) "
                "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, strftime('%s','now')) "
                "ON CONFLICT(user_id) DO UPDATE SET dob=excluded.dob, area=excluded.area, "
                "height_cm=excluded.height_cm, hair=excluded.hair, experience=excluded.experience, "
                "languages=excluded.languages, categories=excluded.categories, social=excluded.social, "
                "weight_kg=excluded.weight_kg, skin_tone=excluded.skin_tone, "
                "video_url=excluded.video_url, intro=excluded.intro, submitted_at=excluded.submitted_at",
                (g.user["id"],) + values,
            )
            run("UPDATE users SET name = ? WHERE id = ?", (f["name"].strip(), g.user["id"]))
            return redirect(url_for("profile.view"))

    existing_photos = all_rows(
        "SELECT * FROM files WHERE owner_id = ? AND kind = 'photo' ORDER BY id",
        (g.user["id"],),
    )
    return render_template(
        "profile/model_form.html", error=error, existing=existing,
        existing_photos=existing_photos, hair_options=HAIR, categories=CATEGORIES,
    )


def _agency_setup():
    existing = one("SELECT * FROM agencies WHERE user_id = ?", (g.user["id"],))
    error = None
    if request.method == "POST":
        f = request.form
        proof_id = f.get("proof_file_id", "")
        proof = None
        if proof_id.isdigit():
            proof = one(
                "SELECT id FROM files WHERE id = ? AND owner_id = ? AND kind = 'proof'",
                (int(proof_id), g.user["id"]),
            )
        if proof is None:
            error = "Upload your registration or GST proof document."
        elif not f.get("name", "").strip() or not f.get("reg_number", "").strip():
            error = "Agency name and registration/GST number are required."
        elif not f.get("contact_person", "").strip():
            error = "Add a contact person."
        if error is None:
            run(
                "INSERT INTO agencies(user_id, reg_number, proof_file_id, website, social, "
                "contact_person, submitted_at) VALUES(?, ?, ?, ?, ?, ?, strftime('%s','now')) "
                "ON CONFLICT(user_id) DO UPDATE SET reg_number=excluded.reg_number, "
                "proof_file_id=excluded.proof_file_id, website=excluded.website, "
                "social=excluded.social, contact_person=excluded.contact_person, "
                "submitted_at=excluded.submitted_at",
                (
                    g.user["id"], f["reg_number"].strip(), proof["id"],
                    f.get("website", "").strip(), f.get("social", "").strip(),
                    f["contact_person"].strip(),
                ),
            )
            run("UPDATE users SET name = ? WHERE id = ?", (f["name"].strip(), g.user["id"]))
            return redirect(url_for("profile.view"))

    return render_template("profile/agency_form.html", error=error, existing=existing)


@bp.get("/profile")
@login_required
def view():
    role = g.user["role"]
    if role == "admin":
        return redirect(url_for("admin.review"))
    if role == "model":
        model = one("SELECT * FROM models WHERE user_id = ?", (g.user["id"],))
        if model is None:
            return redirect(url_for("profile.setup"))
        photos = all_rows(
            "SELECT * FROM files WHERE owner_id = ? AND kind = 'photo' ORDER BY id",
            (g.user["id"],),
        )
        return render_template("profile/model_view.html", model=model, photos=photos, own=True)

    agency = one("SELECT * FROM agencies WHERE user_id = ?", (g.user["id"],))
    if agency is None:
        return redirect(url_for("profile.setup"))
    return render_template("profile/agency_view.html", agency=agency, own=True)


# ---------------------------------------------------------------------------
# Uploads. Browsers resize and re-encode before sending; the server validates
# the real file signature and size and stores under an opaque random name.
# ---------------------------------------------------------------------------
def _store_upload(file_storage, kind):
    data = file_storage.stream.read(current_app.config["MAX_UPLOAD_BYTES"] + 1)
    if kind == "photo":
        ext, content_type = inspect_image(data, current_app.config["MAX_UPLOAD_BYTES"])
    else:
        ext, content_type = inspect_proof(data, current_app.config["MAX_UPLOAD_BYTES"])
    filename = secrets.token_hex(18) + "." + ext
    path = os.path.join(current_app.config["UPLOAD_DIR"], filename)
    with open(path, "wb") as handle:
        handle.write(data)
    cur = run(
        "INSERT INTO files(owner_id, kind, filename, content_type, size_bytes, status, created_at) "
        "VALUES(?, ?, ?, ?, ?, 'pending', strftime('%s','now'))",
        (g.user["id"], kind, filename, content_type, len(data)),
    )
    return cur.lastrowid


@bp.post("/upload/photo")
@login_required
@role_required("model")
def upload_photo():
    enforce_rate("photo:%s" % g.user["id"], 12, 600)
    file_storage = request.files.get("photo")
    if file_storage is None:
        abort(400, "No image was sent.")
    file_id = _store_upload(file_storage, "photo")
    return jsonify(id=file_id, status="pending")


@bp.delete("/upload/photo/<int:file_id>")
@login_required
@role_required("model")
def delete_photo(file_id):
    row = one(
        "SELECT * FROM files WHERE id = ? AND owner_id = ? AND kind = 'photo'",
        (file_id, g.user["id"]),
    )
    if row is None:
        abort(404)
    run("DELETE FROM files WHERE id = ?", (file_id,))
    path = os.path.join(current_app.config["UPLOAD_DIR"], row["filename"])
    if os.path.exists(path):
        os.remove(path)
    return jsonify(ok=True)


@bp.post("/upload/proof")
@login_required
@role_required("agency")
def upload_proof():
    enforce_rate("proof:%s" % g.user["id"], 6, 3600)
    file_storage = request.files.get("proof")
    if file_storage is None:
        abort(400, "No document was sent.")
    file_id = _store_upload(file_storage, "proof")
    return jsonify(id=file_id, status="pending")
