// Contact client only consumes the questions field. The source, notes and title stay private.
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

