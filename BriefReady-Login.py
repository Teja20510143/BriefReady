"""Update a BriefReady project to require sign-in. Python 3.8+, standard library only.

Stop the server and run python3 BriefReady-Login.py . from the project folder.
File fingerprints protect local edits. A new backup directory holds the original
files and a list of new files. No network calls, package changes, database edits,
or .env changes are made by this updater.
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
    previous, changes = {}, {}
    optional = {"BriefReady.html", "tools/build_standalone.py", "README.md", "backend/tests/test_app.py"}
    for relative, (known, source) in FILES.items():
        path = root / relative
        if path.is_symlink() or path.resolve() != path:
            raise SystemExit("Linked path detected. No changes made: " + relative)
        new = source.encode("utf-8")
        if path.is_file():
            old = path.read_bytes()
            normalized = old.replace(b"\r\n", b"\n")
            if normalized == new:
                continue
            if sha256(normalized).hexdigest() not in known:
                if relative in optional:
                    print("Kept independently edited optional file:", relative)
                    continue
                raise SystemExit(relative + " has separate edits. Nothing changed. Merge using the project ZIP.")
        elif not path.exists() and relative in optional:
            continue
        elif not path.exists() and not known and path.parent.is_dir():
            old = None
        else:
            raise SystemExit("Missing file or folder for " + relative + ". Nothing changed.")
        previous[relative], changes[relative] = old, new
    if not changes:
        print("Login-first is already installed in", root)
        return
    backup = Path(tempfile.mkdtemp(prefix="BriefReady-login-backup-", dir=str(root)))
    print("Backup folder:", backup)
    additions = []
    with tempfile.TemporaryDirectory(dir=str(root)) as temporary:
        prepared = Path(temporary)
        for rel, data in changes.items():
            staged = prepared / rel
            staged.parent.mkdir(parents=True, exist_ok=True)
            staged.write_bytes(data)
            if previous[rel] is None:
                additions.append(rel)
            else:
                saved = backup / rel
                saved.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(root / rel, saved)
                if saved.read_bytes() != previous[rel]:
                    raise RuntimeError("File changed before backup: " + rel)
                shutil.copymode(root / rel, staged)
        (backup / "new-files.txt").write_text("\n".join(additions) + "\n", encoding="utf-8")
        applied = []
        try:
            for rel in changes:
                dest = root / rel
                if dest.is_symlink() or dest.resolve() != dest:
                    raise RuntimeError("Path changed: " + rel)
                if previous[rel] is None:
                    if dest.exists():
                        raise RuntimeError("File already exists: " + rel)
                elif dest.read_bytes() != previous[rel]:
                    raise RuntimeError("File changed during update: " + rel)
                os.replace(prepared / rel, dest)
                applied.append(rel)
            for rel in changes:
                if (root / rel).read_bytes() != changes[rel]:
                    raise RuntimeError("Could not verify " + rel)
        except BaseException:
            for rel in reversed(applied):
                if previous[rel] is None:
                    (root / rel).unlink()
                else:
                    staged = prepared / rel
                    shutil.copy2(backup / rel, staged)
                    os.replace(staged, root / rel)
            raise
    print("Login-first update installed in", root)


# The project files below are text data, not programs executed by the updater.
FILES = {
    'frontend/login.html': ((), r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sign in · BriefReady</title><link rel="icon" type="image/svg+xml" href="/static/briefready-icon.svg"><link rel="stylesheet" href="/static/styles.css"><link rel="stylesheet" href="/static/review.css">
<link rel="stylesheet" href="/static/login.css">
<script defer src="/static/session.js"></script>
<script defer src="/static/profile.js"></script>
<script defer src="/static/login.js"></script>
</head>
<body class="login-page">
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
<main><section id="welcome" aria-labelledby="heading">
<button type="button" class="theme-toggle" aria-label="Switch to light mode"><svg class="sun" aria-hidden="true" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 1.4m0-14.2-1.4 1.4M6.3 17.7l-1.4 1.4"/></svg><svg class="moon" aria-hidden="true" viewBox="0 0 24 24"><path d="M21 13.1A9.1 9.1 0 0 1 10.9 3 9.1 9.1 0 1 0 21 13.1Z"/></svg></button>
<form id="auth" method="post">
  <img class="wordmark" src="/static/briefready.png" width="1600" height="533" alt="BriefReady">
<h1 id="heading">Welcome back</h1>
<label for="email">Email</label>
<div class="login-email">
  <svg aria-hidden="true" viewBox="0 0 24 24"><circle cx="12" cy="8" r="4"/><path d="M4.5 21v-1a7.5 6 0 0 1 15 0v1"/></svg>
  <input id="email" type="email" autocomplete="username" autocapitalize="none" spellcheck="false" required maxlength="254">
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
<p id="authMessage" role="alert"></p>
<button class="primary" id="submit" type="submit" disabled>Sign in</button>
<div id="providers" hidden></div>
<button type="button" id="switch" disabled>New here? <span>Create account</span></button>
<noscript>Turn on JavaScript to sign in to BriefReady.</noscript>
</form>
</section></main>
</body></html>
'''),
    'frontend/static/session.js': ((), r'''// Shared by the public account page and the signed-in workspace.
const $ = id => document.getElementById(id)

// The extension sends its selection in a fragment. Consume it only after sign-in.
if (location.hash.startsWith("#capture=")) {
  try {
    sessionStorage.setItem("pending", decodeURIComponent(location.hash.slice(9)).slice(0,12000))
  } catch { /* A malformed selection must never interrupt sign-in. */ }
  history.replaceState(null, "", location.pathname + location.search)
}

async function sessionRequest(path, options = {}) {
  let response
  try {
    response = await fetch(path, options)
  } catch {
    throw Error("Couldn’t reach BriefReady. Check the connection and try again.")
  }
  if (response.status === 401 && $("desk")) {
    window.dispatchEvent(new Event("sessionexpired"))
    throw Error("Please sign in again.")
  }
  return response
}

async function api(path, data, method) {
  const response = await sessionRequest("/api/" + path, {
    method: method || (data ? "POST" : "GET"),
    headers: {"Content-Type":"application/json", "X-BriefReady":"1"},
    body: JSON.stringify(data)
  })
  let result
  try { result = await response.json() }
  catch { throw Error("BriefReady couldn’t read the response. Try again.") }
  if (!response.ok) throw Error(typeof result.detail === "string" ? result.detail : "Check required fields, length limits and exact source quotes.")
  return result
}

function paintWaves(){
 const svg=$("waves")
 for(let i=0;i<38;i++){
  const p=document.createElementNS("http://www.w3.org/2000/svg","path")
  p.setAttribute("d","M-80 "+(126+8*i)+" C170 "+(520-10*i)+" 230 "+(42+13*i)+" 480 "+(395+i*5)+" S780 430 1020 "+(380+i*4)+" C1190 "+(215-3*i)+" 1310 "+(590-i*10)+" 1590 "+(94+7*i))
  p.setAttribute("opacity",String(.16+.46*Math.pow(Math.cos(i*.092),6)))
  svg.append(p)
 }
}
'''),
    'frontend/static/login.js': ((), r'''// This document contains no workspace. Reloading after sign-in asks FastAPI for the workspace.
let signup = false
const form = $("auth")
const submit = $("submit")
const changeMode = $("switch")
const message = $("authMessage")
setupProfile({})
paintWaves()

function showMessage(text) {
  message.textContent = text
}

const passwordField=$("password")
const eye=$("togglePassword")
function revealPassword(visible){
 passwordField.type=visible?"text":"password"
 eye.title=visible?"Hide password":"Show password"
 eye.setAttribute("aria-label",eye.title)
}
eye.onclick=()=>revealPassword(passwordField.type==="password")
document.addEventListener("visibilitychange",()=>{if(document.hidden)revealPassword(false)})

function checkPassword(){
 const value=passwordField.value
 const length=Array.from(value).length
 const checks=[
  ["lengthRule",length>=8&&length<=128,"Use 8–128 characters."],
  ["capitalRule",/^\p{Lu}/u.test(value),"Start with a capital letter."],
  ["numberRule",/\p{Nd}/u.test(value),"Include at least one number."],
  ["symbolRule",/[\p{P}\p{S}]/u.test(value),"Include a special character such as !, @ or #."]
 ]
 for(const [id,met] of checks)$(id).classList.toggle("met",met)
 const failed=checks.find(([id,met])=>!met&&(signup||id==="lengthRule"))
 passwordField.setCustomValidity(value&&failed?failed[2]:"")
}
passwordField.addEventListener("input",checkPassword)
passwordField.addEventListener("change",checkPassword)


function setMode(create) {
  signup = create
  showMessage("")
  revealPassword(false)
  $("passwordRules").hidden = !signup
  if (signup) passwordField.setAttribute("aria-describedby", "passwordRules")
  else passwordField.removeAttribute("aria-describedby")
  passwordField.autocomplete = signup ? "new-password" : "current-password"
  $("heading").textContent = signup ? "Create your account" : "Welcome back"
  submit.textContent = signup ? "Create account" : "Sign in"
  changeMode.replaceChildren(signup ? "Already registered? " : "New here? ")
  const action = document.createElement("span")
  action.textContent = signup ? "Sign in" : "Create account"
  changeMode.append(action)
  document.title = submit.textContent + " · BriefReady"
  checkPassword()
}

changeMode.onclick = () => setMode(!signup)
submit.disabled = changeMode.disabled = false
form.addEventListener("submit", async event => {
  event.preventDefault()
  if (submit.disabled) return
  checkPassword()
  if (!form.reportValidity()) return
  revealPassword(false)
  showMessage("")
  submit.disabled = changeMode.disabled = true
  submit.textContent = signup ? "Creating account…" : "Signing in…"
  try {
    await api(signup ? "signup" : "login", {
      email: $("email").value.trim(),
      password: passwordField.value
    })
    // A successful response still needs a usable session cookie.
    const user = await api("me")
    if (!user?.email) throw Error("Allow cookies for BriefReady, then sign in again.")
    passwordField.value = ""
    location.replace("/")
  } catch (error) {
    showMessage(error.message)
    submit.disabled = changeMode.disabled = false
    submit.textContent = signup ? "Create account" : "Sign in"
  }
})

const reason = new URLSearchParams(location.search).get("signin")
if (reason === "failed") showMessage("Provider sign-in failed. Try your original sign-in method.")
if (reason === "expired") showMessage("Your session ended. Sign in again to continue.")
api("me").then(user => {
  if (user?.email) { location.replace("/"); return }
  for (const provider of user?.providers || []) {
    if (!["google","github"].includes(provider)) continue
    const link = document.createElement("a")
    link.href = "/oauth/" + provider
    link.textContent = "Continue with " + (provider === "google" ? "Google" : "GitHub")
    $("providers").append(link)
    $("providers").hidden = false
  }
}).catch(error => { if (!message.textContent) showMessage(error.message) })
window.addEventListener("pageshow", event => { if (event.persisted) location.replace("/") })
'''),
    'frontend/static/login.css': ((), r'''/* A centered account form with the same red ribbons and glass edges as the editor. */
.login-page {
  background: radial-gradient(ellipse 42% 62% at 50% 45%, #8b14261c, transparent), var(--canvas);
}
.login-page::before {
  height: 100%;
  background: radial-gradient(ellipse 28% 38% at 0% 49%, #ee103039, transparent),
              radial-gradient(ellipse 27% 37% at 100% 48%, #ed002c3b, transparent);
}
.login-page #waves {
  top: 50%;
  transform: translateY(-50%);
  height: min(680px, 80vh);
  mask-image: linear-gradient(90deg,#000,#000b 20%,transparent 47%,transparent 53%,#000b 80%,#000);
}
#welcome {
  display: grid;
  padding: 76px 0 52px;
  min-height: 100vh;
  min-height: 100svh;
}
#welcome .theme-toggle {
  top: 24px;
  right: max(4vw, 18px);
  height: 40px;
  width: 40px;
  background: transparent;
  border-color: var(--muted-line);
}
#welcome .theme-toggle:hover {color: var(--ink); border-color: var(--accent)}
#auth {
  width: min(100%, 436px);
  padding: 28px clamp(22px, 4vw, 38px) 30px;
  border: 1px solid #ffffff26;
  border-radius: 26px;
  background: linear-gradient(140deg,#ffffff11,transparent 48%,#ffffff05), #151418c9;
  -webkit-backdrop-filter: blur(22px) saturate(140%);
  backdrop-filter: blur(22px) saturate(140%);
  box-shadow: 0 24px 85px #0005, inset 0 1px #ffffff17;
}
[data-theme=light] #auth {
  border-color: #fff;
  background: linear-gradient(140deg,#ffffffee,#ffffff94);
  box-shadow: 0 18px 64px #6c12331a, 0 0 0 1px #80203b15;
}
#auth .wordmark {width: min(208px, 72%); margin: 0 auto 19px}
#heading {font-size: clamp(1.625rem, 4vw, 1.875rem); line-height: 1.15; letter-spacing:-.035em; margin: 0 0 28px; font-weight: 680}
#auth label {font-size: .9rem; color: var(--ink); font-weight: 550}
#auth .login-email, #auth .password-field {margin: 7px 0 19px}
#auth input {
  margin: 0;
  height: 49px;
  border: 1px solid var(--control-edge);
  border-radius: 11px;
  background: color-mix(in srgb,var(--well) 75%,transparent);
  font-size: 1rem;
}
#auth input:focus {border-color: var(--brand); outline: 3px solid #ed224322; outline-offset: 0}
#auth #submit {height: 50px; border-radius: 11px; margin: 25px 0 0; font-size: 1rem}
#auth #switch {margin: 16px 0 -6px; padding: 10px 0; font-size: .9rem; font-weight: 450; color: var(--muted)}
#switch span {color: var(--accent); font-weight: 630}
#switch:hover span {text-decoration: underline; text-underline-offset: 3px}
#authMessage {font-size:.9rem; color:var(--accent); margin:14px 0; line-height:1.45}
#authMessage:empty {display:none}
#authMessage:not(:empty) + #submit {margin-top: 14px}
#providers {margin-top: 16px; display:flex; flex-wrap:wrap; gap: 10px}
#providers a {font-size:.9rem; padding:11px; margin:0; flex: 1 1 152px; font-weight:550}
@media(max-width:500px) {
  #welcome{padding:68px 0 24px}
  #welcome .theme-toggle{top:15px}
  #auth{border-radius:21px; padding:22px 22px 20px}
  #auth .wordmark{margin-bottom:14px}
  #heading{margin-bottom:23px}
  #auth #switch{margin-top:12px}
}
@media(max-height:670px) {
  #auth .wordmark{width:164px; margin-bottom:8px}
  #heading{font-size:1.5rem; margin-bottom:17px}
  #auth #submit{margin-top:16px}
  #auth .login-email,#auth .password-field{margin-bottom:12px}
}
'''),
    'frontend/static/review.css': (('69f8ba98da25648d640d82bbb61201d3674c2fe0a72e0496b7e91d7ed0eac61c', '79df5c8001a451044cfdb9d05723e39631b512bb3e6a17385dd1dd1f5a557d48', 'daf0377f1a295bea74a93187df7f020a6a7d4d93f07710a0017af87878479fe2'), r'''/* Request and review workspace */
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
#workspaceHeader #savedToggle{background:var(--surface);border-color:var(--edge);height:39px;padding:0 17px;white-space:nowrap}
#workspaceHeader #savedToggle:hover{border-color:var(--brand)}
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

#sessionError{margin:25vh auto 0;max-width:36rem;text-align:center;padding:20px}
#sessionError a{display:block;width:fit-content;margin:20px auto}
'''),
    'frontend/static/profile.js': (('97a619f4f0a43ed737c248a2ba9fb8a33754504513ac96443631aeac6ad87e9a',), r'''// The signed-out screen uses a device preference. Signed-in choices follow the account.
function setupProfile(user) {
  const root = document.documentElement
  const panel = $("profilePanel")
  const status = $("profileFeedback")
  const switches = document.querySelectorAll(".theme-toggle")
  const loginKey = "briefready:login-theme"
  let loginTheme = "dark"
  try {
    if (localStorage.getItem(loginKey) === "light") loginTheme = "light"
  } catch { /* Browser storage can be disabled. */ }

  function paint(theme) {
    root.dataset.theme = theme
    const title = theme === "dark" ? "Switch to light mode" : "Switch to dark mode"
    for (const button of switches) {
      button.title = title
      button.setAttribute("aria-label", title)
    }
  }
  function feedback(text) {
    if (panel.open) status.textContent = text
    else notify(text)
  }
  async function changeTheme(theme) {
    const previous = root.dataset.theme
    if (theme === previous) return
    paint(theme)
    if (!user.email) {
      try { localStorage.setItem(loginKey, theme) } catch { /* Keep the in-page choice. */ }
      return
    }
    switches.forEach(button => button.disabled = true)
    try {
      await api("profile/theme", {theme}, "PUT")
      status.textContent = ""
    } catch {
      paint(previous)
      feedback("Could not save the theme. Please try again.")
    } finally {
      switches.forEach(button => button.disabled = false)
    }
  }
  paint(user.theme || loginTheme)
  switches.forEach(button => {
    button.onclick = () => changeTheme(root.dataset.theme === "dark" ? "light" : "dark")
  })
  if (!user.email) return
  $("profileEmail").textContent = user.email
  const first = user.email.split("@")[0].match(/[\p{L}\p{N}]/u)
  const initial = first ? Array.from(first[0].toUpperCase())[0] : "?"
  $("openProfile").onclick = () => {
    status.textContent = ""
    panel.showModal()
  }
  $("closeProfile").onclick = () => panel.close()

  function renderAvatar(present) {
    $("chooseLogo").textContent = present ? "Change picture" : "Upload picture"
    $("removeLogo").hidden = !present
    const url = "/api/profile/logo?v=" + Date.now()
    for (const avatar of document.querySelectorAll(".avatar")) {
      const image = avatar.querySelector("img")
      const fallback = avatar.querySelector(".initial")
      fallback.textContent = initial
      fallback.hidden = false
      image.hidden = true
      image.onload = () => {
        if (image.getAttribute("src") !== url) return
        fallback.hidden = true
        image.hidden = false
      }
      if (present) image.src = url
      else image.removeAttribute("src")
    }
  }
  renderAvatar(user.has_logo)

  // Send only a fixed-size raster, without the original file, filename or metadata.
  async function logoPixels(file) {
    if (!["image/png","image/jpeg","image/webp"].includes(file.type) || file.size > 5*1024*1024) {
      throw Error("Choose a PNG, JPEG or WebP up to 5 MB.")
    }
    let image
    try { image = await createImageBitmap(file) }
    catch { throw Error("Could not read this image. Choose another file.") }
    try {
      const canvas = document.createElement("canvas")
      const size = 160
      canvas.width = canvas.height = size
      const ctx = canvas.getContext("2d")
      const scale = size / Math.max(image.width, image.height)
      const width = image.width * scale, height = image.height * scale
      ctx.imageSmoothingQuality = "high"
      ctx.drawImage(image, (size-width)/2, (size-height)/2, width, height)
      return ctx.getImageData(0,0,size,size).data
    } finally { image.close() }
  }
  async function changeLogo(file) {
    $("chooseLogo").disabled = $("removeLogo").disabled = true
    status.textContent = "Saving…"
    try {
      if (file) {
        const pixels = await logoPixels(file)
        const result = await sessionRequest("/api/profile/logo", {
          method:"PUT",
          headers:{"Content-Type":"application/octet-stream","X-BriefReady":"1"},
          body:pixels
        })
        if (!result.ok) throw Error("Could not save this picture. Check your session and retry.")
      } else {
        await api("profile/logo", {}, "DELETE")
      }
      renderAvatar(Boolean(file))
      feedback(file ? "Picture saved." : "Picture removed.")
    } catch (error) {
      feedback(error.message)
    } finally {
      $("chooseLogo").disabled = $("removeLogo").disabled = false
    }
  }
  $("chooseLogo").onclick = () => $("logoFile").click()
  $("logoFile").onchange = event => {
    const file = event.target.files[0]
    event.target.value = ""
    if (file) changeLogo(file)
  }
  $("removeLogo").onclick = () => {
    if (confirm("Remove your profile picture and show your initial?")) changeLogo(null)
  }
}
'''),
    'frontend/static/contact.js': (('3a31043344700a99ca3c103ca8a532d2b806c590f577aa0cc470f328e6b61be0',), r'''// Contact client only consumes the questions field. The source, notes and title stay private.
(() => {
  const dialog = $("mailDialog")
  const channels = {
    email: {name: "Email", action: "Open email draft"},
    whatsapp: {name: "WhatsApp", action: "Open WhatsApp",
      hint: "Enter a number or choose a chat in WhatsApp. The link includes the checked questions. Review the recipient before sending."},
    sms: {name: "Messages", action: "Copy & open Messages",
      hint: "Paste the copied questions into your client's conversation. Opening Messages requires a device with an SMS app."},
    linkedin: {name: "LinkedIn", action: "Copy & open LinkedIn",
      hint: "Choose your client in LinkedIn Messaging, paste the questions and review before sending."},
    x: {name: "X", action: "Copy & open X",
      hint: "Choose a private conversation on X, then paste the questions. This does not create a public post."},
    telegram: {name: "Telegram", action: "Open Telegram",
      hint: "A username opens a chat with the questions in the link. Leave it blank to copy the questions and choose a chat in Telegram Web."}
  }
  let channel, snapshot, busy = false
  let choices = []

  window.updateContactCount = () => {
    const count = draft.questions.filter(q => q.trim()).length
    $("questionCount").textContent = count ? count + (count === 1 ? " question" : " questions") + " · Review before sending" : "Choose a channel to add a question"
  }
  window.resetContact = () => {
    snapshot = undefined
    choices = []
    $("contactClient").open = true
  }

  function selected() {
    return choices.filter(item => item.checked).map(item => item.text)
  }
  function clearFeedback() {
    $("mailError").textContent = ""
    $("manualCopy").hidden = true
    $("manualCopy").value = ""
  }
  function updateControls() {
    const n = selected().length
    $("choiceCount").textContent = n + " of " + choices.length + " selected"
    $("toggleAll").textContent = n === choices.length ? "Clear all" : "Select all"
    $("toggleAll").hidden = !choices.length
    for (const id of ["copySelected","prepare","sendMail"]) $(id).disabled = busy || !n
    $("addQuestion").disabled = busy || draft.questions.length >= 40
    const pdf = channel === "email" && $("format").value === "pdf"
    $("prepare").textContent = pdf ? "Download PDF" :
      channel === "telegram" && !$("handle").value.trim() ? "Copy & open Telegram" : channels[channel].action
    $("emailField").hidden = channel !== "email" || (pdf && !me.mail)
    $("sendMail").hidden = channel !== "email" || !me.mail
    $("prepare").classList.toggle("primary", $("sendMail").hidden)
    if (channel === "email") {
      $("mailInfo").textContent = me.mail ? "Only checked questions are included. Confirm your recipient before sending." :
        (pdf ? "Download the questions and attach the PDF in your email app." : "Review and send the draft in your email app.") +
        " Direct email is not configured for account " + me.owner + "."
    }
  }
  function renderChoices() {
    const list = $("questionList")
    list.replaceChildren()
    if (!choices.length) node(list, "p", "Add a question below to get started.")
    for (const item of choices) {
      const label = node(list, "label")
      const check = node(label, "input")
      check.type = "checkbox"
      check.checked = item.checked
      node(label, "span", item.text)
      check.onchange = () => {
        item.checked = check.checked
        clearFeedback()
        updateControls()
      }
    }
    updateControls()
  }
  function openChannel(next) {
    channel = next
    const current = JSON.stringify(draft.questions)
    if (snapshot !== current) {
      choices = draft.questions.map(q => q.trim()).filter(Boolean).map(text => ({text,checked:true}))
      snapshot = current
    }
    $("mailTitle").textContent = "Send via " + channels[channel].name
    $("mailInfo").textContent = channels[channel].hint || ""
    $("formatField").hidden = channel !== "email"
    $("phoneField").hidden = !["whatsapp","sms"].includes(channel)
    $("handleField").hidden = channel !== "telegram"
    $("format").value = "text"
    clearFeedback()
    renderChoices()
    dialog.showModal()
    dialog.scrollTop = $("questionList").scrollTop = 0
    if (!choices.length) $("extraQuestion").focus()
  }
  document.querySelectorAll("#contactClient [data-channel]").forEach(btn => {
    btn.onclick = () => openChannel(btn.dataset.channel)
  })
  $("closeMail").onclick = () => dialog.close()
  dialog.oncancel = e => { if (busy) e.preventDefault() }
  dialog.onclose = () => {
    for (const key of ["address","phone","handle","extraQuestion"]) $(key).value = ""
    clearFeedback()
    $("questionList").replaceChildren()
  }
  $("toggleAll").onclick = () => {
    const mark = selected().length !== choices.length
    choices.forEach(item => item.checked = mark)
    clearFeedback()
    renderChoices()
  }
  $("addQuestion").onclick = () => {
    const field = $("extraQuestion")
    const text = field.value.trim()
    if (!text) { field.focus(); return }
    if (draft.questions.length >= 40) return notify("The brief already has 40 questions.")
    draft.questions.push(text)
    dirty = true
    choices.push({text,checked:true})
    snapshot = JSON.stringify(draft.questions)
    field.value = ""
    draw()
    clearFeedback()
    renderChoices()
    $("questionList").scrollTop = $("questionList").scrollHeight
    notify("Added to the brief. Save the brief to keep this question.")
  }
  $("extraQuestion").onkeydown = e => {
    if (e.key === "Enter" && !e.isComposing) { e.preventDefault(); $("addQuestion").click() }
  }
  for (const id of ["format","handle","phone","address"]) {
    $(id).oninput = () => { clearFeedback(); updateControls() }
  }

  function emailAddress() {
    const address = $("address")
    if (!address.reportValidity() || !/^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,63}$/.test(address.value))
      throw Error("Enter one valid email address.")
    return address.value
  }
  function phoneNumber() {
    const input = $("phone").value.trim()
    if (!input) return ""
    const number = input.replace(/[\s().-]/g,"")
    if (!/^\+?[1-9]\d{6,14}$/.test(number)) throw Error("Enter a phone number with country code or leave it blank.")
    return number.replace(/^\+/,"")
  }
  async function copyQuestions(text) {
    try {
      await navigator.clipboard.writeText(text)
    } catch {
      const field = $("manualCopy")
      field.value = text
      field.hidden = false
      field.select()
      throw Error("Clipboard unavailable. Copy the selected text manually.")
    }
  }
  async function downloadPDF(questions) {
    const res = await sessionRequest("/api/questions/pdf", {
      method:"POST",headers:{"Content-Type":"application/json","X-BriefReady":"1"},
      body: JSON.stringify({questions})
    })
    if (!res.ok) {
      const {detail} = await res.json()
      throw Error(typeof detail === "string" ? detail : "Unable to prepare this PDF.")
    }
    const a = document.createElement("a")
    a.download = "questions.pdf"
    a.href = URL.createObjectURL(await res.blob())
    a.click()
    setTimeout(() => URL.revokeObjectURL(a.href), 60000)
    notify("PDF download requested. No email was sent.")
  }

  // Use private inboxes only. Never route client questions to public sharing endpoints.
  function destination(text) {
    const encoded = encodeURIComponent(text)
    switch (channel) {
      case "whatsapp": {
        const base = "https://wa.me/" + phoneNumber()
        return {url:base+"?text="+encoded, fallback:base === "https://wa.me/" ? "https://web.whatsapp.com/" : base}
      }
      case "telegram": {
        const input = $("handle").value.trim()
        if (!input) return {fallback:"https://web.telegram.org/"}
        const handle = input.replace(/^@/,"")
        if (!/^[a-zA-Z][a-zA-Z0-9_]{0,31}$/.test(handle)) throw Error("Enter a Telegram username, without a URL.")
        const base = "https://t.me/"+handle
        return {url:base+"?text="+encoded,fallback:base}
      }
      case "sms": {
        const number = phoneNumber()
        return {fallback:"sms:"+(number ? "+"+number : "")}
      }
      case "linkedin": return {fallback:"https://www.linkedin.com/messaging/"}
      case "x": return {fallback:"https://x.com/messages"}
      case "email": {
        const base = "mailto:"+encodeURIComponent(emailAddress()).replace("%40","@")+"?subject=Project%20clarification%20questions"
        return {url:base+"&body="+encodeURIComponent(text.replace(/\r?\n/g,"\r\n")),fallback:base}
      }
    }
  }
  async function prepare(questions) {
    if (channel === "email" && $("format").value === "pdf") return downloadPDF(questions)
    const text = questions.join("\n")
    const {url,fallback} = destination(text)
    const paste = !url || url.length > 1900
    if (paste) await copyQuestions(text)
    const target = paste ? fallback : url
    if (target.startsWith("https://")) window.open(target,"_blank","noopener,noreferrer")
    else {
      const link = document.createElement("a")
      link.href = target
      link.rel = "noreferrer"
      document.body.append(link)
      link.click()
      link.remove()
    }
    notify(paste ? "Questions copied. Paste them into the private conversation and confirm the recipient." :
      "Review the draft in your app. If it did not open, use Copy text.")
  }
  async function send(questions) {
    const to = emailAddress(), format = $("format").value
    if (!confirm("Send "+questions.length+" selected question(s) as "+format.toUpperCase()+" to "+to+"?")) return
    await api("questions/send",{recipient:to,format,questions})
    dialog.close()
    notify("Accepted by your outgoing mail server.")
  }
  for (const [id,action] of Object.entries({
    prepare, sendMail:send, copySelected:async questions => {
      await copyQuestions(questions.join("\n"))
      notify("Selected questions copied.")
    }
  })) {
    $(id).onclick = async () => {
      if (busy) return
      const questions = selected()
      if (!questions.length) return notify("Select a question first.")
      if ($("extraQuestion").value.trim()) return notify("Add your typed question or clear it before continuing.")
      clearFeedback()
      busy = true
      $("closeMail").disabled = true
      updateControls()
      try { await action(questions) }
      catch (error) { notify(error.message) }
      finally {
        busy = false
        $("closeMail").disabled = false
        updateControls()
      }
    }
  }
})()

'''),
    'frontend/static/project-tools.js': (('99d004f9073352a302c5c50b06d6965d57eec389807a0bca542e648d3c20c7ad',), r'''// Only the open project is sent to the assistant. A private chat is never evidence.
const chatPanel=$("assistantPanel"), languagePanel=$("languagePanel")
let turns=[],pendingReview=null, translated=null, toolBusy=false, translationController=null
const inEditor=()=>!$("editor").hidden
const emptyDraft=()=>Object.fromEntries(Object.keys(labels).map(key=>[key,[]]))
function workingBrief(){
  if(inEditor())return payload()
  const text=$("source").value
  if(!text.trim())throw Error("Paste the client's message first.")
  return {title:reviewRequest(text).title,
          source:text,replies:[],draft:emptyDraft(),translation}
}
function clearProjectTools(){
  replies=[];translation=null;turns=[];pendingReview=null;translated=null
  $("chatLog").replaceChildren()
  $("chatText").value=""
  document.querySelector('[name="chatType"][value="ask"]').checked=true
  $("chatStatus").textContent=""
  $("sourceReading").hidden=$("briefReading").hidden=true
  $("replyLog").replaceChildren()
  $("translationPreview").replaceChildren()
  $("suggestions").replaceChildren()
  $("suggestions").hidden=true
  $("chatEntry").hidden=false
}
function showSources(){
  for(const key of ["sourceReading","briefReading"]){
    const box=$(key)
    box.replaceChildren();box.hidden=!translation
    if(translation){
      node(box,"strong","Translation · "+translation.language)
      node(box,"pre",translation.text).dir="auto"
    }
  }
  $("replyLog").replaceChildren()
  replies.forEach((text,index)=>{
    node($("replyLog"),"strong","Client reply "+(index+1))
    node($("replyLog"),"pre",text).dir="auto"
  })
}
function highlightEvidence(quote){
  const entries=[source,...replies]
  const index=quote?entries.findIndex(text=>text.includes(quote)):-1
  const nodes=[$("original"),...$("replyLog").querySelectorAll("pre")]
  nodes.forEach((el,i)=>el.textContent=entries[i])
  if(index<0)return notify("Quote not found in the request or replies.")
  const el=nodes[index],text=entries[index],start=text.indexOf(quote)
  el.textContent=text.slice(0,start)
  const mark=node(el,"mark",quote)
  el.append(text.slice(start+quote.length))
  const box=el.closest(".original")
  if(box.scrollHeight>box.clientHeight)box.scrollTop+=mark.getBoundingClientRect().top-box.getBoundingClientRect().top-48
}
for(const modal of [chatPanel,languagePanel]){
  modal.querySelector("[data-close]").onclick=()=>modal.close()
  modal.oncancel=e=>{if(toolBusy){e.preventDefault();translationController?.abort()}}
}
function lockTool(panel,locked){
  toolBusy=locked
  for(const el of panel.querySelectorAll("button,select,input,textarea"))el.disabled=locked
  panel.setAttribute("aria-busy",String(locked))
}
function say(role,text,remember=true){
  const line=node($("chatLog"),"div")
  line.className="turn "+role
  node(line,"strong",role==="assistant"?"Assistant":role==="reply"?"Client reply for review":"You")
  node(line,"div",text).dir="auto"
  if(remember)turns.push({role,text:text.slice(0,4000)})
  while($("chatLog").children.length>20)$("chatLog").firstChild.remove()
  turns=turns.slice(-6)
  $("chatLog").scrollTop=$("chatLog").scrollHeight
}
function setChatType(){
  const reply=document.querySelector('[name="chatType"]:checked').value==="reply"
  $("chatSend").textContent=reply?"Review reply":"Ask"
  $("chatText").placeholder=reply?"Paste the client's exact response…":"What should I clarify before building this?"
  $("chatHelp").textContent=reply?"After review, this becomes part of the source record.":"Private chat stays out of client messages."
}
document.querySelectorAll('[name="chatType"]').forEach(input=>input.onchange=setChatType)
for(const btn of document.querySelectorAll("[data-open-chat]"))btn.onclick=()=>{
  if(!inEditor()&&!$("source").value.trim()){
    $("source").focus()
    return notify("Paste a client request or choose an example to start.")
  }
  $("assistantMode").textContent=me.live?
    "Gemini receives this brief, client replies and recent conversation. Remove sensitive details first.":
    "Local checks · English keyword rules. Configure Gemini in .env for AI conversations."
  if(!$("chatLog").childElementCount)
    say("assistant","I can review the request for gaps, suggest questions or check a new client reply. You choose what goes into the brief.",false)
  setChatType()
  chatPanel.showModal()
  if(!pendingReview)$("chatText").focus()
}
function keyOf(item){
  return (typeof item==="string"?item:item.title||item.note+"\n"+item.quote).toLowerCase().trim()
}
function description(item){
  return typeof item==="string"?item:item.title||(item.note===item.quote?item.quote:item.note+" — “"+item.quote+"”")
}
function choiceBlock(title,items,checked){
  if(!items.length)return
  const box=$("suggestions")
  node(box,"strong",title)
  for(const change of items){
    const label=node(box,"label")
    change.check=node(label,"input")
    change.check.type="checkbox";change.check.checked=checked
    node(label,"span",description(change.item)).dir="auto"
  }
}
function dropReview(){
  pendingReview=null
  $("suggestions").replaceChildren()
  $("suggestions").hidden=true
  $("chatEntry").hidden=false
  $("chatStatus").textContent=""
}
function propose(base,result){
  const changes=[]
  const additions=result.review||{questions:result.questions}
  for(const [key,items] of Object.entries(additions)){
    const old=base.draft[key]
    const known=new Set(old.map(keyOf))
    for(const item of items){
      if(known.has(keyOf(item)))continue
      known.add(keyOf(item))
      changes.push({key,item,add:true})
    }
    if(result.reply&&["missing","questions","unclear"].includes(key)){
      const updated=new Set(items.map(keyOf))
      for(const item of old)if(!updated.has(keyOf(item)))changes.push({key,item,add:false})
    }
  }
  if(!changes.length&&!result.reply){
    if(result.review)say("assistant","No new items were flagged. This does not establish that the scope is complete.",false)
    return
  }
  pendingReview={base,changes,reply:result.reply}
  const box=$("suggestions")
  box.hidden=false;$("chatEntry").hidden=true;box.replaceChildren()
  node(box,"h3",result.reply?"Review the client update":"Review additions")
  if(result.reply)node(box,"p","Applying appends the reply as evidence. Check any removals yourself. Once saved, replies cannot be edited.")
  for(const key of Object.keys(labels)){
    choiceBlock("Add · "+labels[key],changes.filter(c=>c.key===key&&c.add),true)
  }
  choiceBlock("Remove only if answered or superseded",changes.filter(c=>!c.add),false)
  const actions=node(box,"div");actions.className="review-actions"
  node(actions,"button","Discard").onclick=dropReview
  const apply=node(actions,"button","Apply to brief");apply.className="primary"
  apply.onclick=applyReview
  box.scrollTop=0
}
function applyReview(){
  const {base,changes,reply}=pendingReview
  if(!reply&&!changes.some(c=>c.check.checked))return dropReview()
  const updated=structuredClone(base)
  for(const c of changes.filter(c=>!c.add&&c.check.checked))
    updated.draft[c.key]=updated.draft[c.key].filter(item=>keyOf(item)!==keyOf(c.item))
  for(const c of changes.filter(c=>c.add&&c.check.checked))updated.draft[c.key].push(c.item)
  if(Object.values(updated.draft).some(items=>items.length>40)){
    $("chatStatus").textContent="Choose fewer items. Each section holds up to 40."
    return
  }
  if(reply)updated.replies.push(reply)
  const wasEditing=inEditor()
  const session=turns
  dropReview();chatPanel.close()
  if(wasEditing){
    draft=updated.draft;replies=updated.replies
    showSources();draw();resetContact()
  }else{
    openBrief(updated)
    turns=session
    for(const t of turns)say(t.role,t.text,false)
  }
  changed()
  say("assistant","The working brief is updated. Save the brief to keep your changes.",false)
  notify("Updated the working brief. Save to keep your changes.")
}
async function askProject(mode,message){
  if(toolBusy||pendingReview)return
  const info=$("chatStatus")
  if(mode!=="review"&&!message.trim()){info.textContent="Enter your message first.";return}
  lockTool(chatPanel,true);info.textContent="Reviewing the project…"
  try{
    const base=workingBrief()
    const result=await api("assistant",{brief:base,mode,message,history:turns})
    say(mode==="reply"?"reply":"user",message||"Check for missing details.",mode==="ask")
    if(mode==="ask"){
      const answer=[result.answer,...result.questions.map(q=>"• "+q)].join("\n")
      say("assistant",answer)
    }else{
      const d=result.review
      say("assistant","Open decisions: "+d.missing.length+" · Unclear phrases: "+d.unclear.length+" · Questions: "+d.questions.length+"\nReview the evidence before applying changes.",false)
    }
    if($("chatText").value===message)$("chatText").value=""
    info.textContent=""
    propose(base,result)
  }catch(err){info.textContent=err.message}
  finally{lockTool(chatPanel,false)}
}
$("gapCheck").onclick=()=>askProject("review","")
$("generateQuestions").onclick=()=>askProject("ask","What questions should I ask the client about this project?")
$("showScope").onclick=()=>askProject("ask","What scope has the client explicitly confirmed?")
$("chatSend").onclick=()=>askProject(document.querySelector('[name="chatType"]:checked').value,$("chatText").value)
$("chatText").onkeydown=e=>{
  if(e.key==="Enter"&&(e.ctrlKey||e.metaKey)&&!e.isComposing){e.preventDefault();$("chatSend").click()}
}

chatPanel.addEventListener("close",()=>{if(pendingReview)dropReview()})

// Translate a separate reading copy. Evidence and the request never change.
const languages={en:"English",te:"Telugu",hi:"Hindi",ta:"Tamil",kn:"Kannada",ml:"Malayalam",mr:"Marathi",
  bn:"Bengali",gu:"Gujarati",pa:"Punjabi",ur:"Urdu",or:"Odia",ne:"Nepali",ar:"Arabic",fr:"French",es:"Spanish",
  de:"German",pt:"Portuguese",it:"Italian",nl:"Dutch",id:"Indonesian",ja:"Japanese",ko:"Korean",zh:"Chinese",
  ru:"Russian",uk:"Ukrainian",tr:"Turkish",th:"Thai",vi:"Vietnamese",pl:"Polish",he:"Hebrew",fa:"Persian",
  ms:"Malay",sw:"Swahili",cs:"Czech",el:"Greek",sv:"Swedish",da:"Danish",ro:"Romanian",fi:"Finnish"}
function languageCode(name){
  return Object.keys(languages).find(key=>languages[key].toLowerCase()===name.toLowerCase())||name
}
function hideTranslation(){
  translated=null
  $("translationResult").hidden=true
  $("translationPreview").replaceChildren()
  $("translateStatus").textContent=""
}
function languageKey(){return "briefready:language:"+me.owner}
for(const btn of document.querySelectorAll("[data-open-language]"))btn.onclick=()=>{
  try{
    workingBrief()
    hideTranslation()
    $("fromLanguage").replaceChildren()
    $("languageList").replaceChildren()
    if(me.live)node($("fromLanguage"),"option","Detect automatically").value="auto"
    for(const [key,name] of Object.entries(languages)){
      node($("fromLanguage"),"option",name).value=key
      node($("languageList"),"option").value=name
    }
    $("fromLanguage").disabled=me.live
    let target=languages[navigator.language.split("-")[0]]||"English"
    try{target=localStorage.getItem(languageKey())||target}catch{}
    $("targetLanguage").value=!me.live&&target==="English"?"":target
    $("languageInfo").textContent=me.live?
      "Gemini detects the source language. Enter any target language. The selected text is sent to Google.":
      "Browser translation · Choose both languages. Supported pairs depend on the browser and may need a language download. Configure Gemini for automatic detection."
    $("languageScope").textContent=inEditor()?
      "Preview the request, title, notes, checklist and questions. Applying replaces editable text. The source, client replies and evidence quotes stay in the original language.":
      "The translation appears below the request. The original remains the source for analysis."
    $("applyTranslation").textContent=inEditor()?"Apply translated text":"Show below request"
    languagePanel.showModal()
  }catch(e){notify(e.message)}
}
$("targetLanguage").oninput=$("fromLanguage").onchange=hideTranslation
function translationParts(brief){
  const entries=[{label:"Client request",text:brief.source}]
  if(!inEditor())return entries
  entries.push({label:"Project title",text:brief.title,set:value=>brief.title=value,limit:120})
  for(const [key,items] of Object.entries(brief.draft)){
    items.forEach((item,i)=>{
      const field=typeof item==="string"?null:key==="proposed"?"title":"note"
      entries.push({label:labels[key],text:field?item[field]:item,limit:1000,
        set:value=>{if(field)item[field]=value;else items[i]=value}})
    })
  }
  return entries
}
async function browserTranslate(texts,language){
  const targetLanguage=languageCode(language),sourceLanguage=$("fromLanguage").value
  if(targetLanguage===sourceLanguage)throw Error("Choose a different target language.")
  if(!window.Translator)throw Error("Browser translation unavailable. Use a supported Chrome desktop installation or configure Gemini in .env.")
  let engine
  const controller=new AbortController()
  translationController=controller
  const stop=$("cancelDownload")
  stop.hidden=false;stop.disabled=false
  stop.onclick=()=>controller.abort()
  const timeout=setTimeout(()=>controller.abort(),90000)
  const {signal}=controller
  try{
    $("translateStatus").textContent="Preparing the browser language pack. Allow any download prompt."
    engine=await window.Translator.create({sourceLanguage,targetLanguage,signal,monitor(m){
      m.addEventListener("downloadprogress",e=>$("translateStatus").textContent="Downloading language pack · "+Math.round(e.loaded*100)+"%")
    }})
    const parts=[]
    for(const text of texts){
      $("translateStatus").textContent="Translating "+(parts.length+1)+" of "+texts.length+"…"
      parts.push(await engine.translate(text,{signal}))
    }
    return parts
  }catch{
    if(signal.aborted)throw Error("Translation cancelled or timed out. Your text is unchanged.")
    throw Error("This browser could not translate this pair. Try another pair or configure Gemini.")
  }finally{
    clearTimeout(timeout);engine?.destroy();stop.hidden=true;translationController=null
  }
}
$("translateNow").onclick=async()=>{
  if(toolBusy)return
  hideTranslation()
  lockTool(languagePanel,true)
  const status=$("translateStatus")
  status.textContent="Translating…"
  try{
    const language=$("targetLanguage").value.trim()
    if(!/^[\p{L}\p{M} .()\-]{2,60}$/u.test(language))throw Error("Enter the target language name.")
    const next=structuredClone(workingBrief())
    const parts=translationParts(next), texts=parts.map(p=>p.text)
    if(texts.some(text=>!text.trim()))throw Error("Complete or remove empty fields first.")
    const results=me.live?(await api("translate",{language,texts})).texts:await browserTranslate(texts,language)
    if(results.length!==parts.length||results.some((v,i)=>!v.trim()||v.length>(parts[i].limit||30000)))
      throw Error("Incomplete or oversized translation. The brief is unchanged.")
    next.translation={language,text:results[0]}
    const preview=$("translationPreview")
    let last=""
    parts.forEach((part,i)=>{
      if(part.label!==last)node(preview,"strong",part.label)
      last=part.label
      node(preview,"p",results[i]).dir="auto"
      if(i)part.set(results[i])
    })
    translated={next,text:results.join("\n\n")}
    $("translationResult").hidden=false
    status.textContent="Check the translation before using it."
    try{localStorage.setItem(languageKey(),language)}catch{}
  }catch(e){status.textContent=e.message}
  finally{lockTool(languagePanel,false);$("fromLanguage").disabled=me.live}
}
$("copyTranslation").onclick=async()=>{
  try{await navigator.clipboard.writeText(translated.text);$("translateStatus").textContent="Translation copied."}
  catch{$("translateStatus").textContent="Select the text and copy it manually."}
}
$("applyTranslation").onclick=()=>{
  if(!translated)return
  const next=translated.next
  translation=next.translation
  if(inEditor()){
    draft=next.draft;$("title").value=next.title
    resetContact();draw()
  }
  showSources();dirty=true;languagePanel.close()
  notify(inEditor()?"Working translation applied. Save to keep it.":"Translation shown below the original.")
}
languagePanel.addEventListener("close",hideTranslation)

// A print view preserves scripts that the embedded PDF font cannot display.
function printHandoff(data){
  const page=$("printBrief")
  page.replaceChildren()
  node(page,"strong","BriefReady   /   Freelancer copy   /   Private")
  node(page,"h1",data.title).dir="auto"
  for(const [key,items] of Object.entries(data.draft)){
    node(page,"h2",labels[key])
    if(!items.length)node(page,"p","No items recorded.")
    for(const item of items){
      const line=node(page,"div")
      node(line,"p",item.title?(item.done?"[x] ":"[ ] ")+item.title:item.note||item).dir="auto"
      if(item.quote)node(line,"blockquote",item.quote).dir="auto"
    }
  }
  node(page,"h2","Suggested next steps")
  node(page,"p","Resolve open decisions, agree on tests for confirmed requirements and review the completed work with the client.")
  node(page,"h2","Original client request")
  node(page,"pre",data.source).dir="auto"
  if(data.translation){
    node(page,"h2","Translation · "+data.translation.language)
    node(page,"pre",data.translation.text).dir="auto"
  }
  data.replies.forEach((text,i)=>{
    node(page,"h2","Client reply "+(i+1));node(page,"pre",text).dir="auto"
  })
  document.body.classList.add("printing-brief")
  try{window.print()}finally{document.body.classList.remove("printing-brief");page.replaceChildren()}
}
bind("downloadBrief",async()=>{
  const data=payload()
  const res=await sessionRequest("/api/briefs/pdf",{method:"POST",headers:{"Content-Type":"application/json","X-BriefReady":"1"},body:JSON.stringify(data)})
  if(!res.ok){
    const detail=(await res.json()).detail
    if(detail==="browser_print"){
      if(confirm("This text needs system fonts. Choose Save as PDF in the print dialog to export your brief."))printHandoff(data)
      return
    }
    throw Error(typeof detail==="string"?detail:"Complete the brief fields before exporting.")
  }
  const a=document.createElement("a")
  a.download="freelancer-brief.pdf";a.href=URL.createObjectURL(await res.blob());a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),60000)
})
'''),
    'frontend/static/app.js': (('245659c1af7e662a050053e8f3a81dcec6f780504a80e0b40a75dbf81ba8ef46',), r'''const labels={confirmed:"Confirmed requirements",unclear:"Unclear wording",missing:"Missing decisions",proposed:"Deliverables checklist",questions:"Client questions"}
let replies=[],translation=null
let me,id=null,draft,source,dirty=false,timer
function notify(t){if($("mailDialog").open){$("mailError").textContent=t;return}$("status").textContent=t;clearTimeout(timer);timer=setTimeout(()=>$("status").textContent="",6500)}
function bind(key,fn,event="click"){
 $(key)["on"+event]=async e=>{
 e.preventDefault()
 const el=$(key)
 el.disabled=true
 try{await fn()}catch(err){notify(err.message)}finally{el.disabled=false}
 }
}
function node(parent,tag,text){
 const n=document.createElement(tag)
 if(text)n.textContent=text
 parent.append(n)
 return n
}
function discard(){return !dirty||confirm("Discard unsaved changes?")}
window.onbeforeunload=e=>{if(dirty){e.preventDefault();e.returnValue=true}}
let leaving = false
function leaveWorkspace(expired) {
 if (leaving) return
 leaving = true
 // Preserve unfinished work for this tab and this same account on timeout.
 if (expired && me?.owner && dirty) {
   try {
     const work = inEditor() ? {title:$("title").value,source,draft,replies,translation} : {source:$("source").value}
     sessionStorage.setItem("reviewPending",JSON.stringify({owner:me.owner,work}))
   } catch { /* Signing out must still work without browser storage. */ }
 }
 dirty = false
 document.body.hidden = true
 location.replace(expired ? "/?signin=expired" : "/")
}
window.addEventListener("sessionexpired", () => leaveWorkspace(true))
window.addEventListener("pageshow", event => { if (event.persisted) leaveWorkspace(false) })
bind("logout",async()=>{
 if(!discard())return
 await api("logout",{})
 try {
   sessionStorage.removeItem("reviewPending")
   sessionStorage.removeItem("pending")
 } catch {}
 leaveWorkspace(false)
})
let edited=false
const quick="Build a modern website quickly."
const examples={
 quick,
 sample:"We need a simple booking app for our yoga studio. Clients should be able to browse classes, book a spot and cancel a reservation. It should work on iOS and Android. Maybe add online payments later. We'd love to launch soon.",
 identity:"We’re opening a coffee shop and need a fresh new logo. It will go on takeaway cups, signs and our social media. We like dark green and cream. Maybe a matching menu design too. Our budget is $800."
}
const sectionInfo={
  confirmed:["Confirmed","check","No explicit requirements identified. Add only what the client said."],
  unclear:["Unclear","unclear","No ambiguous phrases flagged. Review the source for anything missed."],
  missing:["Missing","missing","No open decisions flagged. Check the scope before starting."],
  proposed:["Deliverables","list","Add a proposed deliverable for client review."],
  questions:["Questions","chat","Add a question to clarify the scope."]
}
const icons={"check":"<svg class=\"glyph\" aria-hidden=\"true\" viewBox=\"0 0 24 24\"><path d=\"M21 12a9 9 0 1 1-9-9 9 9 0 0 1 9 9Zm-13 0 3 3 5-6\"/></svg>","unclear":"<svg class=\"glyph\" aria-hidden=\"true\" viewBox=\"0 0 24 24\"><path d=\"m3 19 8-15a1 1 0 0 1 2 0l8 15a1 1 0 0 1-1 2H4a1 1 0 0 1-1-2ZM12 10v4m0 3v.1\"/></svg>","missing":"<svg class=\"glyph\" aria-hidden=\"true\" viewBox=\"0 0 24 24\"><path d=\"M12 3a9 9 0 1 0 9 9M12 3h.1M16 4h.1M19 7h.1M21 11h.1M9 12h6\"/></svg>","list":"<svg class=\"glyph\" aria-hidden=\"true\" viewBox=\"0 0 24 24\"><path d=\"m2 6 2 2 4-5m-6 14 2 2 4-5m4-8h10m-10 11h10\"/></svg>","chat":"<svg class=\"glyph\" aria-hidden=\"true\" viewBox=\"0 0 24 24\"><path d=\"M21 5v11a2 2 0 0 1-2 2H9l-6 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2ZM7 8h10M7 12h6\"/></svg>"}
function library(show) {
 $("library").hidden=!show
 $("savedToggle").setAttribute("aria-expanded",String(show))
}
bind("savedToggle",()=>library($("library").hidden))
document.addEventListener("keydown",e=>{
 if(e.key==="Escape")library(false)
 if((e.ctrlKey||e.metaKey)&&e.key==="Enter"&&e.target===$("source")){
  e.preventDefault();$("analyze").click()
 }
})
document.addEventListener("click",e=>{
 if(!e.target.closest("#savedToggle,#library"))library(false)
})
function setSource(text){
 if($("status").textContent)notify("")
 clearProjectTools()
 const box=$("source")
 if(text!==undefined)box.value=text
 $("counter").textContent=box.value.length.toLocaleString("en-US")+" / 12,000"
 $("clearText").hidden=!box.value
 box.removeAttribute("aria-invalid")
 dirty=!!box.value
}
function startOver(reuse){
 if((edited||(!inEditor()&&dirty)||replies.length)&&!discard())return
 const text=reuse?source:""
 library(false);notify("")
 id=null;edited=false;$("composer").hidden=false;$("editor").hidden=true
 setSource(text);$("source").focus({preventScroll:true});window.scrollTo(0,0)
}
bind("fresh",()=>startOver(false))
bind("newRequest",()=>startOver(false))
bind("editRequest",()=>startOver(true))
bind("clearText",()=>{setSource("");$("source").focus()})
for(const [key,text] of Object.entries(examples))bind(key,()=>{
 if(!Object.values(examples).includes($("source").value)&&!discard())return
 setSource(text);$("source").focus()
})
bind("paste",async()=>{
 if(!discard())return
 let text
 try{text=await navigator.clipboard.readText()}catch{ $("source").focus();throw Error("Paste directly in the box with ⌘V or Ctrl+V.") }
 if(!text.trim()||text.length>12000)throw Error("Copy between 1 and 12,000 characters.")
 setSource(text);$("source").focus()
})
$("source").oninput=()=>setSource()
$("source").addEventListener("paste",e=>{
 const total=$("source").value.length-$("source").selectionEnd+$("source").selectionStart+e.clipboardData.getData("text").length
 if(total>12000){e.preventDefault();notify("That request exceeds 12,000 characters. Paste a shorter selection.")}
})
async function list(){
 const items=await api("briefs")
 $("history").textContent=items.length?"":"No saved briefs yet"
 for(const b of items){
  const btn=node($("history"),"button",b.title)
  node(btn,"span",new Date(b.updated*1000).toLocaleDateString())
  btn.onclick=async()=>{if(discard())try{const v=await api("briefs/"+b.id);openBrief(v,b.id)}catch(e){notify(e.message)}}
 }
}

function openBrief(v,key=null,mode=""){
 clearProjectTools();replies=v.replies||[];translation=v.translation||null;showSources()
 id=key;dirty=!key;edited=false;source=v.source;draft=v.draft
 $("title").value=v.title;$("original").textContent=source
 $("reviewNote").textContent=(mode?mode+" · ":"")+"Edit any item below. Select a quote to see it in context."
 $("composer").hidden=true;$("editor").hidden=false
 library(false);resetContact();$("contactClient").open=false;draw();window.scrollTo(0,0)
 $("newRequest").focus({preventScroll:true})
}
function changed(){dirty=edited=true}
$("title").oninput=changed
function fitField(field){
 if(CSS.supports("field-sizing","content"))return
 field.style.height="auto"
 field.style.height=(field.scrollHeight+3)+"px"
}
function proofMatches(quote){
 return quote.trim()&&[source,...replies].some(part=>part.includes(quote))
}
function draw(){
 updateContactCount()
 $("groups").replaceChildren();$("outline").replaceChildren()
 for(const [k,label] of Object.entries(labels)){
  const [short,icon,empty]=sectionInfo[k]
  const panel=node($("groups"),"article")
  panel.className=k;panel.id="section-"+k
  const items=draft[k],quoted=["confirmed","unclear"].includes(k),proposal=k==="proposed"
  const jump=node($("outline"),"button")
  jump.className=k;jump.innerHTML=icons[icon]
  node(jump,"span",short);node(jump,"span",String(items.length))
  jump.onclick=()=>{panel.scrollIntoView({block:"start"});panel.querySelector("h3").focus({preventScroll:true})}
  const heading=node(panel,"h3")
  heading.tabIndex=-1;heading.innerHTML=icons[icon]
  node(heading,"span",label);node(heading,"span",String(items.length)).className="total"
  if(proposal)node(panel,"p","Proposed · Unconfirmed. Checking an item marks progress only.").className="caption"
  if(!items.length)node(panel,"p",empty).className="caption"
  items.forEach((item,i)=>{
   const row=node(panel,"div");row.className="row"
   let box
   if(proposal){
    box=node(row,"input");box.type="checkbox";box.checked=item.done;box.setAttribute("aria-label","Completed "+item.title)
    box.onchange=()=>{item.done=box.checked;changed()}
   }else if(k==="questions")node(row,"span",String(i+1)+".").className="number"
   else node(row,"span").className="dot"
   const fields=node(row,"div")
   for(const field of quoted?["note","quote"]:[proposal?"title":null]){
    const group=field==="quote"?node(fields,"div"):fields
    if(field==="quote")group.className="evidence"
    const input=node(group,"textarea")
    input.dir="auto";input.rows=1;input.maxLength=1000;input.value=field?item[field]:item
    input.placeholder=field==="quote"?"Paste an exact quote from the request":label
    input.setAttribute("aria-label",(field==="quote"?short+" source quote":label)+" "+(i+1))
    input.oninput=()=>{
     changed()
     if(field)item[field]=input.value;else items[i]=input.value
     if(field==="title")box.setAttribute("aria-label","Completed "+item.title)
     if(k==="questions")updateContactCount()
     if(field==="quote"){
      input.setAttribute("aria-invalid",String(!proofMatches(input.value)))
      if(proofMatches(input.value))highlightEvidence(input.value)
     }
     fitField(input)
    }
    if(field==="quote"){
     input.className="quote"
     input.onfocus=()=>{if(proofMatches(input.value))highlightEvidence(input.value)}
     node(group,"span","Use the exact wording from the original message.").className="quote-error"
    }
    fitField(input)
   }
   const remove=node(row,"button","×");remove.setAttribute("aria-label","Remove "+label+" "+(i+1));remove.title="Remove item"
   remove.onclick=()=>{items.splice(i,1);changed();draw()}
  })
  const add=node(panel,"button","+ Add "+({confirmed:"requirement",unclear:"phrase",missing:"decision",proposed:"deliverable",questions:"question"})[k])
  add.className="add"
  add.onclick=()=>{
   if(items.length>=40)return notify("Maximum 40 items per section")
   items.push(quoted?{note:"",quote:""}:proposal?{title:"",done:false}:"")
   changed();draw()
   const rows=$("section-"+k).querySelectorAll(".row")
   rows[rows.length-1].querySelector("textarea").focus()
  }
 }
}
window.addEventListener("resize",()=>{
 if(!CSS.supports("field-sizing","content"))document.querySelectorAll("#groups textarea").forEach(fitField)
})
async function create(auto){
 const s=$("source").value
 notify("")
 if(!s.trim()){$("source").focus();$("source").setAttribute("aria-invalid","true");throw Error("Paste a client request or try an example first.")}
 const result=reviewRequest(s)
 let mode="Local draft"
 if(!auto){result.draft=emptyDraft();mode="Manual draft"}
 else if(me.email&&me.live){
   try{
    const live=await api("analyze",{source:s})
    if(!live.proposed.length)live.proposed=result.draft.proposed
    result.draft=live;mode="Gemini draft"
   }catch{
    if(leaving)return
    mode="Local draft · Gemini unavailable"
    notify("Gemini couldn’t produce a verified draft. Review the local suggestions below.")
   }
 }
 if($("source").value!==s||$("composer").hidden)return
 openBrief({...result,translation},null,mode)
}
bind("manual",()=>create(false))
bind("analyze",async()=>{
 const text=$("analyze").querySelector("span")
 text.textContent="Reviewing…"
 try{await create(true)}finally{text.textContent="Generate brief"}
})
function payload(){
 const invalid=[...document.querySelectorAll("#groups .quote")].find(field=>!proofMatches(field.value))
 if(invalid){
  invalid.setAttribute("aria-invalid","true");invalid.focus()
  throw Error("Check the highlighted source quote. It must match the request or a client reply.")
 }
 return {title:$("title").value,source,draft,replies,translation}
}
bind("save",async()=>{
 const data=payload(),before=JSON.stringify(data)
 const result=await api(id?"briefs/"+id:"briefs",data,id?"PUT":"POST")
 id=result.id;edited=dirty=before!==JSON.stringify(payload());notify(dirty?"Saved earlier edits. Save again for latest changes.":"Brief saved");await list()
})

bind("copyClose",()=>$("copyPanel").close())
async function copy(text,message="Copied"){
 if(!text.trim())throw Error("Add a question first.")
 try{await navigator.clipboard.writeText(text)}
 catch{
  const area=$("copyText")
  area.value=text;$("copyPanel").showModal();area.select()
  try{if(!document.execCommand("copy"))return}catch{return}
  $("copyPanel").close()
 }
 notify(message)
}
function briefText(v){
 const sections=Object.entries(labels).map(([k,label])=>{
  const rows=v.draft[k].map(x=>{
   if(typeof x==="string")return x.trim()?"• "+x:""
   if("quote" in x)return "• "+x.note+" — “"+x.quote+"”"
   return x.title.trim()?(x.done?"[x] ":"[ ] ")+x.title:""
  }).filter(Boolean)
  return label+(k==="proposed"?" · Proposed, unconfirmed":"")+"\n"+(rows.join("\n")||"No items recorded.")
 })
 return [v.title||"Draft brief","Original request\n“"+v.source+"”",...v.replies.map((r,i)=>"Client reply "+(i+1)+"\n“"+r+"”"),...sections].join("\n\n")
}
bind("ask",()=>copy(draft.questions.map(q=>q.trim()).filter(Boolean).join("\n"),"Client questions copied"))
bind("copy",()=>copy(briefText(payload()),"Brief copied"))
async function init(){
 try {
   me=await api("me")
 } catch {
   $("sessionError").hidden=false
   return
 }
 if(!me?.email || !me.owner){leaveWorkspace(true);return}
 setupProfile(me)
 paintWaves()
 $("savedToggle").hidden=false
 $("workspaceHeader").hidden=false
 $("desk").hidden=false
 $("privacy").textContent=me.live?"Generating a brief sends the request to Google Gemini. Remove confidential details first.":"Local analysis · Your request stays in this browser until you save."
 let pending="", previous=null
 try{
   pending=sessionStorage.getItem("pending")||""
   sessionStorage.removeItem("pending")
   const saved=JSON.parse(sessionStorage.getItem("reviewPending"))
   sessionStorage.removeItem("reviewPending")
   if(saved?.owner===me.owner)previous=saved.work
 }catch{}
 setSource(pending||previous?.source||"")
 if(!pending&&previous?.draft)openBrief(previous)
 await list()
}
window.addEventListener("DOMContentLoaded",()=>init().catch(e=>notify(e.message)))
'''),
    'frontend/index.html': (('00766cf31a17f044e70df79bea2f872c189ec6504d971faf319d10c353e2e4f9', '6d578aee85a7aef948b8d557541764db21c233be2152a1716e85550c85b51016', '88aad51b7690906e9698c6aac28a036c616fa33c906b97afddcc6becab826fab'), r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BriefReady</title><link rel="icon" type="image/svg+xml" href="/static/briefready-icon.svg"><link rel="stylesheet" href="/static/styles.css"><script defer src="/static/session.js"></script><script defer src="/static/profile.js"></script><script defer src="/static/review.js"></script><script defer src="/static/app.js"></script><script defer src="/static/contact.js"></script><link rel="stylesheet" href="/static/tools.css"><script defer src="/static/project-tools.js"></script><link rel="stylesheet" href="/static/review.css"></head>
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
</header>
<main>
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
<p id="sessionError" hidden>BriefReady couldn’t check your session. <a href="/">Try again</a></p>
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
    'backend/app/main.py': (('c79d2e053df4ebee80e54e502f5b49dd5b231d9f315d6a318dfc58c8bd70493f',), r'''import os, sqlite3, time, secrets, hashlib, re, json
from io import BytesIO
from typing import Literal
from PIL import Image
from pathlib import Path
from contextlib import closing
from collections import defaultdict, deque
from threading import Lock

import httpx
from dotenv import load_dotenv
from fastapi import Body, FastAPI, Request, Response, HTTPException, Depends
from fastapi.responses import FileResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from authlib.integrations.starlette_client import OAuth
from authlib.integrations.base_client.errors import OAuthError
import unicodedata
from pydantic import BaseModel, Field, field_validator
from urllib.parse import urlsplit
from .analysis import SAMPLE, RequestText, Brief, analyze

ROOT=Path(__file__).resolve().parents[2]
load_dotenv(ROOT/".env")
BASE=os.getenv("BASE_URL","http://127.0.0.1:8000").rstrip("/")
SECURE=BASE.startswith("https://")
SECRET=os.getenv("SESSION_SECRET") or secrets.token_urlsafe(48)
if os.getenv("APP_ENV")=="production" and (not SECURE or len(os.getenv("SESSION_SECRET",""))<32):
    raise RuntimeError("Set HTTPS BASE_URL and a strong SESSION_SECRET")
DB=os.getenv("DB_PATH") or str(ROOT/"data/briefready.db")
app=FastAPI(title="BriefReady API",version="1.0",docs_url=None if SECURE else "/docs")
app.mount("/static",StaticFiles(directory=ROOT/"frontend/static"),name="static")
app.add_middleware(TrustedHostMiddleware,allowed_hosts=[urlsplit(BASE).hostname])
app.add_middleware(SessionMiddleware,secret_key=SECRET,https_only=SECURE,max_age=36000)
ph=PasswordHasher()
oauth=OAuth()
providers=[]
for name,settings in {
    "google":dict(server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope":"openid email profile"}),
    "github":dict(authorize_url="https://github.com/login/oauth/authorize",
        access_token_url="https://github.com/login/oauth/access_token",
        api_base_url="https://api.github.com/",client_kwargs={"scope":"user:email"})
}.items():
    if all(os.getenv(name.upper()+suffix) for suffix in ("_CLIENT_ID","_CLIENT_SECRET")):
        oauth.register(name,**settings)
        providers.append(name)

def connect():
    return sqlite3.connect(DB,timeout=5)

with closing(connect()) as db:
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE, password TEXT, identity TEXT UNIQUE);
    CREATE TABLE IF NOT EXISTS account_settings(
        uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        theme TEXT CHECK(theme IN ('light','dark')),
        logo BLOB
    );
    CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,uid INTEGER,expires INTEGER);
    CREATE TABLE IF NOT EXISTS briefs(id INTEGER PRIMARY KEY,uid INTEGER,title TEXT,body TEXT,updated INTEGER);
    CREATE INDEX IF NOT EXISTS history ON briefs(uid,updated);
    """)

