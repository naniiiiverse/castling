# Castling — delivery handoff

## Live / remote

- **App:** https://castling-dyiw.onrender.com
- **Repo:** https://github.com/naniiiiverse/castling (branch `main`)
- **Render service ID:** `srv-dcfeifl6e07s73cgbb7g`
- **Hosting:** Render free web service (auto-deploys on push to `main`)
- **Google OAuth client:** Web application, Client ID/secret already set as Render env vars.
  Authorised origin `https://castling-dyiw.onrender.com`, redirect URI
  `https://castling-dyiw.onrender.com/auth/callback` (added by owner).

## Status at handoff

- All 5 phases implemented; app builds and runs.
- Local QA (run twice): **17 page checks passed**, full flow
  apply → shortlist → DM → report → ban → delete passed, CSRF rejection verified.
- Repo scanned: **no tokens/secrets committed**.
- Live route check: `/healthz`, `/`, `/legal`, `/manifest.webmanifest` = 200;
  `/castings` and `/admin` = 302 for guests (correct).
- **Bug found and fixed locally:** `/sw.js` returned 500 because `send_from_directory`
  was given an unsupported `headers=` argument. Fixed by setting headers on the
  response object; local re-test gives 200 with `Service-Worker-Allowed: /`.
- The corrected `app.py` is on GitHub `main` (commit `d53f175c80ef6235279b6608cb3f3b28d5c27cef`).
- Render did not auto-deploy that commit, so a deploy was triggered manually via the Render API
  (`dep-dcfoe90m7kps73f3msk0`) and reached `live`.
- **Final live check passed:** `/healthz`, `/sw.js`, `/`, `/legal` all return 200;
  `/sw.js` serves `application/javascript` with `Service-Worker-Allowed: /`.

## Upgrades delivered (after owner review)

1. **Messages** redesigned as Instagram-style conversations: inbox list, avatars, left/right
   chat bubbles, header with Report link, sticky composer, 4-second polling.
2. **Casting-call reports**: "Report this call" on every casting card → new report form →
   stored as `target_type='call'` with `call_id`; admins see the call title in the review queue.
   Schema migration added for existing databases.
3. **Fonts** changed to **Anton** (tall condensed headings) + **Manrope** (body), both free
   Google Fonts (OFL).
4. **Name change** fixed: model profile submissions now update `users.name`, so the displayed
   name is no longer stuck to the Google account name.
5. Homepage no longer mentions photographers.
6. Homepage "For models" / "For agencies" text blocks removed.
7. Legal copy: 2-hour promise changed to "as soon as possible".

Latest commit: `9cf594b296bd2e7e95472f86dca42fc344d93d92` on `main`; deploy reached `live`.
Live verification: home has no "photographers"/"For models" text, legal says "as soon as possible",
CSS serves Anton/Manrope and bubble styles, `/sw.js` = 200. All local QA suites still pass.

## Latest changes (deployed)

- Font changed to **Poppins** everywhere (primary), with plain `sans-serif` fallback.
- Homepage duplicate logo removed: header keeps the single `CASTLING.` brand; hero now reads
  "NEW FACES. REAL CASTINGS."
- Google sign-in failures now show a friendly retry screen (`auth_error.html`) instead of a
  blank 500 page; OAuth callback errors are logged.
- Commit `6ef1df217585ec04fa4bdcac513df02ca8b181c6` deployed; local QA suites all pass;
  live checks confirm Poppins, new hero, `/login` still 302 to Google.

**Sign-in / cache investigation:** Render logs show successful `/auth/callback` → `/dashboard`
flows, and clicking the live homepage button in a test browser navigated to
`accounts.google.com`. The owner confirmed the problem was browser cache. Automatic
cache-busting is now in place (commit `ddc9414`):

- Static files are hashed at startup; CSS/JS/icons get `?v=<hash>` and the service worker is
  registered as `/sw.js?v=<hash>`.
- The service worker names its cache from that version and deletes all older caches on
  activation, so each deploy gets a fresh shell automatically.
- HTML responses send `Cache-Control: no-cache, must-revalidate`.
- Emergency manual reset endpoint: `/clearcache` (unregisters SW, deletes caches, returns home).

Live verification: home 200 with versioned assets and no-cache header, SW uses dynamic version,
`/clearcache` 200, `/login` 302 → Google.

## SEO + Android (last changes)

- SEO added: canonical, meta description/keywords/robots, Open Graph, Twitter card, JSON-LD
  `WebSite`, `robots.txt` and `sitemap.xml`; private routes disallowed in robots.
- Asset version now hashes **templates as well as static files**, so every deploy gets a new
  version and old caches are dropped. Deployed version: `f7bea22d18`.
- Free emergency reset URL: `/clearcache`.
- Android: a ready-to-build WebView project is in `android/` (builds a real APK in free
  Android Studio). A finished `.apk` could not be produced in this environment: Java exists,
  but there is no Android SDK, Gradle or signing tool. The PWA install remains the zero-build
  free option. Commit `58506b6` includes these docs/project files.

## Next session checklist

1. **Owner tests Google sign-in in Brave** (steps below). I cannot do this: the automated
   browser is bot-blocked and I have no Google Cloud access.
2. If Google says "access blocked / app unverified", open OAuth consent screen in Google Cloud
   and add `barathnetha15@gmail.com` as a **Test user** (or publish the app). I cannot do this
   without access.
3. Optional: verify dark mode, PWA install, photo upload, call posting and shortlisting live.
4. Auto-deploy is configured (`autoDeploy: yes`, trigger `commit`), but the commit made through
   GitHub's API did not fire it (likely no webhook on the API-created repo). Manual deploy via
   Render API works. If a future push does not redeploy, trigger a deploy manually.
5. Rotate the GitHub PAT and Render API key pasted in chat if desired.

### Brave test steps (owner)

1. Open https://castling-dyiw.onrender.com — expect the Castling landing page (may take ~1 min
   on first load because the free service sleeps).
2. Click **Continue with Google** — expect Google's account chooser/consent page.
3. Sign in with `barathnetha15@gmail.com` — you are an admin, so you should land on the dashboard
   with **Approvals** in the nav and status `approved`.
4. Sign out, then sign in with another Google email — expect the **Join as** screen (model/agency).
5. If step 3/4 shows a Google error about an unverified app, add that email as a Test user on the
   OAuth consent screen and retry.

## Notes / caveats

- Render free tier sleeps after ~15 minutes idle; first request after sleep takes ~1 minute.
- Free tier has an ephemeral filesystem: SQLite and uploads are wiped on redeploy/restart.
  Permanent zero-cost options (Oracle Always Free VM, PythonAnywhere) are described in README.
- No payments, no photographers, no paid tiers. PWA installs free (no Play Store/APK fee).
