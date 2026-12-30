// This document contains no workspace. Reloading after sign-in asks FastAPI for the workspace.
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
