const $ = id => document.getElementById(id)
let tab, origin
const example = "I need a modern website for my bakery with online ordering. I want it ready soon."
let returnPage = "start"
const mailSites = new Map([
  ["https://mail.google.com", "Gmail"],
  ["https://outlook.live.com", "Outlook"],
  ["https://outlook.office.com", "Outlook"],
  ["https://outlook.office365.com", "Outlook"]
])

function status(text = "", success = false) {
  $("msg").classList.toggle("success", success)
  $("msg").textContent = text
}

function show(page) {
  for (const section of document.querySelectorAll("section")) section.hidden = section.id !== page
  status()
}

async function init() {
  try {
    ;[tab] = await chrome.tabs.query({active: true, currentWindow: true})
    if (!Number.isInteger(tab?.windowId)) throw Error()
    // The sample and manual entry only need a window for the new workspace.
    $("sample").disabled = $("paste").disabled = $("sampleWorkspace").disabled = false
    const url = new URL(tab.url)
    if (!["http:", "https:"].includes(url.protocol)) throw Error()
    origin = url.origin
    if (origin === WORKSPACE) {
      $("origin").textContent = "Workspace"
      show("client")
      return
    }
    const site = mailSites.get(origin)
    if (site) {
      $("origin").textContent = site
      $("message").hidden = false
    } else {
      $("selection").classList.add("primary")
      $("notice").textContent = "Select the request on this page. Allow BriefReady to read just your selection and show an editable preview."
    }
    $("selection").disabled = false
  } catch {
    $("selection").hidden = true
    $("notice").textContent = Number.isInteger(tab?.windowId)
      ? "For email capture, open Gmail or Outlook. You can also select text on a regular webpage."
      : "Reopen BriefReady from a regular browser window."
  }
}

function count() {
  $("count").textContent = $("request").value.length.toLocaleString("en-US") + " / 12,000"
  $("open").disabled = !validRequest($("request").value)
}

function preview(text, hint, back = "start") {
  returnPage = back
  $("request").value = text
  $("reviewHint").textContent = hint
  show("preview")
  count()
  $("request").focus()
}

const hint = "Edit this fictional request, or use it as written. No inbox access is needed."
$("sample").onclick = () => preview(example, hint)
$("sampleWorkspace").onclick = () => preview(example, hint, "client")
$("paste").onclick = () => preview("", "Paste the request here. Remove any private details before continuing.")

async function capture(mode) {
  status()
  const reading = mode === "questions"
  const controls = ["selection", "message", "read", "sample", "paste", "sampleWorkspace"].map($)
  controls.forEach(button => button.disabled = true)
  try {
    const [{result}] = await chrome.scripting.executeScript({
      target: {tabId: tab.id},
      func: reading ? readQuestions : captureRequest,
      args: reading ? [WORKSPACE] : [mode, origin, LIMIT]
    })
    if (result?.error) return status(result.error)
    if (reading) return choose(result.questions)
    if (!validRequest(result?.text)) throw Error()
    preview(result.text, "Remove signatures, private details and old replies.")
  } catch {
    status("This page couldn't be read. Reopen BriefReady on the page you want to use.")
  } finally {
    controls.forEach(button => button.disabled = false)
  }
}

$("download").onclick = async () => {
  if (origin !== WORKSPACE || $("download").disabled) return
  $("download").disabled = $("read").disabled = $("sampleWorkspace").disabled = true
  status()
  try {
    const [{result}] = await chrome.scripting.executeScript({
      target: {tabId: tab.id}, world: "MAIN", func: window.downloadPrivatePdf, args: [WORKSPACE]
    })
    if (result === "closed") return status("Open a generated or saved brief in BriefReady first.")
    if (result === "dialog") return status("Close the open dialog in BriefReady and try again.")
    if (result === "quote") return status("Check the highlighted quote against the original request or a client reply.")
    if (result !== "started") throw Error()
    status("PDF download started. Check your browser’s downloads.", true)
  } catch {
    status("Couldn’t start the PDF download. Your brief is still open.")
  } finally {
    $("download").disabled = $("read").disabled = $("sampleWorkspace").disabled = false
  }
}

$("selection").onclick = () => capture("selection")
$("message").onclick = () => capture("message")
$("read").onclick = () => capture("questions")
$("request").oninput = count
$("discard").onclick = () => {
  $("request").value = ""
  show(returnPage)
}
$("open").onclick = async () => {
  const text = $("request").value
  if (!validRequest(text)) return
  $("request").readOnly = $("discard").disabled = $("open").disabled = true
  try {
    const result = await chrome.runtime.sendMessage({action: "open", text, windowId: tab.windowId})
    if (!result?.ok) throw Error()
    $("request").value = ""
    window.close()
  } catch {
    status("Could not open BriefReady. Check your connection and try again.")
    $("request").readOnly = $("discard").disabled = $("open").disabled = false
  }
}

function choose(questions) {
  const checks = []
  function update() {
    status()
    const selected = questions.filter((_, i) => checks[i].checked)
    $("reply").value = replyText(selected)
    $("copy").disabled = !selected.length
  }
  $("choices").replaceChildren()
  for (const question of questions) {
    const label = document.createElement("label")
    const check = document.createElement("input")
    check.type = "checkbox"
    check.checked = false
    check.onchange = update
    checks.push(check)
    const text = document.createElement("span")
    text.textContent = question
    label.append(check, text)
    $("choices").append(label)
  }
  show("draft")
  update()
  checks[0]?.focus()
}

$("back").onclick = () => {
  $("choices").replaceChildren()
  $("reply").value = ""
  show("client")
}
$("copy").onclick = async () => {
  if (!$("reply").value) return
  try {
    await navigator.clipboard.writeText($("reply").value)
    status("Copied. Return to your email and paste the reply.", true)
  } catch {
    $("reply").focus()
    $("reply").select()
    status("Press Ctrl+C or Command+C to copy the selected reply.")
  }
}
init()
