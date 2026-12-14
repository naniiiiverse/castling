# Castling

A mobile-first casting network for Hyderabad connecting **models** and **verified agencies**.
Free to use, 18+ only. No photographers, no payments between users, no paid tiers.

**All 5 phases are implemented.** You (the owner) do not need to write or run any code —
everything runs in the cloud; your laptop and phone only need a browser.

## Everything is free — nothing is paid or trial-locked

| Piece | Cost | Notes / best free replacer |
|---|---|---|
| Flask, Jinja, SQLite, Authlib, requests, python-dotenv, gunicorn | Free (open source) | No licences, no seat limits. |
| Google OAuth sign-in | Free | No credit card needed on Google Cloud. |
| Google Fonts (Poppins) | Free (SIL OFL) | Self-hostable for fully offline use. |
| PWA + vanilla JS | Free | Install on Android/iOS straight from the browser. |
| "Buy me a chai" UPI link | Free | Optional; leave `CHAI_UPI_LINK` blank to hide it. |
| **GitHub** | Free | Public/private repos both free. Code home + auto-deploy. |
| **Render free web service** | Free | Easiest deploy. **Important:** local files (SQLite + uploads) are wiped on redeploy/restart/after 15 min idle. Fine for a demo; see below for permanent storage. |
| **Railway** | Free trial credit, then paid | Not permanently free. Config (`Procfile`) is included if you ever want it. |
| Google Play APK listing | One-time **$25** | Avoid — ship the PWA instead, install is free. |

**For permanent zero-cost storage**, the best options are an **Oracle Cloud Always Free VM**
(persistent disk, full internet, free forever) or **PythonAnywhere free** (persistent files,
though its free outbound network can block Google OAuth). The app is plain Python, so it runs
on any of them. The current Render setup is the fastest way to see it live for free.

## What we use, in one line

**GitHub** (free code home) → **Render** (free hosting, deploys from GitHub) →
**Google Cloud** (free sign-in) → your phone/laptop browser (installs it as a PWA).

## Setup steps

### 1. Google Cloud (free OAuth client)

1. <https://console.cloud.google.com/> → create a project.
2. **APIs & Services → OAuth consent screen**: External, app name `Castling`, add yourself as a
   **Test user** while developing. No billing needed.
3. **APIs & Services → Credentials → OAuth client ID → Web application**.
   - Authorised origins: `http://127.0.0.1:5000` and your Render URL.
   - Redirect URIs: `http://127.0.0.1:5000/auth/callback` and `https://<your-render-url>/auth/callback`.
4. Copy Client ID and Client secret into Render Variables as `GOOGLE_CLIENT_ID` and
   `GOOGLE_CLIENT_SECRET`. Put your admin email(s) in `ADMIN_EMAILS` (comma-separated).
5. Generate `SECRET_KEY`: `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

### 2. GitHub (free)

1. Create a free account at <https://github.com/signup>.
2. Create a repository named `castling`.
3. Upload this folder's files to it (the browser can upload the whole set; no terminal needed).

### 3. Render (free hosting)

1. Sign up at <https://dashboard.render.com/register>.
2. **New → Blueprint** and select the `castling` repo, or **New → Web Service** with:
   - Build: `pip install -r requirements.txt`
   - Start: `gunicorn "app:create_app()" --bind 0.0.0.0:$PORT --workers 1 --timeout 60`
   - Plan: **Free**
3. Add Variables: `SECRET_KEY`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `ADMIN_EMAILS`,
   `COOKIE_SECURE=1`, `DATA_DIR=/opt/render/project/src/data`.
4. Add the Render URL to the Google redirect URIs above. Done — the app is live.

### 4. Install the PWA

Open the Render URL in Chrome on Android → menu → **Install app / Add to Home screen**.
It works offline for the home and legal pages, uses your real login when online, and costs nothing.

## Local development (only if you want it)

Python 3.10+:

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env
flask --app app run
```

Database and uploads go to `./data` (git-ignored). Nothing here is required to use the hosted app.

## SEO

Live pages include canonical URLs, meta/OG/Twitter tags, JSON-LD `WebSite` markup, a
versioned favicon/PWA icon, `robots.txt` and `sitemap.xml`. Private routes (`/admin`,
`/messages`, `/account`) are disallowed in `robots.txt`.

## Android app (optional)

The PWA installs free from Chrome. A ready-to-build WebView project lives in `android/` —
open it in Android Studio (free) and use **Build → Build APK(s)** to get a sideloadable APK.
See `android/README.md`. No Play Store fee is involved.

## Roles and rules

- **Model**: profile with DOB (server blocks under-18), height, hair, experience, languages,
  categories, social link, optional weight/skin tone (never search filters), photos, intro video.
- **Agency**: name, registration/GST, proof document (admin-only), website, social, contact person.
- **Admin**: emails in `ADMIN_EMAILS`; approves/rejects profiles, new photos, calls; handles reports
  and bans.
- Approved agencies post calls with pay or "Unpaid". Approved models apply, max 5 per rolling
  7 days, no duplicates; withdrawing never restores the count. Status: applied → shortlisted →
  selected / not selected. Venue is visible only to shortlisted/selected.
- Only agencies can start a DM; both can reply. Models see a safety note.
- Every account can delete itself (admin accounts are protected).

## Security

Server-side role/status checks on every route; CSRF on all unsafe requests; Jinja autoescaping;
DB-backed rate limits; browser-side resize + server-side signature/size validation; private files
served only through permission-checked routes; social links shown only to approved agencies;
proof documents admin-only; secrets only in env vars.

## Phases

1. Setup + Google login + roles — done
2. Profiles + admin approval — done
3. Casting calls + applications — done
4. DMs + reports — done
5. Legal + PWA + deploy — done
