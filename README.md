# BriefReady

## Sign in to BriefReady

Start the server using the steps below and open its address. Signed-out visitors see Sign in. Select Create account to register. Existing sessions open the workspace directly. Sign out to return to the login page. To test a fresh visit, use a private browser window. The server checks the session before serving the workspace and again before returning private data.

The included BriefReady.html is a shortcut to the default local server on port 8000. It requires that server to be running. On another device, open the actual server address in your browser. The previous offline demo is no longer used.

## Create a draft

Paste a client message or choose Website design, Mobile app or Brand identity. Click Generate brief or press Ctrl+Enter on Windows or Command+Enter on macOS. Signed-in users can generate a local draft without an AI key.

- The original request remains visible. Select a supporting quote to highlight its first exact match. The copy and save actions check literal quote matches. Check the meaning yourself, especially where the same words appear more than once.
- Edit the title and any row directly. Use the section names to jump, + Add to insert a row and × to remove it. For confirmed requirements or unclear wording, include an exact source excerpt.
- The deliverables checklist is proposed and unconfirmed. Checking an item only records progress. Copy brief captures the latest edits and progress. Copy questions captures only the current client questions. If automatic copying is blocked, select the text in the copy window and use the system copy command.
- Edit request starts a new review from the original. Regenerating replaces the draft. Copy or save edits before starting over.
- Use Save brief, then open Saved briefs in the header to retrieve it. When a request reports an expired session, the browser attempts to hold unsaved changes in this tab for the same account until sign-in. Save your work regularly.

Local analysis uses English rules for common project types. It can overlook implied scope, names, unusual wording, multilingual requests and conflicts. Individual passages longer than 1,000 characters need manual review. Use up to 12,000 characters per request and 40 items per section. Local review sends no request text to an AI service. When signed in with Gemini configured, Generate brief uses the server's structured analysis. A provider error produces a labeled local draft. Always confirm the output before agreeing to scope.

## Files in this update

- `frontend/login.html` and `frontend/static/login.js` provide sign-in and account creation. The two pages share `frontend/static/session.js`.
- `frontend/index.html` provides the composer and editable review.
- `frontend/static/app.js` handles editing, evidence, copying, session expiry and sign-out.
- `frontend/static/review.js` analyzes source text locally and proposes checklist items.
- `frontend/static/review.css` styles the responsive workspace in both themes.
- `frontend/static/project-tools.js` supports PDF export and project tools.
- `frontend/tests/review.test.js` tests the local review. With Node.js 18 or later, run `node --test frontend/tests/review.test.js` on either OS. Node.js is optional and is only needed to run this test file.
- `tools/build_standalone.py` writes an HTML shortcut. Set the BASE_URL environment variable for that command to build a shortcut for another server address.
- `README.md` contains the setup and verification steps. The existing Python dependencies in requirements.txt and the database schema are unchanged.

## Server setup

One FastAPI server serves the HTML, CSS, JavaScript and JSON API. Python 3.11 or 3.12 recommended. Extract the ZIP, open a terminal in BriefReady (the directory containing requirements.txt) and run these commands. Copy the example only on first install. Keep your actual .env private.

## macOS

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    cp -n .env.example .env
    .venv/bin/python -m pytest -q
    .venv/bin/python -m uvicorn backend.app.main:app --reload

## Windows 11 PowerShell

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    if (!(Test-Path .env)) { Copy-Item .env.example .env }
    .\.venv\Scripts\python.exe -m pytest -q
    .\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload

Open http://127.0.0.1:8000 exactly. If changing host or port update BASE_URL too. Stop with Ctrl+C. On subsequent runs use only the last command. Local API docs at /docs and readiness response at /health. Create separate environments on each OS.

## Project assistant, replies, translation and freelancer PDF

