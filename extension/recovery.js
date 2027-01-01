// Only the top-level BriefReady homepage, already restricted by the manifest.
// Browser-native error pages might not run content scripts at all.
;(() => {
  if (window !== window.top || location.pathname !== "/" || !document.body) return
  const status = performance.getEntriesByType("navigation")[0]?.responseStatus
  if (![502, 503, 504].includes(status)) return
  const hasWork = () => document.querySelector("#desk, #auth, form, textarea, input, [contenteditable]")
  if (hasWork()) return

  // A healthy server can still have a broken homepage. Prevent a reload loop.
  const guard = "briefready:gateway-retry"
  try {
    if (Number(sessionStorage.getItem(guard)) > Date.now()) return
    sessionStorage.setItem(guard, String(Date.now() + 120000))
  } catch { return }

  const notice = document.createElement("aside")
  notice.className = "br-recovery"
  notice.setAttribute("role", "status")
  const message = document.createElement("span")
  const retry = document.createElement("button")
  retry.type = "button"
  retry.textContent = "Try again"
  notice.append(message, retry)
  document.body.prepend(notice)

  async function ready(timeout) {
    try {
      const res = await fetch("/health", {
        signal: AbortSignal.timeout(timeout), cache: "no-store", credentials: "omit",
        redirect: "error", referrerPolicy: "no-referrer"
      })
      if (!res.ok) return false
      const data = await res.json()
      return data.status === "ok" && data.application === "BriefReady"
    } catch { return false }
  }

  let generation = 0
  window.addEventListener("pagehide", () => { generation++ })
  window.addEventListener("pageshow", event => {
    if (event.persisted) {
      retry.disabled = false
      retry.hidden = false
      message.textContent = "BriefReady couldn’t open."
    }
  })
  async function run() {
    if (retry.disabled) return
    const runId = ++generation
    retry.disabled = true
    retry.hidden = true
    message.textContent = "Waiting for BriefReady. This tab will try again automatically."
    const deadline = Date.now() + 90000
    let delay = 1500
    while (runId === generation && Date.now() < deadline) {
      const ok = await ready(Math.min(10000, Math.max(1, deadline - Date.now())))
      if (runId !== generation) return
      if (ok) {
        if (location.pathname !== "/" || hasWork()) return
        try { sessionStorage.setItem(guard, String(Date.now() + 120000)) } catch { return }
        // A fresh GET never resubmits form data.
        location.replace(location.href)
        return
      }
      const wait = Math.min(delay, deadline - Date.now())
      if (wait <= 0) break
      await new Promise(resolve => setTimeout(resolve, wait))
      delay = Math.min(8000, delay * 2)
    }
    if (runId !== generation) return
    message.textContent = "BriefReady didn’t respond. Check your connection and try again."
    retry.disabled = false
    retry.hidden = false
  }
  retry.onclick = run
  run()
})()
