// Chrome serializes this function before injecting it. Keep all dependencies local.
function captureRequest(mode, expectedOrigin, limit) {
  if (location.origin !== expectedOrigin || !["https:", "http:"].includes(location.protocol))
    return {error: "The page changed. Reopen BriefReady and try again."}
  function result(text) {
    text = text.trim()
    if (!text) return {error: "Select the request text first, then try again."}
    if (text.length > limit) return {error: "Select a shorter passage of up to 12,000 characters."}
    return {text}
  }
  if (mode === "selection") {
    if (document.activeElement?.matches("input, textarea, [contenteditable=true]"))
      return {error: "Select text outside an input or draft."}
    return result(window.getSelection()?.toString() || "")
  }
  if (mode !== "message") return {error: "Choose a capture method."}
  const selectors = {
    "https://mail.google.com": '[role="main"] [data-message-id] .a3s, [role="main"] .adn .a3s',
    "https://outlook.live.com": '[data-testid="messageBody"], [data-app-section="MailReadCompose"] [role="document"]',
    "https://outlook.office.com": '[data-testid="messageBody"], [data-app-section="MailReadCompose"] [role="document"]',
    "https://outlook.office365.com": '[data-testid="messageBody"], [data-app-section="MailReadCompose"] [role="document"]'
  }
  const selector = selectors[location.origin]
  if (!selector) return {error: "Use selected text on this site."}

  // Refuse ambiguous conversations and collapsed messages. Never take page text.
  const exclude = 'blockquote, .gmail_quote, .gmail_quote_container, .gmail_attr, .gmail_signature, .gmail_extra, [hidden], [aria-hidden="true"], [contenteditable=true], input, textarea, button, select, form, script, style, template, iframe, noscript, svg, [role="button"]'
  const visible = el => {
    const style = getComputedStyle(el)
    return style.display !== "none" && style.visibility === "visible" && style.opacity !== "0"
  }
  const candidates = Array.from(document.querySelectorAll(selector)).filter(el =>
    el.getClientRects().length && !el.closest(exclude) && visible(el))
  const bodies = candidates.filter(el => !candidates.some(other => el !== other && el.contains(other)))
  if (bodies.length !== 1)
    return {error: "Open just one message or select the exact text you want to use."}

  // Read visible text nodes without cloning email HTML or loading remote images.
  const lines = []
  let finished = false, size = 0, visited = 0
  function walk(el, depth) {
    if (++visited > 30000 || depth > 120 || size > 60000) throw Error("Too large")
    if (el.matches("#divRplyFwdMsg, #x_divRplyFwdMsg, #appendonsend")) { finished = true; return }
    if (el.matches(exclude) || !visible(el)) return
    const block = el.matches("div,p,section,article,li,tr,h1,h2,h3,h4,h5,h6,pre,br")
    if (block) lines.push("\n")
    for (const child of el.childNodes) {
      if (finished) break
      if (child.nodeType === 3) {
        size += child.data.length
        if (size > 60000) throw Error("Too large")
        lines.push(child.data)
      } else if (child.nodeType === 1) walk(child, depth + 1)
    }
    if (block) lines.push("\n")
    else if (el.matches("td, th")) lines.push(" ")
  }
  try {
    walk(bodies[0], 0)
    return result(lines.join("").replace(/[ \t]+\n/g, "\n").replace(/\n{3,}/g, "\n\n"))
  } catch {
    return {error: "Select just the client request from this message."}
  }
}

// Only the existing question controls can supply client-facing content.
function readQuestions(expectedOrigin) {
  if (location.origin !== expectedOrigin || location.pathname !== "/" ||
      !document.querySelector("#desk:not([hidden]) #editor:not([hidden])"))
    return {error: "Open a generated or saved brief first."}
  const dialog = document.querySelector("#mailDialog[open]")
  const values = dialog
    ? Array.from(dialog.querySelectorAll('#questionList label input[type=checkbox]:checked'),
        input => input.closest("label").querySelector("span")?.textContent)
    : Array.from(document.querySelectorAll("#editor #section-questions .row textarea"),
        field => field.value)
  const questions = values.map(value => value?.trim()).filter(Boolean)
  if (!questions.length) return {error: "Choose at least one clarification question in the brief."}
  if (questions.length > 40 || questions.some(q => q.length > 1000))
    return {error: "Shorten the question list in BriefReady first."}
  return {questions}
}

function replyText(questions) {
  if (!questions.length) return ""
  const items = questions.map((q, i) => (i + 1) + ". " + q).join("\n")
  return "Hello,\n\nThank you for sharing the project details. Could you please clarify the following?\n\n" +
    items + "\n\nI appreciate your help and look forward to your reply.\n\nBest regards,"
}