1. Sign in and paste a client message. Open Project assistant → Check gaps to preview suggestions, or use Generate brief to start an editable brief directly.
2. Ask privately uses the open brief, the most recent six conversation turns and your message. It can suggest questions for review. Chat is temporary. The assistant has no tools to browse other projects, contact clients, read your API key or operate the account. Review suggested changes before applying them.
3. Choose Add client reply only for actual client text. Paste the exact reply and click Review reply. Check proposed items and choose which earlier gaps, ambiguous phrases and questions have been resolved. Removals are opt-in. Apply to brief updates the working copy. Save brief persists the edits and the source record. Saved replies are append-only. The maximum is 16 replies with 4,000 characters each. Click a quote to find its first exact match in the original request or replies. Matching text does not prove the interpretation is correct.
4. Freelancer PDF downloads a private working document containing scope, evidence, open decisions, a suggested work plan, questions and the full client record. It uses the current edited draft, so there is no need to save first. For unsupported fonts, choose Save as PDF in the browser print dialog. Check glyphs and install suitable fonts for your language. To contact clients, use Contact client instead. Only selected questions are included.
5. Translate appears beside the request and in the editor. Choose a preferred target language. Preview the result before applying. In the composer, this creates a reading copy under the original. In the editor, it also replaces the editable title, notes, proposals and questions. Keep a copy of custom edits before applying. Original quotes and client replies remain unchanged. Save the brief to persist changes. The browser remembers the last successful target per account. Language-specific output from AI can still contain errors.

### Provider setup

Set GEMINI_API_KEY privately in .env and restart the server to enable generative AI. Never paste a key into the client request, assistant or public code. Use GEMINI_MODEL to choose a compatible model. Gemini requests send relevant project text to Google. Remove secrets and obtain permission before submitting confidential client material. A configured key is not a guarantee of provider access, billing or quota.

Without a key, the conversation assistant uses separate, limited English keyword rules. Its suggestions can differ from the in-browser draft. Rules can overlook details or flag an answered question. They cannot handle general conversation or validate client statements. Browser translation uses the built-in Translator API for available pairs. Choose the source language yourself and allow language pack downloads. Availability depends on your browser and device. Gemini mode detects the input automatically. No translation engine is guaranteed to support every language.

### Tests and files

Use the macOS or Windows commands above. No new Python dependencies. Run python -m pytest -q from the activated environment. The automated tests use a separate database and simulate Gemini and SMTP responses. For a manual check, try a new website request and a client reply confirming a page count. Verify that the exact reply appears after Save and reopen. Check the PDF and confirm that Contact client excludes the internal notes. Test translation with non-sensitive sample text.

Updated files are backend/app/analysis.py, backend/app/main.py, backend/tests/test_app.py, frontend/index.html, frontend/static/app.js, .env.example and README.md. Added files are backend/app/assistant.py, backend/app/handoff.py, backend/tests/test_assistant.py, frontend/static/project-tools.js and frontend/static/tools.css. Existing database rows remain compatible. The additional reply and translation fields are stored inside the existing per-user brief JSON.

## Two-minute walkthrough

1. Open the home page in a private window. Sign in or create an account. Choose the website icon and Generate brief.
2. Confirm that the website is the stated requirement and “modern” and “quickly” are open phrases. Check that the questions cover pages, visitor actions, content, budget and timing.
3. Change a note and one client question, check one proposed item, then paste Copy brief into a text editor. Look for the changes, a checked box and the original request. Paste Copy questions separately and verify that the private notes and original are absent.
4. Try replacing an exact quote with unrelated wording. Copy brief should identify the invalid quote. Restore the quote before continuing.
5. Save, start a new brief and reopen it from Saved briefs. Verify your changes and the original message. Sign out and use a different account to check isolation. The automated backend tests use a temporary database.

## Live analysis and identity

Edit .env, then restart. Set GEMINI_API_KEY and a GEMINI_MODEL available to your project with structured response support. Set GEMINI_MODEL to a model available to your Google account that supports structured output. Existing .env choices take precedence over the default. With a key and an authenticated account, Generate brief sends the original request to Google, including examples. Review consent and remove sensitive data. Errors leave input intact. Use manual mode if the service fails.

Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET and/or GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET. Register callback URLs at the provider using BASE_URL followed by /oauth/google/callback or /oauth/github/callback. Use a separate provider registration per environment. Configured providers appear on the login screen. Verified provider emails only. Matching email addresses are never automatically linked. Test with separate emails. Local password registration does not verify email ownership or offer account recovery.