def sql(query,*params):
    with closing(connect()) as db, db:
        c=db.execute(query,params)
        if c.description:
            return c.fetchall()
        return c.lastrowid

limits=defaultdict(deque)
lock=Lock()
@app.middleware("http")
async def guard(req:Request,call_next):
    path=req.url.path
    if req.method not in ("GET","HEAD","OPTIONS"):
        if req.headers.get("origin")!=BASE or req.headers.get("x-briefready")!="1":
            return JSONResponse({"detail":"Origin rejected. Open the configured BASE_URL."},403)
        length=req.headers.get("content-length","")
        if not length.isdigit() or int(length)>256000:
            return JSONResponse({"detail":"Request too large"},413)
    if path.startswith(("/api/","/oauth/")):
        group="ai" if path in ("/api/analyze","/api/questions/send","/api/assistant","/api/translate") else "auth" if path.startswith(("/oauth/","/api/login","/api/signup")) else "other"
        now=time.monotonic()
        with lock:
            bucket=limits[req.client.host,group]
            while bucket and bucket[0]<now-60:
                bucket.popleft()
            if len(bucket)>={"auth":12,"ai":6,"other":100}[group]:
                return JSONResponse({"detail":"Too many requests. Retry in one minute."},429)
            bucket.append(now)
    res=await call_next(req)
    res.headers.update({"Cache-Control":"no-store","Referrer-Policy":"no-referrer",
        "X-Content-Type-Options":"nosniff","Content-Security-Policy":
        "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'self'"})
    if SECURE:
        res.headers["Strict-Transport-Security"]="max-age=31536000"
    return res

