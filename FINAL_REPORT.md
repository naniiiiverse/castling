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