## Chrome extension

Open chrome://extensions, enable Developer mode, choose Load unpacked and select extension/. Select ordinary webpage text, click BriefReady and then Open selection in BriefReady. Sign in if needed. Review before analysis. No persistent host access. Selection travels in a URL fragment (potentially visible in browser history) and temporarily in tab session storage. Avoid secrets. Restricted pages, form controls and embedded frames may not work. For hosting, change base in extension/popup.js to your HTTPS origin with trailing slash and reload the extension.

## Deployment

Read [Account recovery and PostgreSQL setup](docs/storage.md) before changing any existing deployment. Back up recoverable data first. Render requires a private PostgreSQL DATABASE_URL with TLS. Adding the variable alone to a version without the storage changes will not migrate any records.

Use a single Docker instance behind HTTPS. For self-hosted SQLite only, mount a persistent writable volume at /app/data (UID 10001) and set DB_PATH=/app/data/briefready.db. Build with docker build -t briefready . and expose container port 8000. Configure secrets through your host, never bake them into images. Set APP_ENV=production, BASE_URL to the exact public HTTPS origin, and SESSION_SECRET to a random value generated with python -c "import secrets; print(secrets.token_urlsafe(48))". Add Gemini and OAuth settings as needed. Set FORWARDED_ALLOW_IPS to trusted proxy IPs only. Preserve Host and forward HTTPS scheme. Check /health, browser login, provider callbacks, analysis and persistence after restart. Do not scale out with local SQLite or in-memory rate limits.

Before public use, configure proxy body and rate limits, backup and retention policies, email verification and recovery, abuse controls and monitoring. Review dependency versions and test real credentials with non-sensitive requests. Database contents are plaintext except password hashes and session token digests. No public hosting is provisioned.

## Files changed from Module 1

- backend/app/main.py — routing, OAuth, sessions, rate limits, CSRF origin and custom header checks, account ownership and history
- backend/app/storage.py — PostgreSQL and local SQLite persistence
- backend/app/analysis.py — Gemini request, structured validation, sample and evidence checks
- backend/tests/test_app.py — isolated integration tests
- frontend/index.html, frontend/static/styles.css, frontend/static/app.js — composer, account forms, editor and clipboard
- extension/manifest.json, extension/popup.html, extension/popup.js, extension/README.md — selected text capture
- requirements.txt, .env.example, README.md, Dockerfile, .dockerignore — setup and deployment


## Contact client

Open a brief and expand Contact client → Send to client. Choose a channel, uncheck anything that should stay private, or type a new question and click + Add. Adding a question edits the brief. Save it if you want to keep the edit. Selections are temporary and reset when you edit the question list in the editor or reopen the brief. Blank lines are skipped. Only the checked questions are used as the outgoing content.

- Email supports plain text and PDF. Enter an address for a draft or direct send.
- WhatsApp opens a text draft. Supply a phone number with country code or choose the recipient in WhatsApp.
- Messages copies the selected text and asks the browser to open an SMS app. Paste the text into the conversation.
- LinkedIn and X copy the text and open private messaging. Select the client and paste. No public post is created.
- Telegram accepts a username to open a draft. Leave it blank to copy the text and open Telegram Web.

Check the recipient before sending. No chat is sent automatically. Browser permissions, sign-in, pop-up settings and installed apps can affect handoff. For links over 1,900 characters BriefReady copies the text for manual pasting instead. Prefilled links can appear in browser history. For confidential questions use Copy text and open the app separately.

Files for this change are frontend/index.html, frontend/static/styles.css, frontend/static/app.js, frontend/static/contact.js and README.md. No new runtime dependencies. Run the existing server and refresh. To check locally, use the website example, uncheck all but one question and use Copy text. Verify the clipboard contains just the checked question. Then try Email → PDF attachment → Download PDF. The existing API tests still run with python -m pytest -q.