@app.get("/health")
def health_check():
    return {"status":"ok","application":"BriefReady"}

def digest(req):
    return hashlib.sha256(req.cookies.get("br","").encode()).hexdigest()

def current(req:Request):
    rows=sql("SELECT uid,email FROM sessions JOIN users ON users.id=uid WHERE token=? AND expires>?",digest(req),time.time())
    return rows[0] if rows else None

@app.get("/", include_in_schema=False)
def home(user=Depends(current)):
    # Only the static asset directory is mounted. Both HTML documents are private to this route.
    page = "index.html" if user else "login.html"
    return FileResponse(ROOT / "frontend" / page)

def uid(user=Depends(current)):
    if not user:
        raise HTTPException(401,"Sign in to continue")
    return user[0]

@app.get("/api/me")
def me(user=Depends(current)):
    theme, has_logo = None, False
    if user:
        settings = sql("SELECT theme, logo IS NOT NULL FROM account_settings WHERE uid=?", user[0])
        if settings:
            theme, has_logo = settings[0]
    return dict(owner=user and user[0], mail=mail_ready(user and user[0]), email=user and user[1],
                providers=providers, sample=SAMPLE, live=bool(os.getenv("GEMINI_API_KEY")),
                theme=theme, has_logo=bool(has_logo))


