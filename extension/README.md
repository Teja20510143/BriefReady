# BriefReady for Chrome and Edge · 1.2.1

**Start here** · In the extracted judge kit, open **START-HERE.html** beside the **extension** folder for an offline example. A live brief requires an internet connection and a BriefReady account. The example never needs access to a personal inbox.

## Install the test build

1. Extract the ZIP to a folder you will keep, or use the repository's `extension/` directory. Leave the files inside that folder together.
2. Open `chrome://extensions` in Chrome or `edge://extensions` in Edge. Turn on **Developer mode**.
3. Click **Load unpacked**. Select the folder that contains `manifest.json`. Pin BriefReady for easy access. Disable an older copy if necessary.

Use Chrome 120+ or a current Chromium-based Edge. Disable older copies before loading a new folder. For an existing tab, use the extension's **Download private PDF** right away, even for unsaved edits. Save your work before refreshing. The **Freelancer PDF** button uses the update on tabs opened or reloaded after installing 1.2.1.

## If the workspace shows a gateway error

Open the usual [BriefReady website](https://briefready-b1uj.onrender.com/). On a 502, 503 or 504 error page, the extension checks the public health endpoint for up to 90 seconds. Once the service responds, it reopens the same address automatically. It allows one automatic retry per tab in two minutes to prevent loops. If the check times out, select **Try again**.

This works when the browser lets extensions run on the error page. If Chrome or Edge shows its own network error screen, wait about a minute and refresh the tab once. The extension never submits a form, refreshes an open editor, or sends account details to the health endpoint.

## Try a sample first

Click the BriefReady toolbar icon and **Try a sample**. On the workspace tab, choose **Try a sample in a new tab**. Both show the fictional bakery request without reading page content. Edit the preview and continue at step 3 below. To supply text yourself, use **Paste text** on a regular tab and paste into the blank preview. The extension never reads the clipboard automatically.

## Try a webmail message

1. Open a sample message in Gmail or Outlook on the web. Try “I need a bakery website with online ordering. I want it ready soon.”
2. Open BriefReady. Click **Read open email** to allow reading one displayed body, or highlight just the request and use **Read selected text**. Other webmail sites can use selection on ordinary pages.
3. Edit the preview. Remove names, contact details, old replies, secrets and any information you cannot share. Choose **Discard** to cancel or **Open in BriefReady** to continue.
4. Sign in on [BriefReady on Render](https://briefready-b1uj.onrender.com/) if prompted. Confirm the correct account. Click **Insert email** within ten minutes in that tab. An existing request is never overwritten.
5. Review the text and the analysis notice. **Generate brief** runs the existing site workflow. Check the result and correct the questions. **Save brief** stores the brief in your account.
6. Open a generated or saved brief on Render. Click **Freelancer PDF** for a direct download of `freelancer-brief.pdf`. The extension's **Download private PDF** button also works directly. Your browser may ask where to save the file, depending on your download settings. Keep the file private.
7. To prepare a reply, open the extension on the same brief and click **Read questions**. Only the question fields are used. If the site's contact dialog is open, the extension offers only the questions checked there.
8. Select each question you want to share. Review the whole reply for confidential information, including anything in generated questions. Click **Copy reply** and paste into your original mail thread. Add your name, verify the recipient and send it yourself. The extension has no send action.

## Privacy and limits

- **Freelancer PDF** uses the site's authenticated PDF endpoint once. A valid server PDF downloads as usual. On a server error, timeout, failed connection, malformed PDF or unsupported font, the extension creates the PDF on the device. Sign-in and field validation errors stay visible. There is no print or confirmation step.
- **Download private PDF** in the popup always runs locally. Both buttons use the editor's current values and validate the quotes. The local file includes the original request, the brief sections, a suggested plan with the deliverables checklist, questions and any translation and replies. Its work plan and layout can differ from the server export. Lines with characters outside the standard PDF fonts use the browser's installed fonts and are drawn as images. Only a status code returns to the popup. The extension never attaches the file to a reply.
- The popup checks the active tab's URL to show the appropriate buttons. It reads page content only after your click. There is no background inbox access. No mail password, API key or OAuth token is needed by the extension.
- The preview stays in the popup until you choose to open the workspace. A one-time import is bound to the new tab using browser extension session storage. The address contains no email text. The import expires after ten minutes. Insertion, discard and closing that tab clear the pending copy. Cleanup may be delayed while the browser sleeps, but expired requests are rejected.
- A content script runs only on the configured BriefReady host. It checks for a pending import. The email reaches the website when you click **Insert email** in the signed-in workspace. The site's own privacy and retention rules then apply. With Gemini enabled, generation sends the request through the existing backend to Gemini. Otherwise the site can use its local analysis. Copying a reply puts it on the system clipboard, which may sync across devices.
- Open-message detection uses visible page elements on mail.google.com and outlook.live.com, outlook.office.com or outlook.office365.com. These layouts may change. Known quoted blocks and signatures are skipped where recognized. Always review the preview. If a thread is ambiguous or the email is inside a frame, select a passage or paste it directly into the website. The limit is 12,000 characters. Selection in form fields, restricted pages and embedded frames is unsupported.
- The extension uses the Render workspace because it serves sign-in and the app together. A Netlify session may be separate. For another trusted deployment, update `WORKSPACE` in `config.js` (origin without a trailing slash) and both content script matches in `manifest.json` (origin plus `/*`). Use HTTPS for hosted deployments. For local development only, the original origin is `http://127.0.0.1:8000`. Keep the matches limited to that host and reload.

## Development checks

From the repository root, run `node --test extension/tests/extension.test.js frontend/tests/review.test.js` with Node 20+ and `python -m pytest -q backend/tests` with the existing project dependencies. The tests simulate Chrome APIs. For a native check, install unpacked and follow the sample above. Also verify sign-in, an ambiguous thread, a discarded import, a second tab without the import, and an empty reply until questions are selected. Use synthetic data and leave the email unsent.
