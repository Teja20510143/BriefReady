// Compatibility for the Render editor that parses plain-text PDF errors as JSON.
// Let the site own the request, sign-in, validation and successful downloads.
;(() => {
  if (window.top !== window || location.pathname !== "/" ||
      typeof window.offerPrivatePrint === "function") return
  const button = document.getElementById("downloadBrief")
  const status = document.getElementById("status")
  if (!button || !status || typeof button.onclick !== "function" ||
      typeof window.printHandoff !== "function" || typeof window.payload !== "function" ||
      typeof window.notify !== "function" || !document.getElementById("printBrief")) return

  const currentSection = () => document.querySelector(
    "#desk:not([hidden]) #editor:not([hidden]) #section-confirmed"
  )
  button.addEventListener("click", event => {
    if (!event.isTrusted || button.disabled || document.body.hidden) return
    const section = currentSection()
    if (!section) return

    // app.js updates the status and re-enables this button in the same turn.
    // Ignore previous errors and unrelated notifications while the PDF is pending.
    const watch = new MutationObserver(changes => {
      if (button.disabled || !changes.some(c => c.target === button)) return
      watch.disconnect()
      clearTimeout(timeout)
      if (!changes.some(c => c.target === status) || document.body.hidden ||
          document.hidden || currentSection() !== section || document.querySelector("dialog[open]")) return
      const message = status.textContent
      if (!/is not valid JSON|Unexpected end of JSON input|^Internal Server Error$|^Couldn.t reach BriefReady/i.test(message)) return

      window.notify("")
      if (!window.confirm("BriefReady couldn’t download the PDF. Open your private print preview and choose Save as PDF?")) return
      if (document.body.hidden || currentSection() !== section) return
      let data
      try {
        data = window.payload()
      } catch {
        return window.notify("Check the highlighted quote before exporting your brief.")
      }
      try {
        window.printHandoff(data)
      } catch {
        window.notify("Couldn’t open print preview. Use Copy brief to keep your work.")
      }
    })
    watch.observe(button, {attributes: true, attributeFilter: ["disabled"]})
    watch.observe(status, {childList: true})
    const timeout = setTimeout(() => watch.disconnect(), 120000)
  }, true)
})()
