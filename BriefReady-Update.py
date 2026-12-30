"""Apply the BriefReady glass UI to a local project. Python 3.8+ with no dependencies.

Run python3 BriefReady-Update.py (or append the path to the project).
Only frontend/index.html and frontend/static/review.css are replaced.
The current pair is backed up in the project, outside the published static files.
Checks stop the update if either file contains unrecognized local edits.
"""
from hashlib import sha256
from pathlib import Path
import os
import shlex
import shutil
import sys
import tempfile


def project_root():
    if len(sys.argv) > 2:
        raise SystemExit('Pass one project folder, or run without arguments.')
    if len(sys.argv) == 2:
        root = Path(sys.argv[1]).expanduser()
    else:
        print('Drag your running BriefReady project folder from Finder here, then press Return.')
        print('If you are already in that folder, just press Return.')
        line = input('Project folder: ').strip()
        if line and not Path(line).expanduser().is_dir():
            parts = shlex.split(line)
            if len(parts) != 1:
                raise SystemExit('Please select just one folder. No changes made.')
            line = parts[0]
        root = Path(line or '.').expanduser()
    root = root.resolve()
    if root.name == 'frontend' and (root / 'index.html').exists():
        root = root.parent
    if not (root / 'backend/app/main.py').is_file() or not (root / 'frontend/static/app.js').is_file():
        raise SystemExit('Choose the folder containing both backend and frontend. No files were changed.')
    return root


def install(root):
    previous = {}
    changes = {}
    for relative, (known, source) in FILES.items():
        path = root / relative
        if not path.is_file() or path.resolve() != path:
            raise SystemExit('Missing or linked file: ' + relative + '. No changes made.')
        old = path.read_bytes()
        normalized = old.replace(b'\\r\\n', b'\\n')
        new = source.encode('utf-8')
        if normalized == new:
            continue
        if sha256(normalized).hexdigest() not in known:
            raise SystemExit(relative + ' has separate edits. Nothing changed. Merge using the project ZIP.')
        previous[relative] = old
        changes[relative] = new
    if not changes:
        print('The glass update is already installed in', root)
        return
    backup = Path(tempfile.mkdtemp(prefix='BriefReady-backup-', dir=str(root)))
    for rel in FILES:
        target = backup / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / rel, target)
    print('Backed up both frontend files to', backup)
    with tempfile.TemporaryDirectory(dir=str(root)) as temporary:
        prepared = Path(temporary)
        for rel, data in changes.items():
            staged = prepared / rel
            staged.parent.mkdir(parents=True, exist_ok=True)
            staged.write_bytes(data)
            shutil.copymode(root / rel, staged)
        applied = []
        try:
            for rel in changes:
                if (root / rel).read_bytes() != previous[rel] or (backup / rel).read_bytes() != previous[rel]:
                    raise RuntimeError('A file changed during the update. Please check ' + rel)
                os.replace(prepared / rel, root / rel)
                applied.append(rel)
            for rel in changes:
                if (root / rel).read_bytes() != changes[rel]:
                    raise RuntimeError('Could not verify ' + rel)
        except BaseException:
            for rel in reversed(applied):
                staged = prepared / rel
                shutil.copy2(backup / rel, staged)
                os.replace(staged, root / rel)
            raise
    print('Updated the BriefReady frontend in', root)