class ThemeChoice(BaseModel):
    theme: Literal["light", "dark"]


@app.put("/api/profile/theme")
def set_theme(choice: ThemeChoice, user=Depends(uid)):
    sql("""INSERT INTO account_settings(uid, theme) VALUES(?, ?)
           ON CONFLICT(uid) DO UPDATE SET theme=excluded.theme""", user, choice.theme)
    return choice


@app.get("/api/profile/logo")
def get_logo(user=Depends(uid)):
    rows = sql("SELECT logo FROM account_settings WHERE uid=? AND logo IS NOT NULL", user)
    if not rows:
        raise HTTPException(404, "No profile logo")
    return Response(content=rows[0][0], media_type="image/png")


@app.put("/api/profile/logo")
def set_logo(pixels: bytes = Body(..., media_type="application/octet-stream"), user=Depends(uid)):
    # Fixed-size RGBA data from the browser. Never store or serve the original upload.
    size = 160
    if len(pixels) != size * size * 4:
        raise HTTPException(422, "Expected a 160 × 160 RGBA image.")
    image = Image.frombytes("RGBA", (size, size), pixels)
    png = BytesIO()
    image.save(png, format="PNG")
    sql("""INSERT INTO account_settings(uid, logo) VALUES(?, ?)
           ON CONFLICT(uid) DO UPDATE SET logo=excluded.logo""", user, png.getvalue())
    return {"has_logo": True}


