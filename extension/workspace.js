// Isolated world, top frame, only on the BriefReady origin in manifest.json.
;(async () => {
  if (location.pathname !== "/" || window.top !== window) return
  const request = action => chrome.runtime.sendMessage({action})
  const pending = await request("status")
  if (!pending?.ok || pending.expires <= Date.now()) return

  // No email text is released to the sign-in page. A successful sign-in
  // navigates this tab back to the workspace, which will run this script again.
  const auth = document.getElementById("auth")
  const desk = document.getElementById("desk")
  const composer = document.getElementById("composer")
  const source = document.getElementById("source")
  if (!auth && !(desk && composer && source)) return

  const bar = document.createElement("div")
  bar.className = "br-import"
  bar.setAttribute("role", "status")
  const note = document.createElement("span")
  const deadline = new Date(pending.expires).toLocaleTimeString([], {hour: "numeric", minute: "2-digit"})
  note.textContent = auth ? "Sign in to import your email by " + deadline + "." :
    "Your reviewed email is ready to import."
  const insert = document.createElement("button")
  insert.type = "button"
  insert.textContent = "Insert email"
  const cancel = document.createElement("button")
  cancel.type = "button"
  cancel.textContent = "Discard"
  bar.append(note)
  if (desk) bar.append(insert)
  bar.append(cancel)
  if (auth) auth.prepend(bar)
  else desk.prepend(bar)

  const expire = setTimeout(() => bar.remove(), Math.max(0, pending.expires - Date.now()))
  function close() {
    clearTimeout(expire)
    bar.remove()
  }
  cancel.onclick = async () => {
    await request("discard").catch(() => {})
    close()
  }
  if (!desk) return
  const writable = () => !desk.hidden && !composer.hidden && !source.value && !source.disabled && !source.readOnly
  insert.onclick = async () => {
    if (!writable()) {
      note.textContent = "Open an empty request first. Your work will stay as it is."
      return
    }
    insert.disabled = cancel.disabled = true
    const data = await request("take").catch(() => null)
    if (!data?.ok || !writable()) {
      note.textContent = "Import unavailable. Capture the text again from your email."
      insert.remove()
      cancel.disabled = false
      cancel.textContent = "Close"
      return
    }
    source.value = data.text
    source.dispatchEvent(new Event("input", {bubbles: true}))
    source.focus()
    close()
    // The existing Generate brief action controls disclosure to Gemini.
  }
})().catch(() => {})