# Source files are included as readable text. No downloads or network access.
FILES = {
    'frontend/index.html': (('6d578aee85a7aef948b8d557541764db21c233be2152a1716e85550c85b51016', '00766cf31a17f044e70df79bea2f872c189ec6504d971faf319d10c353e2e4f9'), r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BriefReady</title><link rel="icon" type="image/svg+xml" href="/static/briefready-icon.svg"><link rel="stylesheet" href="/static/styles.css"><script defer src="/static/profile.js"></script><script defer src="/static/review.js"></script><script defer src="/static/app.js"></script><script defer src="/static/contact.js"></script><link rel="stylesheet" href="/static/tools.css"><script defer src="/static/project-tools.js"></script><link rel="stylesheet" href="/static/review.css"></head>
<body>
<svg id="waves" viewBox="0 0 1500 690" preserveAspectRatio="none" aria-hidden="true" focusable="false"></svg>
<!-- Map the original black background to white for multiply blending in light mode.
     Keep the red artwork red and switch the white lettering to dark ink. -->
<svg width="0" height="0" class="wordmark-filter" aria-hidden="true" focusable="false">
  <defs>
    <filter id="brand-light" color-interpolation-filters="sRGB" x="0%" y="0%" width="100%" height="100%">
      <feColorMatrix type="matrix" values="
        -.11 -.78  0    0  1
        -.96  .055 0    0  1
        -.92  .05  0    0  1
         0    0    0    1  0"/>
    </filter>
  </defs>
</svg>
<header id="workspaceHeader" hidden>
  <img class="wordmark" src="/static/briefready.png" width="1600" height="533" alt="BriefReady">
  <button id="savedToggle" aria-label="Saved briefs" aria-controls="library" aria-expanded="false" hidden><svg class="glyph" aria-hidden="true" viewBox="0 0 24 24"><path d="M3 10a9 9 0 1 1 2 8M3 4v6h6m3-3v5l4 2"/></svg><span>Saved briefs</span></button>
  <button type="button" class="theme-toggle" aria-label="Switch to light mode"><svg class="sun" aria-hidden="true" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 1.4m0-14.2-1.4 1.4M6.3 17.7l-1.4 1.4"/></svg><svg class="moon" aria-hidden="true" viewBox="0 0 24 24"><path d="M21 13.1A9.1 9.1 0 0 1 10.9 3 9.1 9.1 0 1 0 21 13.1Z"/></svg></button>
  <button type="button" id="openProfile" aria-haspopup="dialog" aria-controls="profilePanel" aria-label="Profile and settings" title="Profile & settings">
    <span class="avatar" aria-hidden="true"><span class="initial"></span><img hidden alt=""></span>
  </button>
  <button id="logout" aria-label="Sign out" title="Sign out">
    <svg aria-hidden="true" viewBox="0 0 24 24"><path d="M10 4H4v16h6m-1-8h12m-5-5 5 5-5 5"/></svg><span>Sign out</span>
  </button>
  <button id="signIn">Sign in <svg class="glyph" aria-hidden="true" viewBox="0 0 24 24"><path d="M4 12h15m-6-6 6 6-6 6"/></svg></button>
</header>
<main><section id="welcome" hidden>
<button type="button" class="theme-toggle" aria-label="Switch to light mode"><svg class="sun" aria-hidden="true" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 1.4m0-14.2-1.4 1.4M6.3 17.7l-1.4 1.4"/></svg><svg class="moon" aria-hidden="true" viewBox="0 0 24 24"><path d="M21 13.1A9.1 9.1 0 0 1 10.9 3 9.1 9.1 0 1 0 21 13.1Z"/></svg></button>
<button id="backDesk"><svg class="glyph" aria-hidden="true" viewBox="0 0 24 24"><path d="M20 12H5m6-6-6 6 6 6"/></svg>Back to brief</button><form id="auth"><img class="wordmark" src="/static/briefready.png" width="1600" height="533" alt="BriefReady"><h2 id="heading">Welcome back</h2>
<label for="email">Email</label>
<div class="login-email">
  <svg aria-hidden="true" viewBox="0 0 24 24"><circle cx="12" cy="8" r="4"/><path d="M4.5 21v-1a7.5 6 0 0 1 15 0v1"/></svg>
  <input id="email" type="email" autocomplete="email" required maxlength="254">
</div>
<label for="password">Password</label>
<div class="password-field">
  <input id="password" type="password" autocomplete="current-password" required minlength="8" autocapitalize="none" spellcheck="false">
  <button type="button" id="togglePassword" aria-controls="password" aria-label="Show password" title="Show password">
    <svg aria-hidden="true" viewBox="0 0 24 24">
      <path d="M2 12c2.6-4.5 6-7 10-7s7.4 2.5 10 7c-2.6 4.5-6 7-10 7s-7.4-2.5-10-7Z"/>
      <circle cx="12" cy="12" r="3"/>
      <path class="eye-slash" d="M3 3l18 18"/>
    </svg>
  </button>
</div>
<ul id="passwordRules" aria-label="New password requirements" hidden>
  <li id="lengthRule">8–128 characters</li>
  <li id="capitalRule">Starts with a capital letter</li>
  <li id="numberRule">At least one number</li>
  <li id="symbolRule">At least one special character, such as ! @ #</li>
</ul>
<button class="primary" id="submit">Sign in →</button><button type="button" id="switch">New here? Create account</button><div id="providers"></div></form></section>
<section id="desk" hidden>
<aside id="library" hidden aria-label="Saved briefs"><button id="fresh" class="primary">＋ New brief</button><h3>Saved briefs</h3><div id="history"></div></aside>
<div id="composer" role="region" aria-labelledby="request-label">
  <div class="writer">
    <div class="writer-head">
      <label id="request-label" for="source"><svg class="glyph" aria-hidden="true" viewBox="0 0 24 24"><path d="M21 5v11a2 2 0 0 1-2 2H9l-6 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2ZM7 8h10M7 12h6"/></svg>Client request</label>
      <button id="paste"><svg class="glyph" aria-hidden="true" viewBox="0 0 24 24"><path d="M9 5H6a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-3M9 3h6v4H9zM8 12h8m-8 4h5"/></svg>Paste</button>
    </div>
    <textarea dir="auto" id="source" maxlength="12000" aria-describedby="privacy" rows="6" placeholder="Paste a message, email, or project description here…"></textarea>
    <div class="writer-actions">
      <span id="counter">0 / 12,000</span>
      <button id="clearText" hidden>Clear</button>
      <button class="primary" id="analyze"><svg class="glyph" aria-hidden="true" viewBox="0 0 24 24"><path d="M10 4c1.2 6.3 2.7 7.8 9 9-6.3 1.2-7.8 2.7-9 9-1.2-6.3-2.7-7.8-9-9 6.3-1.2 7.8-2.7 9-9ZM19 1v6m-3-3h6"/></svg><span>Generate brief</span></button>
    </div>
  </div>
  <div class="reading" id="sourceReading" hidden></div>
  <div class="privacy"><svg class="glyph" aria-hidden="true" viewBox="0 0 24 24"><path d="M12 2 4 5v6q0 7 8 11 8-4 8-11V5ZM8.8 12l2.2 2.2 4.5-4.5"/></svg><span id="privacy"></span></div>
  <div class="member-tools"><div class="request-tools"><button class="tool-open" data-open-chat aria-haspopup="dialog"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 13v3a3 3 0 0 1-3 3H9l-6 3V7a3 3 0 0 1 3-3h6M7 10h5m-5 4h8M18 1l1.5 4L23 6.5 19.5 8 18 12l-1.5-4L13 6.5 16.5 5Z"/></svg>Project assistant</button><button class="tool-open" data-open-language aria-haspopup="dialog"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10"/><ellipse cx="12" cy="12" rx="4" ry="10"/><path d="M2 12h20"/></svg>Translate</button><button id="manual">Manual draft</button></div></div>
  <div class="example-dock">
    <h2 class="try" id="example-heading">Try an example</h2>
    <div class="examples" role="group" aria-labelledby="example-heading">
      <button type="button" id="quick" aria-label="Website design example"><svg class="glyph" aria-hidden="true" viewBox="0 0 24 24"><path d="M5 4h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2ZM3 9h18m-14-2.6h.1m2.9 0h.1"/></svg><span class="example-name" aria-hidden="true">Website design</span></button>
      <button type="button" id="sample" aria-label="Mobile app example"><svg class="glyph" aria-hidden="true" viewBox="0 0 24 24"><path d="M8 2h8a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2ZM11 18.8h2"/></svg><span class="example-name" aria-hidden="true">Mobile app</span></button>
      <button type="button" id="identity" aria-label="Brand identity example"><svg class="glyph" aria-hidden="true" viewBox="0 0 24 24"><path d="m3 3 14 4 2 8-4 4-8-2Zm0 0 7 7m6 10 5-5 2 2-5 5ZM12 10a2 2 0 1 0 .001 4A2 2 0 0 0 12 10Z"/></svg><span class="example-name" aria-hidden="true">Brand identity</span></button>
    </div>
  </div>
</div>
<div id="editor" hidden>
  <div class="result-bar">
    <button id="newRequest"><svg class="glyph" aria-hidden="true" viewBox="0 0 24 24"><path d="M20 12H5m6-6-6 6 6 6"/></svg>New request</button>
    <div class="main-actions">
      <button id="ask"><svg class="glyph" aria-hidden="true" viewBox="0 0 24 24"><path d="M21 5v11a2 2 0 0 1-2 2H9l-6 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2ZM7 8h10M7 12h6"/></svg>Copy questions</button>
      <button id="copy" class="primary"><svg class="glyph" aria-hidden="true" viewBox="0 0 24 24"><path d="M10 9h10a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H10a1 1 0 0 1-1-1V10a1 1 0 0 1 1-1ZM5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"/></svg>Copy brief</button>
    </div>
  </div>
  <div class="result-name">
    <label for="title">Draft brief <svg class="glyph" aria-hidden="true" viewBox="0 0 24 24"><path d="m15 5 4 4M4 16l13-13a2 2 0 0 1 3 3L7 19l-5 2Z"/></svg></label>
    <input id="title" maxlength="120" aria-label="Project title" placeholder="Name your project">
    <p id="reviewNote"></p>
  </div>
  <div class="columns">
    <div class="context">
      <article class="original"><div class="context-label"><svg class="glyph" aria-hidden="true" viewBox="0 0 24 24"><path d="M21 5v11a2 2 0 0 1-2 2H9l-6 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2ZM7 8h10M7 12h6"/></svg>Original request</div><blockquote><pre dir="auto" id="original"></pre></blockquote><div class="reading" id="briefReading" hidden></div><div id="replyLog"></div><button id="editRequest"><svg class="glyph" aria-hidden="true" viewBox="0 0 24 24"><path d="m15 5 4 4M4 16l13-13a2 2 0 0 1 3 3L7 19l-5 2Z"/></svg>Edit request</button></article>
      <nav id="outline" aria-label="Brief sections"></nav>
      <div class="request-tools"><button class="tool-open" data-open-chat aria-haspopup="dialog"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 13v3a3 3 0 0 1-3 3H9l-6 3V7a3 3 0 0 1 3-3h6M7 10h5m-5 4h8M18 1l1.5 4L23 6.5 19.5 8 18 12l-1.5-4L13 6.5 16.5 5Z"/></svg>Project assistant</button><button class="tool-open" data-open-language aria-haspopup="dialog"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10"/><ellipse cx="12" cy="12" rx="4" ry="10"/><path d="M2 12h20"/></svg>Translate</button><button class="tool-open" id="downloadBrief"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2v13m-5-5 5 5 5-5M3 15v5a1 1 0 0 0 1 1h16a1 1 0 0 0 1-1v-5"/></svg>Freelancer PDF</button><button class="primary" id="save">Save brief</button></div>
    </div>
    <div><div id="groups"></div><details id="contactClient">
  <summary>
    <span class="contact-badge">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21 3 3 10l7 3 3 8 8-18Zm0 0L10 13"/></svg>
    </span>
    <span class="contact-heading">Contact client<span id="questionCount"></span></span>
    <span class="contact-toggle">Send to client <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></span>
  </summary>
  <div class="channels" role="group" aria-label="Send to client">
    <button id="emailQuestions" data-channel="email" aria-haspopup="dialog">
      <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="4" width="20" height="16" rx="3"/><path d="m3 6 9 7 9-7"/></svg>Email
    </button>
    <button data-channel="whatsapp" aria-haspopup="dialog">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3.8 17.2a9.7 9.7 0 1 1 3.5 3.3L2 22Z"/><path class="solid" d="M8.2 6.4c.8-.1 1 0 1.2.6l1 2.3c.2.5-.2.9-1 1.7.8 1.7 2 2.8 3.9 3.5l1-1.3c.3-.4.6-.4 1-.2l2.3 1.1c.5.2.4.9.1 1.6-.9 2.2-3.8 1.7-5.9.5-2.9-1.5-5.1-4.5-5.3-6.9-.1-1.3.9-2.8 1.7-2.9Z"/></svg>WhatsApp
    </button>
    <button data-channel="sms" aria-haspopup="dialog">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M22 11.2c0 5-4.2 8.7-10 8.7a13 13 0 0 1-4.2-.7L3 21l1.3-4.4A7.6 7.6 0 0 1 2 11.2c0-4.9 4.4-8.6 10-8.6s10 3.7 10 8.6Z"/><path d="M7.5 11.4h.1m4.4 0h.1m4.4 0h.1" stroke-width="2.5"/></svg>Messages
    </button>
    <button data-channel="linkedin" aria-haspopup="dialog">
      <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="2" width="20" height="20" rx="3"/><path d="M7 10v7m4-7v7m0-4a3 3 0 0 1 6 0v4M7 6.8v.1" stroke-width="2.2"/></svg>LinkedIn
    </button>
    <button data-channel="x" aria-haspopup="dialog">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 3h5.4L21 21h-5.4ZM20 3l-6.8 7.8m-2.4 2.7L4 21"/></svg>X
    </button>
    <button data-channel="telegram" aria-haspopup="dialog">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m2 10.6 20-8-4 19-7.7-6 7.1-8.2-9.8 6Z"/></svg>Telegram
    </button>
  </div>
</details>
</div>
  </div>
</div>
</section>
<dialog class="tool-modal" id="copyPanel" aria-labelledby="copyHeading"><div class="contact-top"><h2 id="copyHeading">Copy selected text</h2><button class="dismiss" aria-label="Close" id="copyClose">×</button></div><p>Use Ctrl+C or ⌘C to copy the selected text.</p><textarea id="copyText" rows="9" aria-label="Text to copy" readonly></textarea></dialog>
</main><div role="status" id="status"></div>
<dialog class="tool-modal" id="assistantPanel" aria-labelledby="assistantTitle">
  <div class="contact-top"><h2 id="assistantTitle"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 13v3a3 3 0 0 1-3 3H9l-6 3V7a3 3 0 0 1 3-3h6M7 10h5m-5 4h8M18 1l1.5 4L23 6.5 19.5 8 18 12l-1.5-4L13 6.5 16.5 5Z"/></svg> Project assistant</h2><button class="dismiss" data-close aria-label="Close project assistant">×</button></div>
  <p id="assistantMode"></p>
  <div id="chatLog" role="log" aria-label="Project conversation"></div>
  <div id="suggestions" hidden></div>
  <div id="chatEntry">
    <div class="quick-actions">
      <button id="gapCheck">Check gaps</button>
      <button id="generateQuestions">Suggest questions</button>
      <button id="showScope">Show confirmed scope</button>
    </div>
    <div class="input-mode">
      <label><input type="radio" name="chatType" value="ask" checked> Ask privately</label>
      <label><input type="radio" name="chatType" value="reply"> Add client reply</label>
    </div>
    <textarea id="chatText" rows="3" maxlength="4000" dir="auto" aria-label="Message to project assistant" placeholder="What should I clarify before building this?"></textarea>
    <div class="contact-top"><span id="chatHelp"></span><button class="primary" id="chatSend">Ask</button></div>
  </div>
  <p class="tool-status" id="chatStatus" role="status"></p>
</dialog>
<dialog class="tool-modal" id="languagePanel" aria-labelledby="languageTitle">
  <div class="contact-top"><h2 id="languageTitle"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10"/><ellipse cx="12" cy="12" rx="4" ry="10"/><path d="M2 12h20"/></svg> Translate</h2><button class="dismiss" data-close aria-label="Close translator">×</button></div>
  <p id="languageInfo"></p>
  <div class="language-grid">
    <label>From<select id="fromLanguage"></select></label>
    <label>Translate to<input list="languageList" id="targetLanguage" maxlength="60" placeholder="Language name"><datalist id="languageList"></datalist></label>
  </div>
  <p id="languageScope"></p>
  <button id="translateNow" class="primary">Translate</button> <button hidden id="cancelDownload">Cancel</button>
  <div id="translationResult" hidden>
    <div id="translationPreview"></div>
    <div class="quick-actions"><button id="copyTranslation">Copy translation</button><button id="applyTranslation" class="primary">Use translation</button></div>
  </div>
  <p id="translateStatus" role="status" class="tool-status"></p>
</dialog>
<div id="printBrief" hidden></div>
<dialog id="profilePanel" aria-labelledby="profileTitle">
  <div class="contact-top">
    <h2 id="profileTitle">Profile &amp; settings</h2>
    <button type="button" id="closeProfile" aria-label="Close profile settings" autofocus>×</button>
  </div>
  <div class="profile-identity">
    <span class="avatar" aria-hidden="true"><span class="initial"></span><img hidden alt=""></span>
    <div>
      <span id="profileEmail"></span>
      <div class="logo-controls">
        <button id="chooseLogo" type="button">Upload picture</button>
        <input id="logoFile" type="file" accept="image/png,image/jpeg,image/webp" hidden>
        <button id="removeLogo" type="button" hidden>Remove</button>
      </div>
    </div>
  </div>
  <p class="logo-hint">PNG, JPG or WebP up to 5 MB. Only visible in your workspace.</p>
  <div id="profileFeedback" role="status"></div>
</dialog>
<dialog id="mailDialog" aria-labelledby="mailTitle" aria-describedby="mailInfo">
  <div class="contact-top">
    <h2 id="mailTitle">Send to client</h2>
    <button id="closeMail" aria-label="Close">×</button>
  </div>
  <p id="mailInfo"></p>
  <div class="contact-fields">
    <label id="emailField">Client email<input id="address" type="email" placeholder="client@example.com" autocomplete="off" maxlength="254" required></label>
    <label id="phoneField" hidden>Phone with country code (optional)<input id="phone" type="tel" placeholder="+1 202 555 0100" autocomplete="off" maxlength="28"></label>
    <label id="handleField" hidden>Telegram username (optional)<input id="handle" placeholder="@username" autocomplete="off" maxlength="33"></label>
    <label id="formatField">Format<select id="format"><option value="text">Plain text</option><option value="pdf">PDF attachment</option></select></label>
  </div>
  <div class="contact-top">
    <strong id="choiceCount"></strong>
    <button id="toggleAll" class="text-action">Clear all</button>
  </div>
  <div id="questionList" role="group" aria-label="Questions to include"></div>
  <div class="custom-question">
    <input id="extraQuestion" type="text" placeholder="Add your own question…" maxlength="1000" aria-label="Add a question to the brief">
    <button id="addQuestion">+ Add</button>
  </div>
  <div id="mailError" role="status"></div>
  <textarea readonly hidden id="manualCopy" aria-label="Select and copy these questions"></textarea>
  <div class="contact-actions">
    <button id="copySelected">Copy text</button>
    <button id="prepare" class="primary">Open email draft</button>
    <button id="sendMail" class="primary" hidden>Send email</button>
  </div>
</dialog>
</body></html>
'''),
    'frontend/static/review.css': (('69f8ba98da25648d640d82bbb61201d3674c2fe0a72e0496b7e91d7ed0eac61c', 'daf0377f1a295bea74a93187df7f020a6a7d4d93f07710a0017af87878479fe2'), r'''/* Request and review workspace */
:root{
 --canvas:#09090c;--surface:#141417;--button:#1d1d22;--well:#101013;--muted:#b8b7c1;
 --dim:#a4a4b0;--edge:#303035;--control-edge:#3d3d44;--placeholder:#92929e;--accent:#ff596d;
 --yellow:#ffc365;--lavender:#b5a4ff;--blue:#77bdff;
 --primary-fill:linear-gradient(108deg,#f12040,#d80d2c);
}
:root[data-theme=light]{--yellow:#955500;--lavender:#6951cc;--blue:#175eb3}
body{position:relative;background:var(--canvas);isolation:isolate;-webkit-font-smoothing:antialiased}
body:has(#desk:not([hidden]) #composer:not([hidden])){background:radial-gradient(ellipse 44% 320px at 49% 310px,#a8182a21,transparent),var(--canvas)}
body:before{content:"";position:absolute;z-index:-2;inset:0 0 auto;height:min(100%,700px);pointer-events:none;
 background:radial-gradient(ellipse 20% 42% at -2% 49%,#ea0a2440,transparent),radial-gradient(ellipse 18% 46% at 101% 46%,#ed002b44,transparent)}
#waves{position:absolute;display:block;width:100%;top:58px;height:660px;fill:none;stroke:#f61938;stroke-width:1.05;pointer-events:none;z-index:-1;
 mask-image:linear-gradient(90deg,#000,transparent 32%,transparent 68%,#000)}
body:has(#desk:not([hidden]) #composer:not([hidden])) #waves{
 top:clamp(36px,calc(43dvh - 297px),180px);height:min(660px,85dvh);
 mask-image:linear-gradient(90deg,#000,#0009 20%,transparent 40%,transparent 60%,#0009 80%,#000)
}
body:has(#editor:not([hidden])) #waves,body:has(#editor:not([hidden])):before{display:none}
[data-theme=light] #waves,[data-theme=light] body:before{opacity:.45}
button{transition:background-color .16s,border-color .16s,box-shadow .16s,color .16s}
button.primary{background:var(--primary-fill);border-color:#ff4158;color:#fff;box-shadow:0 3px 14px #d5072126,inset 0 1px #ffffff20}
button.primary:hover{background:#f02140;box-shadow:0 4px 20px #db172844}
button:disabled{cursor:wait}
.glyph{display:inline-block;vertical-align:middle;width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.75;stroke-linejoin:round;stroke-linecap:round;flex:none}
#workspaceHeader{width:100%;max-width:none;margin:0;padding:8px max(4%,calc((100% - 1340px)/2));height:80px;flex-wrap:nowrap;gap:16px;border-color:var(--muted-line)}
#workspaceHeader .wordmark{width:190px;margin-left:-12px}
#workspaceHeader .theme-toggle{background:transparent;border:none;color:var(--muted);width:36px;height:36px}
#workspaceHeader .theme-toggle:hover{background:var(--button)}
#workspaceHeader #signIn,#workspaceHeader #savedToggle{background:var(--surface);border-color:var(--edge);height:39px;padding:0 17px;white-space:nowrap}
#workspaceHeader #signIn:hover,#workspaceHeader #savedToggle:hover{border-color:var(--brand)}
#workspaceHeader #signIn svg{width:16px}
#backDesk{position:absolute;top:20px;left:4%;gap:10px;display:flex;align-items:center;font-size:14px}
#desk{display:block;position:relative;padding:0 0 64px;max-width:1130px;margin:auto}
#library{position:absolute;top:4px;right:0;z-index:6;width:min(340px,100%);padding:20px;background:var(--surface);box-shadow:var(--shade);border:1px solid var(--control-edge);border-radius:16px}
#history{max-height:48vh;overflow:auto}
#library h3{margin:16px 0 10px}
/* The icons stay in the page flow, including when the request box is resized. */
#desk:has(#composer:not([hidden])){padding-bottom:0}
#composer{
 --header-height:80px;
 width:min(100%,860px);margin:auto;display:flex;flex-direction:column;
 min-height:calc(100vh - var(--header-height));
 min-height:calc(100dvh - var(--header-height));
 padding:32px 0 max(32px,env(safe-area-inset-bottom));
}
#composer button,#editor button{margin:0;display:inline-flex;align-items:center;justify-content:center;gap:8px}
.writer{
 --glass-shadow:0 22px 58px #0005,inset 0 1px 0 #ffffff1c,inset 0 -2px 6px #ffffff06;
 --placeholder:#c1bac3;
 position:relative;margin-top:auto;border-radius:25px;padding:23px 26px;
 border:1px solid #ffffff2e;
 background:
  linear-gradient(124deg,#ffffff1a 0%,#ffffff05 30%,transparent 46%,#ffffff08 92%),
  radial-gradient(ellipse 28% 43% at 0 48%,#ee183235,transparent),
  radial-gradient(ellipse 26% 40% at 100% 42%,#e9193630,transparent),
  linear-gradient(164deg,#2b27305e,#11101680);
 -webkit-backdrop-filter:blur(19px) saturate(160%);
 backdrop-filter:blur(19px) saturate(160%);
 box-shadow:var(--glass-shadow);
 transition:border-color .16s,box-shadow .16s
}
/* Reflected light follows the curved edge without covering the input or resizing handle. */
@supports (mask-composite:exclude) or (-webkit-mask-composite:xor){
 .writer::before{
  content:"";position:absolute;inset:-1px;pointer-events:none;border-radius:inherit;padding:1px;
  background:linear-gradient(128deg,#ffffff88,transparent 25%,#ffffff12 47%,#ff899d61 82%,#ffffff52);
  -webkit-mask:linear-gradient(#fff 0 0) content-box,linear-gradient(#fff 0 0);
  mask:linear-gradient(#fff 0 0) content-box,linear-gradient(#fff 0 0);
  -webkit-mask-composite:xor;mask-composite:exclude
 }
}
[data-theme=light] .writer{
 --placeholder:#605963;
 --glass-shadow:0 18px 55px #70193818,0 0 0 1px #6d42551a,inset 0 1px 0 #fff;
 background:linear-gradient(125deg,#ffffffc7,#ffffff54 42%,#ffffffa8),#ffffff29;
 border-color:#ffffffc9
}
.writer:focus-within{border-color:var(--brand);box-shadow:0 0 0 3px #ef16331c,var(--glass-shadow)}
.writer-head,.writer-head label,.writer-actions,.privacy,.result-bar,.main-actions,.context-label,#groups h3,.result-name label{display:flex;align-items:center;gap:10px}
.writer-head,.result-bar{justify-content:space-between}
.writer-head label{font-size:17px;font-weight:650;letter-spacing:-.02em;color:var(--ink)}
.writer-head label svg{color:var(--accent);width:20px;height:20px}
#paste{background:color-mix(in srgb,var(--ink) 5%,transparent);border-color:var(--muted-line);font-size:14px;color:var(--ink);padding:6px 12px;border-radius:10px}
#paste svg{width:15px;height:15px}
#paste:hover{border-color:var(--accent)}
#source{display:block;min-height:120px;height:clamp(142px,20vh,218px);padding:1px 0;border-radius:0;margin:19px 0 8px;outline:none;background:none;border:0;line-height:1.65;font-size:17px;resize:vertical}
#source[aria-invalid=true]::placeholder{color:var(--accent)}
.writer-actions{border-top:1px solid var(--muted-line);padding-top:17px}
#counter,.privacy{color:var(--muted);font-size:13px}
#counter{font-variant-numeric:tabular-nums}
#clearText{background:none;padding:5px 8px;border:0;color:var(--muted);font-size:13px}
#clearText:hover{color:var(--accent)}
#analyze{margin-left:auto!important;min-height:48px;padding:11px 23px;gap:11px!important;font-size:16px;letter-spacing:-.015em}
#analyze svg{width:20px;height:20px}
.privacy{position:relative;justify-content:center;gap:7px;margin-top:16px;text-align:center;text-wrap:balance}
.privacy svg{width:15px;height:15px}
.guest .member-tools,.guest #editor [data-open-chat],.guest #editor [data-open-language]{display:none!important}
.member-tools .request-tools{justify-content:center;margin:16px auto 0}
.member-tools button,#editor .request-tools button{font-size:13px;padding:7px 12px}
.example-dock{margin-top:auto;padding-top:clamp(32px,6vh,64px);text-align:center}
.try{font-size:14px;color:var(--muted);font-weight:520;letter-spacing:0;margin:0 0 12px}
.examples{display:flex;justify-content:center;align-items:center;gap:12px}
#composer .examples button{
 position:relative;display:inline-grid;place-items:center;width:44px;height:44px;padding:0;
 background:var(--surface);background:color-mix(in srgb,var(--ink) 5%,var(--canvas));
 border:1px solid var(--muted-line);border-radius:13px;color:var(--accent);
 box-shadow:inset 0 1px 0 #ffffff0c
}
#composer .examples button:is(:hover,:focus-visible){
 border-color:currentColor;background:color-mix(in srgb,currentColor 11%,var(--canvas))
}
.examples .glyph{width:20px;height:20px}
#composer #sample{color:var(--lavender)}
#composer #identity{color:#49c9ae}
[data-theme=light] #composer #identity{color:#0a7660}
.example-name{
 display:none;position:absolute;bottom:calc(100% + 5px);z-index:1;
 width:max-content;left:50%;transform:translateX(-50%);
 font-weight:550;font-size:13px;line-height:1.5;
 color:var(--ink);background:var(--surface);border:1px solid var(--edge);
 box-shadow:0 3px 16px #0002;border-radius:8px;padding:4px 10px;pointer-events:none
}
@media(hover:hover){.examples button:hover .example-name{display:block}}
.examples button:focus-visible .example-name{display:block}
.examples:has(button:focus-visible) button:not(:focus-visible) .example-name{display:none}
.example-dock:has(button:focus-visible) .try{opacity:0}
@media(hover:hover){.example-dock:has(button:hover) .try{opacity:0}}
#status{z-index:50}
#editor{font-size:15px}
.result-bar{position:sticky;top:0;z-index:4;padding:16px 0;border-bottom:1px solid var(--edge);background:var(--canvas)}
.result-bar button{font-size:14px;padding:9px 16px}
#newRequest,#editRequest,#editor .add{background:none;border:0;padding:7px 0;color:var(--muted);font-weight:540}
#newRequest:hover,#editRequest:hover,#editor .add:hover{color:var(--accent)}
.result-name{margin:25px 0}
.result-name label{color:var(--accent);font-size:13px;font-weight:650;letter-spacing:.04em;text-transform:uppercase;cursor:text}
.result-name svg{width:14px;height:14px}
#editor #title{font-size:clamp(26px,3vw,36px);font-weight:680;letter-spacing:-.04em;line-height:1.25;padding:2px 5px;margin:3px 0 5px -6px;width:100%;background:transparent;border:1px solid transparent;border-radius:8px}
#editor #title:hover{border-color:var(--control-edge)}
#reviewNote{font-size:14px;margin:0;color:var(--dim)}
#editor .columns{padding:0;display:grid;grid-template-columns:minmax(250px, .84fr) minmax(0,1.7fr);align-items:start;gap:24px}
.context{position:sticky;top:90px;max-height:calc(100dvh - 105px);overflow:auto;scrollbar-width:thin}
#editor article{border-radius:16px;padding:19px 21px}
#editor .original{position:static;max-height:36vh;margin-bottom:14px;background:var(--surface)}
.context-label{font-size:16px;color:var(--ink);font-weight:630;letter-spacing:-.015em}
.context-label svg{color:var(--accent)}
.original blockquote{padding-left:14px;border-left:2px solid var(--accent);margin:14px 0 8px;font-size:15px;line-height:1.62;color:var(--muted)}
#original{margin:0}
#original:before{content:"“"}
#original:after{content:"”"}
#editRequest{font-size:13px}
#editRequest svg{width:14px}
#outline{display:flex;flex-direction:column;gap:3px;margin-bottom:13px}
#editor #outline button{background:none;border:1px solid transparent;padding:8px 9px;font-size:14px;font-weight:540;color:var(--muted);gap:12px}
#editor #outline button:hover{border-color:var(--edge);background:var(--surface)}
#outline button span:last-child{margin-left:auto}
#editor .request-tools{gap:8px}
#editor .request-tools #save{margin:0}
.confirmed{--tag:var(--success)}
.unclear{--tag:var(--yellow)}
.missing{--tag:var(--accent)}
.proposed{--tag:var(--blue)}
.questions{--tag:var(--lavender)}
#outline svg,#groups h3 svg{color:var(--tag)}
#groups article{scroll-margin-top:90px;padding-bottom:12px}
#groups h3{margin:0 0 10px;letter-spacing:-.025em;font-size:19px;line-height:1.36}
#groups h3:focus{outline:none}
#groups h3 svg{width:21px;height:21px}
.total{display:inline-grid;place-items:center;color:var(--tag);font-size:12px;letter-spacing:0;border-radius:7px;min-width:24px;padding:3px 6px;background:color-mix(in srgb,var(--tag) 11%,transparent)}
.caption{font-size:14px;line-height:1.45;margin:8px 0 12px}
#groups .row{padding:10px 0;border-bottom:1px solid var(--edge);gap:6px}
#groups .row>button{font-size:20px;line-height:1;width:29px;height:30px;color:var(--dim);border:none;background:transparent;padding:0}
#groups .row>button:hover{background:var(--wash);color:var(--accent)}
#groups .row textarea{font-size:15px;line-height:1.5;resize:none;margin:0;display:block;min-height:30px;padding:3px 6px;border:1px solid transparent;field-sizing:content;overflow:hidden;background:none;border-radius:6px}
#groups .row textarea:hover{background:var(--well);border-color:var(--edge)}
#groups .row textarea:focus{background:var(--well);border-color:var(--focus);outline:none}
#groups .row .quote{color:var(--muted);font-size:14px;font-style:italic}
.evidence{position:relative;padding-left:15px;margin-top:3px}
.evidence:before{content:"“";position:absolute;top:3px;left:5px;color:var(--tag);font:24px Georgia,serif}
#groups .quote[aria-invalid=true]{border-color:var(--brand)}
.quote-error{display:none;color:var(--accent);font-size:13px}
.quote[aria-invalid=true]+.quote-error{display:block}
.dot{height:5px;width:5px;flex:none;display:block;margin:14px 0 0 3px;border-radius:50%;background:var(--tag)}
.number{font-size:14px;color:var(--tag);font-variant-numeric:tabular-nums;margin-top:5px}
#groups input[type=checkbox]{margin:6px 0 0;width:19px;height:19px;flex:none;cursor:pointer}
#groups .row:has(:checked) textarea:not(:focus){text-decoration:line-through;color:var(--dim)}
#editor .add{font-size:13px;margin-top:6px}
@media(max-width:850px){
 #workspaceHeader{height:69px;gap:10px}
 #composer{--header-height:69px}
 #workspaceHeader .wordmark{width:165px}
 .context{position:static;max-height:none;overflow:visible}
 #editor .columns{gap:3px}
 #outline{flex-direction:row;flex-wrap:wrap;gap:5px}
 #editor #outline button{border-color:var(--edge);font-size:13px;gap:6px}
 #editor .request-tools{display:flex}
 #editor .original{max-height:220px}
}
@media(max-width:650px){
 #workspaceHeader{height:63px;gap:6px}
 #composer{--header-height:63px;padding:24px 0 max(22px,env(safe-area-inset-bottom))}
 .example-dock{padding-top:28px}
 #workspaceHeader .wordmark{width:min(155px,40vw);margin-left:-7px}
 #workspaceHeader #signIn{height:36px;padding:0 12px}
 #workspaceHeader #savedToggle{background:transparent;border:0;padding:0 4px}
 #savedToggle span{display:none}
 #workspaceHeader #openProfile,#workspaceHeader .avatar{height:36px;width:36px}
 body:has(#desk:not([hidden]) #composer:not([hidden])) #waves{height:min(62dvh,500px);top:13dvh;opacity:.72}
 .member-tools .request-tools{display:flex;gap:6px}
 .member-tools button{min-height:40px}
 #manual{padding-inline:10px}
 .writer{padding:16px;border-radius:20px}
 .writer-head label{font-size:16px;gap:7px}
 #source{margin-top:13px;font-size:16px;height:145px}
 .writer-actions{padding-top:14px;gap:4px}
 #counter{font-size:12px}
 #clearText{padding:4px;font-size:12px}
 #analyze{font-size:14px;padding:8px 12px;min-height:43px;gap:6px!important}
 #analyze svg{width:17px}
 .privacy{font-size:12px;margin-top:13px}
 .result-name{margin:18px 0}
 .result-bar{gap:4px;padding:12px 0}
 .result-bar button{font-size:13px;padding:9px 11px;gap:4px!important}
 .result-bar svg{display:none}
 #newRequest{font-size:12px}
 .main-actions{gap:6px}
 #reviewNote{font-size:13px}
 #editor article{padding:16px 13px}
 #groups h3{font-size:17px;gap:8px}
 #groups .row textarea{font-size:16px}
 #groups .row .quote{font-size:14px}
 #groups article{scroll-margin-top:72px}
 #editor .request-tools button{min-height:38px}
}
@media(max-width:370px){
 .writer-actions{flex-wrap:wrap}
 .privacy span{max-width:214px}
 .privacy svg{align-self:flex-start;margin-top:2px}
 #source{height:136px}
 #analyze{padding-inline:9px}
 #analyze svg{display:none}
 .result-bar button{padding:8px 6px;font-size:12px}
 #newRequest{font-size:11px}
}
#workspaceHeader{isolation:isolate;background:var(--canvas)}
#reviewNote{line-height:1.6}
#groups .row:focus-within{scroll-margin-top:96px}
@media(max-height:820px) and (min-width:851px){
 #composer{padding-top:24px;padding-bottom:24px}
 #source{height:145px}
}
'''),
}

if __name__ == '__main__':
    try:
        install(project_root())
        print('Reload http://127.0.0.1:8000/ in the browser. On a Mac, use Command + Shift + R.')
    except (EOFError, KeyboardInterrupt):
        raise SystemExit('Cancelled.')
    except (OSError, RuntimeError, ValueError) as error:
        raise SystemExit('Update stopped: ' + str(error))
