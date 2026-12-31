![BriefReady. A bakery request becomes a private work plan and a client question about the launch date.](docs/workflow.svg)

# BriefReady

A freelancer can promise online ordering. Can they promise delivery “soon”? BriefReady connects each requirement to the client's words, flags unanswered decisions and helps the freelancer ask for the missing details.

**[Open the website](https://briefready-b1uj.onrender.com/)** · **[Get the judge ZIP](downloads/BriefReady-Judges.zip?raw=true)** · [Extension source](extension/) · [Developer guide](docs/DEVELOPMENT.md)

## Start here

| What you want to try | How to start |
| --- | --- |
| **An offline walkthrough** | Extract the judge ZIP and double-click **START-HERE.html**. Choose **Review the brief**, then **Choose questions**. No account or mailbox is needed. |
| **The website** | [Open BriefReady](https://briefready-b1uj.onrender.com/), sign in or choose **Create account**, then follow the example below. |
| **The browser extension** | [Install on desktop Chrome or Edge](#install-the-extension). Start with **Try a sample** to keep personal email out of the demo. |

> **For organizers** · Share the original ZIP directly with judges who cannot access this repository. Keep the folder structure intact. The offline guide uses the website’s local analysis and the extension’s reply function. The live workspace requires internet access and a BriefReady account.

## Walk through the website

Paste this fictional message into **Client request**.

> I need a modern website for my bakery with online ordering. I want it ready soon.

1. **Generate brief.** The editor opens next to the original request. Look for **Local draft** or **Gemini draft** to see which analysis ran.
2. **Verify the evidence.** Click the quote “online ordering” under confirmed requirements. BriefReady highlights the words in the original message.
3. **Resolve ambiguity.** Look for “modern” and “soon”. Ask for a design reference and a concrete date. Budget and payment method are still open.
4. **Edit the plan.** Rename the brief, change a question and check one proposed deliverable. Checking a task tracks progress. Client approval is a separate decision.
5. **Save and reopen.** Select **Save brief**, then **New request**. Open **Saved briefs** using the history icon and select your title. Check that your edits survived.
6. **Compare the outputs.** Use **Copy brief** for private notes. Use **Copy questions** for a list to review. With the extension installed, try the private PDF and the selective reply below.

### What the sample demonstrates

| Client wording | How to interpret it | What to ask or do |
| --- | --- | --- |
| “online ordering” | A confirmed feature | Include it in the proposed checklist. |
| “modern” | A preference with no design reference | Can you share a site you like? |
| “soon” | A deadline has yet to be agreed | What date do you need the site ready by? |
| No payment method specified | An open decision | How should customers pay? |

These are examples. The precise draft depends on the analysis mode and your edits.

## Install the extension

Use a desktop browser that permits unpacked extensions. This is a test build distributed directly from the repository.

1. Download **[BriefReady-Judges.zip](downloads/BriefReady-Judges.zip?raw=true)** and extract it. If you already cloned this repository, use its **extension** folder.
2. In a new tab, type `chrome://extensions` in Chrome or `edge://extensions` in Edge.
3. Turn on **Developer mode** and select **Load unpacked**.
4. Select the **extension** folder containing [manifest.json](extension/manifest.json). Pin **BriefReady** from the Extensions menu. Keep the extracted folder on disk.

### Make a brief from the toolbar

| Step | Action | What to expect |
| --- | --- | --- |
| 01 · Choose | Click BriefReady and **Try a sample**. Alternatively open one Gmail or Outlook message and choose **Read open email**, highlight a passage and choose **Read selected text**, or use **Paste text**. | An editable preview appears. No real email is needed for the sample. |
| 02 · Review | Remove private details. Click **Open in BriefReady**. | A new tab opens on the Render workspace. You can sign in there. |
| 03 · Insert | Click **Insert email** within ten minutes, then **Generate brief**. | Your reviewed text enters an empty request. Existing work stays intact. |
| 04 · Keep | Edit and **Save brief**. With the brief open, click the extension and choose **Download private PDF**. | Your browser downloads `freelancer-brief.pdf`. Keep it private. |
| 05 · Reply | Choose **Read questions**. Select one safe question, check the preview, then **Copy reply**. | The reply contains a greeting, the selected question and a closing. Nothing is sent automatically. |

**Privacy check** · Paste the reply into a blank note. Verify that unchecked questions, internal notes and the full request are absent. Read every selected question for sensitive wording before sharing. The extension never adds the private PDF to a message.

## How the algorithm works

```mermaid
flowchart TD
  A["Paste a request or choose an example"] --> D["Review the request"]
  B["Read one email or selected text"] --> C["Preview and remove private details"]
  C -->|Insert email| D
  D -->|Generate brief| E["Run local analysis in the browser"]
  E --> F{"Gemini enabled?"}
  F -->|Yes| G["FastAPI checks the generated structure and source quotes"]
  F -->|No| H["Use local suggestions"]
  G -->|Invalid or unavailable| H
  G -->|Verified| I["Review scope, decisions, tasks and questions"]
  H --> I
  I --> J["Save the brief or download a private PDF"]
  I --> K["Select client questions"]
  K --> L["Preview reply and copy for manual sending"]
```

- [Local analysis](frontend/static/review.js) recognizes project types, matches wording against rules and proposes missing decisions. The browser keeps an editable draft.
- [Optional Gemini analysis](backend/app/analysis.py) runs through FastAPI when configured. Source quotes in confirmed and unclear items must appear in the supplied text. The freelancer still checks meaning and scope.
- [Authentication and history](backend/app/main.py) associate saved briefs with the signed-in account. The current server uses SQLite. A temporary host can lose local records on restart. Use synthetic data for judging and keep a private export.
- [Extension handoff](extension/worker.js) keeps the reviewed text in temporary browser session storage, scoped to the new tab. [Reply preparation](extension/capture.js) reads the question fields separately.

## If something gets in the way

| Symptom | Next step |
| --- | --- |
| Loading takes a while | The hosted server may be waking up. Try the offline example while you wait. |
| Browser blocks extensions | Use the website and paste the example. On managed devices, follow the administrator's policy. |
| **Read open email** cannot isolate one message | Select just the request on the page, or use **Paste text**. |
| **Insert email** is missing | Return to the new tab from the extension. Start another import if ten minutes have passed. |
| The PDF button fails | Open the saved or generated brief, close any dialog and use the extension’s **Download private PDF**. |

## Run locally

From the repository root, use Python 3.12 and Node.js 20 or newer for the JavaScript tests.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn backend.app.main:app --reload
```

Open [the local workspace](http://127.0.0.1:8000/). A local account belongs to that server. The packaged extension points to the hosted workspace by default.

```sh
.venv/bin/python -m pytest -q backend/tests
node --test extension/tests/extension.test.js frontend/tests/review.test.js
python3 tools/package_extension.py
```

[Setup, Windows instructions and optional services](docs/DEVELOPMENT.md) · [Extension permissions and local configuration](extension/README.md) · [Server tests](backend/tests/)