## Email settings
Select Email and choose Plain text or PDF attachment. Open email draft uses your device's default mail app. For a manual PDF, download the file and attach it yourself. Text is recommended for characters the PDF font cannot display.

Optional direct sending requires an SMTP provider supporting implicit TLS on port 465. In your private .env add MAIL_OWNER_ID (your numeric account ID shown in the dialog), SMTP_HOST (server name), SMTP_EMAIL (your sender address and login) and SMTP_PASSWORD (provider app password). Restart the server. Only this account can send directly. Review and confirm the recipient before sending. Provider acceptance does not guarantee inbox delivery. Never share .env. Clear the owner configuration before replacing the database.

Changed files include backend/app/main.py, backend/app/delivery.py, backend/tests/test_delivery.py, frontend/index.html, frontend/static/app.js, frontend/static/styles.css, requirements.txt, .env.example and README.md. Run python -m pip install -r requirements.txt and python -m pytest -q in the activated environment. Tests mock SMTP.


## Password visibility and signup

Select the eye icon on Login or Sign up to reveal or hide the password. Switching modes, leaving the tab or submitting the form hides it again. New accounts require 8–128 characters, an uppercase first letter, at least one decimal digit and at least one punctuation mark or symbol. Spaces do not count as special characters. Existing accounts can keep their current passwords.

Changed files for this update are frontend/index.html, frontend/static/app.js, frontend/static/styles.css, backend/app/main.py, backend/tests/test_app.py and README.md. No new packages or database changes. Run python -m pytest -q in the activated environment. To check in the browser, open Create account and try a missing number, missing special character, lowercase start and fewer than eight characters. Confirm the checklist updates, then toggle visibility and switch back to login.

## Profile logo and appearance

Click your circular picture in the header to open Profile & settings and see your full email. Without an uploaded picture, the avatar shows the first letter or number in your email. Upload, replace or remove a PNG, JPEG or WebP logo up to 5 MB. Square artwork with padding works best in the circular avatar. The browser resizes the artwork to 160 × 160 pixels. The server stores a PNG in the account_settings table. Your original file and filename stay on your device. Only the signed-in user can fetch their own logo. Client messages and PDFs do not include it.

Use the sun or moon button in the header to switch themes. The profile dialog only shows account and picture controls. The signed-out choice stays in this browser and is the default until you choose a theme on your account. The initial default is dark. A signed-in selection is saved automatically and follows you to other browsers on this server.

The supplied BriefReady wordmark is included unchanged at frontend/static/briefready.png and extension/briefready.png. frontend/static/briefready-icon.svg frames the document symbol from that same image for the browser tab. Sign-in, signup, the workspace header and extension/popup.html use the same image in both modes.

The update changes frontend/index.html, frontend/static/app.js, frontend/static/profile.js, frontend/static/styles.css, backend/app/main.py, backend/tests/test_app.py, requirements.txt and README.md. Pillow is explicitly listed for PNG encoding. Install dependencies and start with the commands above. Startup adds the account_settings table if missing. Preserve your own .env and data/briefready.db when upgrading.

Run python -m pytest -q in the activated environment to test authentication, theme persistence, logo storage, validation and account isolation. In the browser, switch themes while editing a draft, reopen the page after saving, and confirm your logo and chosen appearance persist. Remove the custom picture to restore your initial.

## Compact header and logo

The logo blends directly into the page. In light mode, the white lettering is displayed in a dark shade to keep it legible. The original PNG is unchanged. Your email is visible inside Profile & settings only, accessed by selecting the avatar.

This update changes frontend/index.html, frontend/static/styles.css, frontend/static/profile.js, extension/popup.html and README.md. There are no new dependencies or database changes. For an existing installation, refresh the site after updating these files. If using the extension, reload it in Chrome. See the commands above for a new installation. Check both themes at the login screen and in the workspace, then upload and remove a profile picture.