@app.delete("/api/profile/logo")
def remove_logo(user=Depends(uid)):
    sql("UPDATE account_settings SET logo=NULL WHERE uid=?", user)
    return {"has_logo": False}

def start(req,res,user):
    token=secrets.token_urlsafe(32)
    sql("DELETE FROM sessions WHERE token=? OR expires<=?",digest(req),time.time())
    sql("INSERT INTO sessions VALUES(?,?,?)",hashlib.sha256(token.encode()).hexdigest(),user,time.time()+28800)
    res.set_cookie("br",token,max_age=28800,httponly=True,secure=SECURE,samesite="lax")
    return res

class Credentials(BaseModel):
    email:str=Field(max_length=254,pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password:str=Field(min_length=8,max_length=128)

class Registration(Credentials):
    @field_validator("password")
    @classmethod
    def check_password(cls, value):
        if unicodedata.category(value[0]) != "Lu":
            raise ValueError("Start with a capital letter.")
        if not any(char.isdecimal() for char in value):
            raise ValueError("Include at least one number.")
        if not any(unicodedata.category(char)[0] in {"P", "S"} for char in value):
            raise ValueError("Include at least one special character.")
        return value

@app.post("/api/signup")
def signup(req:Request,data:Registration):
    try:
        user=sql("INSERT INTO users(email,password) VALUES(?,?)",data.email.lower(),ph.hash(data.password))
    except sqlite3.IntegrityError:
        raise HTTPException(409,"Email unavailable. Try your original sign-in method.")
    return start(req,JSONResponse({"ok":True}),user)

@app.post("/api/login")
def login(req:Request,data:Credentials):
    rows=sql("SELECT id,password FROM users WHERE email=?",data.email.lower())
    if rows and rows[0][1]:
        try:
            ph.verify(rows[0][1],data.password)
            return start(req,JSONResponse({"ok":True}),rows[0][0])
        except VerificationError:
            pass
    raise HTTPException(401,"Invalid email or password")

@app.post("/api/logout")
def logout(req:Request):
    sql("DELETE FROM sessions WHERE token=?",digest(req))
    res=JSONResponse({"ok":True})
    res.delete_cookie("br",secure=SECURE)
    return res

@app.get("/oauth/{provider}")
async def begin(provider:str,request:Request):
    if provider not in providers:
        raise HTTPException(404)
    return await oauth.create_client(provider).authorize_redirect(request,BASE+"/oauth/"+provider+"/callback")

@app.get("/oauth/{provider}/callback")
async def callback(provider:str,request:Request):
    if provider not in providers:
        raise HTTPException(404)
    client=oauth.create_client(provider)
    try:
        token=await client.authorize_access_token(request)
        if provider=="google":
            info=token["userinfo"]
            if not info.get("email_verified"):
                raise ValueError()
            email,sub=info["email"],info["sub"]
        else:
            sub=(await client.get("user",token=token)).json()["id"]
            emails=(await client.get("user/emails",token=token)).json()
            email=[e["email"] for e in emails if e["primary"] and e["verified"]][0]
        identity=f"{provider}:{sub}"
        rows=sql("SELECT id FROM users WHERE identity=?",identity)
        user=rows[0][0] if rows else sql("INSERT INTO users(email,identity) VALUES(?,?)",email.lower(),identity)
        return start(request,RedirectResponse("/"),user)
    except (OAuthError,httpx.HTTPError,KeyError,IndexError,ValueError,TypeError,sqlite3.IntegrityError):
        return RedirectResponse("/?signin=failed")

@app.post("/api/analyze")
def generate(data:RequestText,user=Depends(uid)):
    try:
        result=analyze(data.source)
    except (httpx.HTTPError,KeyError,IndexError,TypeError,ValueError):
        raise HTTPException(502,"Analysis unavailable or evidence invalid. Check settings or retry.")
    if result is None:
        raise HTTPException(503,"Use the sample, create a manual draft or configure Gemini.")
    return result

@app.get("/api/briefs")
def history(user=Depends(uid)):
    return [dict(id=i,title=t,updated=d) for i,t,d in sql("SELECT id,title,updated FROM briefs WHERE uid=? ORDER BY updated DESC,id DESC",user)]

def owned(i,user):
    rows=sql("SELECT body FROM briefs WHERE id=? AND uid=?",i,user)
    if not rows:
        raise HTTPException(404,"Brief not found")
    return json.loads(rows[0][0])

@app.get("/api/briefs/{i}")
def get(i:int,user=Depends(uid)):
    return owned(i,user)

@app.post("/api/briefs")
def save(data:Brief,user=Depends(uid)):
    return {"id":sql("INSERT INTO briefs(uid,title,body,updated) VALUES(?,?,?,?)",user,data.title,data.model_dump_json(exclude_unset=True),int(time.time()))}

@app.put("/api/briefs/{i}")
def update(i:int,data:Brief,user=Depends(uid)):
    previous=owned(i,user)
    saved_replies=previous.get("replies",[])
    if data.replies[:len(saved_replies)]!=saved_replies:
        raise HTTPException(409,"Saved client replies cannot be removed or overwritten. Reopen the latest brief.")
    if previous["source"]!=data.source:
        raise HTTPException(409,"Source is immutable. Start a new brief.")
    sql("UPDATE briefs SET title=?,body=?,updated=? WHERE id=? AND uid=?",data.title,data.model_dump_json(exclude_unset=True),int(time.time()),i,user)
    return {"id":i}


from fastapi.exceptions import RequestValidationError

@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    if request.url.path == "/api/signup":
        return JSONResponse({"detail":"Enter a valid email and an 8–128 character password starting with a capital letter and including a number and a special character."},422)
    if request.url.path == "/api/login":
        return JSONResponse({"detail":"Check your email and password."},422)
    return JSONResponse({"detail":"Check field lengths, required values and exact source quotations."},422)

from . import delivery

def mail_ready(user_id):
    return bool(user_id and str(user_id)==os.getenv("MAIL_OWNER_ID") and
        all(os.getenv(k) for k in ("SMTP_HOST","SMTP_EMAIL","SMTP_PASSWORD")))

@app.post("/api/questions/pdf")
def export_questions(data:delivery.Questions,user=Depends(uid)):
    try:
        return Response(delivery.pdf(data.questions),media_type="application/pdf",
            headers={"Content-Disposition":'attachment; filename="questions.pdf"'})
    except ValueError:
        raise HTTPException(422,"This font cannot display some characters. Choose plain text.")

@app.post("/api/questions/send")
def send_questions(data:delivery.Delivery,user=Depends(uid)):
    if not mail_ready(user):
        raise HTTPException(403,"Direct email is not configured for this account.")
    try:
        delivery.deliver(data,os.environ["SMTP_HOST"],os.environ["SMTP_EMAIL"],os.environ["SMTP_PASSWORD"])
    except ValueError:
        raise HTTPException(422,"Unable to prepare this attachment. Try plain text.")
    except (OSError,delivery.smtplib.SMTPException):
        raise HTTPException(502,"Delivery unconfirmed. Check your sent mail and sender settings before retrying.")
    return {"accepted":True}

from . import assistant, handoff

@app.post("/api/assistant")
def ask_assistant(data:assistant.Chat,user=Depends(uid)):
    if data.mode!="review" and not data.message.strip():
        raise HTTPException(422,"Enter a question or client reply.")
    if data.mode=="reply" and len(data.brief.replies)>=16:
        raise HTTPException(422,"This brief already has 16 client replies.")
    try:
        return assistant.assist(data)
    except (httpx.HTTPError,KeyError,IndexError,TypeError,ValueError,RuntimeError):
        raise HTTPException(502,"The review could not be verified. Your brief is unchanged. Check Gemini settings or retry.")

@app.post("/api/translate")
def translate_text(data:assistant.TranslationRequest,user=Depends(uid)):
    if not os.getenv("GEMINI_API_KEY"):
        raise HTTPException(503,"Gemini is not configured. Try browser translation for supported languages.")
    if sum(map(len,data.texts))>50000:
        raise HTTPException(413,"Translate the request and brief separately or shorten the input.")
    try:
        return assistant.translate(data)
    except (httpx.HTTPError,KeyError,IndexError,TypeError,ValueError,RuntimeError):
        raise HTTPException(502,"Incomplete translation. Check the language and Gemini settings or retry.")

@app.post("/api/briefs/pdf")
def export_handoff(data:Brief,user=Depends(uid)):
    try:
        return Response(handoff.handoff(data), media_type="application/pdf",
                        headers={"Content-Disposition":'attachment; filename="freelancer-brief.pdf"'})
    except handoff.BrowserPrintRequired:
        raise HTTPException(422,"browser_print")
'''),
    'tools/build_standalone.py': (('7522d9f6804e9814503dea1b2e55ea9a66716b2576d2c9967702c158062edb13',), r'''"""Write a shortcut to the running BriefReady site. Login requires the server."""
from html import escape
from pathlib import Path
import os
import sys
from urllib.parse import urlsplit


def launcher(origin):
    origin = origin.strip().rstrip("/")
    url = urlsplit(origin)
    if (url.scheme not in {"http", "https"} or not url.hostname
            or url.username or url.password or url.path or url.query or url.fragment):
        raise ValueError("Set BASE_URL to your BriefReady server origin.")
    target = escape(origin + "/", quote=True)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Open BriefReady</title>
<meta http-equiv="refresh" content="0;url={target}">
</head>
<body>
<p>Start the BriefReady server, then <a href="{target}">open BriefReady to sign in</a>.</p>
</body>
</html>
"""


if __name__ == "__main__":
    output = Path(sys.argv[1] if len(sys.argv) > 1 else "BriefReady.html")
    output.write_text(launcher(os.getenv("BASE_URL", "http://127.0.0.1:8000")), encoding="utf-8")
    print("Wrote", output)
'''),
    'BriefReady.html': (('257cb847ce8a3a5623ebf373ce700740a1041e1975b7e9f8673d649dfd846fe2', '5f3f660eb81da99411a03b05bd3068ba1c1c6603a51616fc413201aa736a84b5', '9bc8c685a7018fb93ab1f451dcb00e28a7f58121408173f0a8a28fc60ce9cbf2'), r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Open BriefReady</title>
<meta http-equiv="refresh" content="0;url=http://127.0.0.1:8000/">
</head>
<body>
<p>Start the BriefReady server, then <a href="http://127.0.0.1:8000/">open BriefReady to sign in</a>.</p>
</body>
</html>
'''),
    'README.md': (('97572475e35bd50ef5a463f59894fc4447c9a1b9338e2c9dafa91934c201fcb4',), r'''# BriefReady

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

Use a single Docker instance behind HTTPS with a persistent writable volume mounted at /app/data (UID 10001). Build with docker build -t briefready . and expose container port 8000. Configure secrets through your host, never bake them into images. Set APP_ENV=production, BASE_URL to the exact public HTTPS origin, and SESSION_SECRET to a random value generated with python -c "import secrets; print(secrets.token_urlsafe(48))". Add Gemini and OAuth settings as needed. Set FORWARDED_ALLOW_IPS to trusted proxy IPs only. Preserve Host and forward HTTPS scheme. Check /health, browser login, provider callbacks, analysis and persistence after restart. Do not scale out with local SQLite or in-memory rate limits.

Before public use, configure proxy body and rate limits, backup and retention policies, email verification and recovery, abuse controls and monitoring. Review dependency versions and test real credentials with non-sensitive requests. Database contents are plaintext except password hashes and session token digests. No public hosting is provisioned.

## Files changed from Module 1

- backend/app/main.py — routing, OAuth, sessions, rate limits, CSRF origin and custom header checks, SQLite ownership and history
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
'''),
    'backend/tests/test_app.py': (('f3f3b6ba7433d7dc7aa25d1b7c4ba77e66c6742ed7a1ee40a3734d6966911160',), r'''import os, tempfile, json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
tmp=tempfile.TemporaryDirectory()
base="http://127.0.0.1:8000"
os.environ.update(DB_PATH=str(Path(tmp.name)/"test.db"),APP_ENV="development",BASE_URL=base,GEMINI_API_KEY="")
from backend.app.main import app,sql
from backend.app.analysis import SAMPLE,parse
def client():
    return TestClient(app,base_url=base,headers={"origin":base,"x-briefready":"1"})

def test_workflow():
    c=client()
    for url in ["/","/health","/static/styles.css","/static/app.js","/docs"]:
        assert c.get(url).status_code==200
    assert c.get("/api/briefs").status_code==401
    creds=dict(email="one@example.org",password="Local-test-1234")
    assert c.post("/api/signup",json=creds,headers={"origin":"https://evil.invalid"}).status_code==403
    assert c.post("/api/signup",json=creds).status_code==200
    assert sql("SELECT password FROM users")[0][0].startswith("$argon2id")
    assert c.post("/api/signup",json=creds).status_code==409
    r=c.post("/api/analyze",json={"source":"Build a modern website quickly"}).json()
    assert len(r["confirmed"])==1 and r["confirmed"][0]["note"]=="Build a website"
    assert [v["quote"] for v in r["unclear"]]==["modern","quickly"]
    assert len(r["missing"])==4 and len(r["questions"])==5 and not r["proposed"]
    d=c.post("/api/analyze",json={"source":SAMPLE}).json()
    assert parse(SAMPLE,json.dumps(d)).confirmed
    v=dict(title="Bakery",source=SAMPLE,draft=d)
    key=c.post("/api/briefs",json=v).json()["id"]
    path="/api/briefs/"+str(key)
    v["title"]="Updated"
    assert c.put(path,json=v).status_code==200
    assert c.get(path).json()==v
    d["confirmed"][0]["quote"]="invented"
    assert c.put(path,json=v).status_code==422
    for raw in ["invalid","{}",json.dumps(d)]:
        with pytest.raises(ValueError):
            parse(SAMPLE,raw)
    old=c.cookies["br"]
    c.post("/api/logout",json={})
    c.cookies.set("br",old)
    assert c.get(path).status_code==401
    c.cookies.clear()
    assert c.post("/api/login",json={**creds,"password":"wrong-password"}).status_code==401
    assert c.post("/api/login",json=creds).status_code==200
    assert len(c.get("/api/briefs").json())==1
    other=client()
    other.post("/api/signup",json={**creds,"email":"two@example.org"})
    assert other.get(path).status_code==404
    assert other.put(path,json=c.get(path).json()).status_code==404
    assert other.get("/api/briefs").json()==[]


@pytest.mark.parametrize("value", [
    "Start1!",          # 7 characters
    "testAb1!",         # uppercase appears later
    "1Start!s",         # first character must be uppercase
    "Abcdefg!",         # no number
    "Abcdefg1",         # no symbol
    "Abcdef1 ",         # whitespace is not a symbol
    "A1!" + "a"*126,    # over the limit
])
def test_invalid_registration(value):
    from backend.app.main import Registration
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        Registration(email="rules@example.org", password=value)

def test_password_endpoints():
    from backend.app.main import ph
    c=client()
    data={"email":"rules@example.org","password":"Abcdef1!"}
    invalid="legacy-invalid-1"
    result=c.post("/api/signup",json={**data,"password":invalid})
    assert result.status_code==422 and invalid not in result.text
    assert not sql("SELECT 1 FROM users WHERE email=?",data["email"])
    assert c.post("/api/signup",json=data).status_code==200
    assert c.post("/api/logout",json={}).is_success
    assert c.post("/api/login",json=data).status_code==200
    legacy={"email":"returning@example.org","password":"old-password"}
    sql("INSERT INTO users(email,password) VALUES(?,?)",legacy["email"],ph.hash(legacy["password"]))
    assert client().post("/api/login",json=legacy).status_code==200

def test_password_max_length():
    from backend.app.main import Registration
    value="A1#" + "a"*125
    assert Registration(email="limit@example.org",password=value).password==value

def test_account_appearance():
    from io import BytesIO
    from PIL import Image
    first, second = client(), client()
    theme = "/api/profile/theme"
    logo = "/api/profile/logo"
    assert first.get(logo).status_code == 401
    assert first.put(theme,json={"theme":"dark"}).status_code == 401
    for index, person in enumerate((first,second)):
        creds = {"email":f"style{index}@example.org","password":"Example-123!"}
        assert person.post("/api/signup",json=creds).is_success
        assert person.get("/api/me").json()["has_logo"] is False
    assert first.put(theme,json={"theme":"red"}).status_code == 422
    assert first.put(theme,json={"theme":"light"},headers={"origin":"https://bad.invalid"}).status_code == 403
    assert first.put(theme,json={"theme":"light"}).is_success
    headers={"content-type":"application/octet-stream"}
    assert first.put(logo,content=b"not a raster",headers=headers).status_code==422
    pixels=bytes([128,20,90,255])*(160*160)
    assert first.put(logo,content=pixels,headers=headers).is_success
    data=first.get("/api/me").json()
    assert data["theme"]=="light" and data["has_logo"]
    assert first.put(theme,json={"theme":"dark"}).is_success
    result=first.get(logo)
    assert result.headers["content-type"]=="image/png"
    assert Image.open(BytesIO(result.content)).tobytes()==pixels
    assert second.get("/api/me").json()["theme"] is None
    assert second.get(logo).status_code==404
    assert second.request("DELETE",logo,json={}).is_success
    assert first.get(logo).is_success
    assert first.request("DELETE",logo,json={}).is_success
    assert first.get(logo).status_code==404
    assert first.get("/api/me").json()["theme"]=="dark"

def test_project_tools(monkeypatch):
    from backend.app.analysis import QUICK,project_checks
    from backend.app.main import limits
    limits.clear()
    c=client()
    body=dict(title="Website",source=QUICK,draft=project_checks(QUICK).model_dump())
    chat=dict(brief=body,mode="ask",message="Which pages?")
    for url,payload in [("assistant",chat),("translate",dict(language="Hindi",texts=["Text"])),("briefs/pdf",body)]:
        assert c.post("/api/"+url,json=payload).status_code==401
    assert c.post("/api/signup",json=dict(email="writer@example.org",password="Sample-1234")).is_success
    assert c.post("/api/assistant",json=chat,headers={"origin":"https://bad.invalid"}).status_code==403
    assert c.post("/api/assistant",json=chat).json()["questions"]
    assert c.post("/api/translate",json=dict(language="Spanish",texts=["App"])).status_code==503
    assert c.post("/api/briefs/pdf",json=body).content.startswith(b"%PDF")
    body["replies"]=["I will provide the photos."]
    body["translation"]={"language":"Spanish","text":"Un sitio web"}
    key=c.post("/api/briefs",json=body).json()["id"]
    url="/api/briefs/"+str(key)
    assert c.get(url).json()==body
    assert c.put(url,json={**body,"replies":[]}).status_code==409
    assert c.put(url,json={**body,"replies":["Other text"]}).status_code==409
    limits.clear()


def test_login_page_is_the_only_signed_out_entry():
    from backend.app.main import limits
    limits.clear()
    browser = client()
    other = client()
    def login_screen(page):
        assert page.status_code == 200
        assert page.headers["cache-control"] == "no-store"
        assert 'id="auth"' in page.text and 'id="email"' in page.text
        assert 'id="desk"' not in page.text and 'id="backDesk"' not in page.text
        assert 'static/app.js' not in page.text
    login_screen(browser.get("/"))
    login_screen(browser.get("/?signin=failed"))
    for asset in ("login.js", "session.js", "login.css"):
        assert browser.get("/static/" + asset).status_code == 200
    creds = {"email":"first-screen@example.org","password":"Test-user-452"}
    assert browser.post("/api/signup", json=creds).is_success
    assert 'id="desk"' in browser.get("/").text
    assert 'id="auth"' not in browser.get("/").text
    login_screen(other.get("/"))
    assert browser.post("/api/logout",json={}).is_success
    login_screen(browser.get("/"))
    assert browser.get("/api/briefs").status_code == 401
    assert browser.post("/api/login",json=creds).is_success
    assert 'id="desk"' in browser.get("/").text
    owner = browser.get("/api/me").json()["owner"]
    sql("UPDATE sessions SET expires=0 WHERE uid=?", owner)
    login_screen(browser.get("/"))
    assert browser.get("/api/briefs").status_code == 401
    limits.clear()
'''),
}

if __name__ == "__main__":
    try:
        install(project_root())
        print("Restart the server and open the site in a private window to see Sign in.")
    except (EOFError, KeyboardInterrupt):
        raise SystemExit("Cancelled.")
    except (OSError, RuntimeError, ValueError) as error:
        raise SystemExit("Update stopped: " + str(error))
