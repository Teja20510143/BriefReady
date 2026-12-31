// The same self-contained export runs from the editor and from the popup.
// Chrome serializes the function for popup clicks, including on already open tabs.
;(function attach(exportPdf) {
  if (location.protocol === "chrome-extension:") {
    window.downloadPrivatePdf = exportPdf
    return
  }
  if (window !== window.top || location.pathname !== "/") return
  const button = document.getElementById("downloadBrief")
  if (!button || typeof window.payload !== "function" || typeof window.notify !== "function") return
  const origin = location.origin
  button.addEventListener("click", async event => {
    if (!event.isTrusted || button.disabled) return
    // Only the freelancer button. Suppress the older handler's second POST and print prompt.
    event.preventDefault()
    event.stopImmediatePropagation()
    button.disabled = true
    try {
      const result = await exportPdf(origin, true)
      if (result === "closed" || document.body.hidden) return
      const notices = {
        started: "PDF download started.",
        quote: "Check the highlighted source quote before downloading.",
        invalid: "Check your brief fields before downloading.",
        dialog: "Close the open dialog first.",
        denied: "Check your sign-in before downloading."
      }
      window.notify(notices[result] || "Couldn’t create the PDF. Your brief is still open.")
    } finally {
      button.disabled = false
    }
  }, true)
})(async function exportPdf(expectedOrigin, useServer = false) {
  const current = () => document.querySelector("#desk:not([hidden]) #editor:not([hidden]) #section-confirmed")
  if (window !== window.top || location.origin !== expectedOrigin || location.pathname !== "/" ||
      document.body.hidden) return "closed"
  const section = current()
  if (!section) return "closed"
  if (document.querySelector("dialog[open]")) return "dialog"
  if (typeof window.payload !== "function") return "unavailable"

  let brief
  try {
    brief = structuredClone(window.payload())
  } catch {
    return "quote"
  }

  // The on-page action keeps the original authenticated export. The toolbar
  // action stays local, and the fallback never sends a second copy anywhere.
  let file
  if (useServer && typeof window.sessionRequest === "function") {
    try {
      const response = await window.sessionRequest("/api/briefs/pdf", {
        method: "POST", headers: {"Content-Type":"application/json","X-BriefReady":"1"},
        body: JSON.stringify(brief), signal: AbortSignal.timeout(15000)
      })
      if (response.status === 401 || response.status === 403) return "denied"
      if (response.status >= 400 && response.status < 500) {
        const error = await response.json().catch(() => null)
        if (response.status !== 422 || error?.detail !== "browser_print") return "invalid"
      }
      if (response.ok && /^application\/pdf\b/i.test(response.headers.get("content-type") || "")) {
        const candidate = await response.blob()
        if (await candidate.slice(0, 5).text() === "%PDF-" &&
            (await candidate.slice(-1024).text()).includes("%%EOF")) file = candidate
      }
    } catch {
      // sessionRequest hides the workspace on sign-out. Check it again below.
    }
  }
  if (document.body.hidden || current() !== section || location.origin !== expectedOrigin ||
      location.pathname !== "/") return "closed"
  try {
    if (!file) file = localPdf(brief)
    const url = URL.createObjectURL(file)
    const link = document.createElement("a")
    link.download = "freelancer-brief.pdf"
    link.href = url
    try {
      link.click()
    } finally {
      setTimeout(() => URL.revokeObjectURL(url), 60000)
    }
    return "started"
  } catch {
    return "unavailable"
  }

  // A4 fallback for long, multiline requests and unsupported server fonts.
  // Only fixed PDF instructions, numbers and hex-encoded text enter the streams.
  function localPdf(data) {
    const ink = "#191d2b", red = "#ba1436", muted = "#4c5469", rule = "#dce0e8"
    const canvas = document.createElement("canvas")
    const ctx = canvas.getContext("2d")
    const objects = [null, null, null]
    const pages = []
    const add = object => objects.push(object) - 1
    const regular = add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    const bold = add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    const rgb = color => color.slice(1).match(/../g).map(s => (parseInt(s,16)/255).toFixed(3)).join(" ")
    const hex = n => n.toString(16).padStart(2,"0")
    const special = "€\0‚ƒ„…†‡ˆ‰Š‹Œ\0Ž\0\0‘’“”•–—˜™š›œ\0žŸ"
    const graphemes = new Intl.Segmenter(undefined, {granularity:"grapheme"})
    const font = (size, strong) => (strong ? "bold " : "") + size +
      'px Arial, "Liberation Sans", "Noto Sans", "Noto Sans Devanagari", "Noto Sans Telugu", sans-serif'
    const num = n => String(n).padStart(2,"0")
    let ops, images, y
    function bar(x, top, width, height, color) {
      ops.push(rgb(color) + " rg " + [x,842-top-height,width,height].join(" ") + " re f")
    }
    function draw(str, x, baseline, size, strong=false, color=ink) {
      let encoded = ""
      for (const char of str) {
        const code = char.charCodeAt(0)
        if ((code >= 32 && code <= 126) || (code >= 160 && code <= 255)) encoded += hex(code)
        else if (code && special.includes(char)) encoded += hex(128+special.indexOf(char))
        else return drawUnicode(str,x,baseline,size,strong,color)
      }
      ops.push(rgb(color)+" rg BT /"+(strong?"F2":"F1")+" "+size+" Tf "+x+" "+(842-baseline)+" Td <"+encoded+"> Tj ET")
    }
    // Keep ordinary lines selectable. For other scripts use the device's own
    // shaping and font fallback, with Unicode replacement text for PDF readers.
    function drawUnicode(str,x,baseline,size,strong,color) {
      const height = Math.ceil(size*1.65)
      const width = 551-x
      const image = document.createElement("canvas")
      image.width = width*3
      image.height = height*3
      const pen = image.getContext("2d")
      pen.scale(3,3)
      pen.fillStyle = "white"
      pen.fillRect(0,0,width,height)
      pen.fillStyle = color
      pen.font = font(size,strong)
      pen.textAlign = "left"
      pen.fillText(str,1,size*1.18,width-2)
      const bytes = Uint8Array.from(atob(image.toDataURL("image/jpeg",0.96).split(",")[1]), c=>c.charCodeAt(0))
      const id = add(new Blob(["<< /Type /XObject /Subtype /Image /Width "+image.width+" /Height "+image.height+
        " /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length "+bytes.length+" >>\nstream\n",bytes,"\nendstream"]))
      images.push("/I"+id+" "+id+" 0 R")
      const utf16 = str.split("").map(c=>c.charCodeAt(0).toString(16).padStart(4,"0")).join("")
      ops.push("/Span << /ActualText <FEFF"+utf16+"> >> BDC q "+width+" 0 0 "+height+" "+x+" "+
        (842-baseline-height+size*1.18).toFixed(2)+" cm /I"+id+" Do Q EMC")
    }
    function endPage() {
      const stream = ops.join("\n")+"\n"
      const content = add("<< /Length "+stream.length+" >>\nstream\n"+stream+"endstream")
      const resources = "<< /Font << /F1 "+regular+" 0 R /F2 "+bold+" 0 R >> /XObject << "+images.join(" ")+" >> >>"
      pages.push(add("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources "+resources+" /Contents "+content+" 0 R >>"))
    }
    function newPage() {
      if (ops) endPage()
      ops = []
      images = []
      y = 78
      draw("Brief",44,43,17,true)
      draw("Ready",82,43,17,true,red)
      draw("FREELANCER COPY   /   PRIVATE",418,42,8,true,red)
      bar(44,56,507,0.8,rule)
      bar(44,794,507,0.8,rule)
      draw("Working brief    /    Confirm open decisions with the client before committing.",44,811,8,false,muted)
      draw(num(pages.length+1),535,811,9,true,muted)
    }
    function room(height) {
      if (y+height>779) newPage()
    }
    function text(value,{size=10.5,strong=false,color=ink,indent=0,after=6,keep=0}={}) {
      ctx.font = font(size,strong)
      const fits = s => ctx.measureText(s).width <= 493-indent
      const leading = Math.round(size*1.43)
      function put(s) {
        room(leading)
        draw(s,44+indent,y+size,size,strong,color)
        y += leading
      }
      room(leading+keep)
      for (const paragraph of String(value).replace(/\r\n?/g,"\n").split("\n")) {
        if (!paragraph.trim()) { y+=7; continue }
        let line=""
        for (const word of paragraph.trim().split(/\s+/u)) {
          const next = line ? line+" "+word : word
          if (fits(next)) { line=next; continue }
          if (line) put(line)
          line=""
          if (fits(word)) { line=word; continue }
          for (const {segment} of graphemes.segment(word)) {
            if (line && !fits(line+segment)) { put(line); line="" }
            line+=segment
          }
        }
        if (line) put(line)
      }
      y+=after
    }
    function heading(n,label) {
      room(81)
      y+=10
      text(num(n)+"   /   "+label,{size:13,strong:true,color:red,after:8,keep:20})
    }
    function evidence(items) {
      if (!items.length) text("No items recorded.",{color:muted})
      for (const item of items) {
        const from = data.source.includes(item.quote) ? "Original request" :
          "Reply "+(data.replies.findIndex(s=>s.includes(item.quote))+1)
        if (item.note !== item.quote) text(item.note,{strong:true,after:2,keep:16})
        text(from+'   /   “'+item.quote+'”',{size:10,color:muted,indent:item.note===item.quote?0:12,after:9})
      }
    }
    const d = data.draft
    newPage()
    text(data.title || "Project brief",{size:22,strong:true,after:12})
    room(58)
    bar(44,y,507,48,"#f3f4f8")
    const summary = [[d.confirmed,"Confirmed items"],[d.missing,"Open decisions"],[d.questions,"Client questions"]]
    summary.forEach(([items,label],i)=>{
      draw(String(items.length),57+i*169,y+21,15,true)
      draw(label,57+i*169,y+36,9,false,muted)
    })
    y+=58
    heading(1,"Confirmed scope and evidence")
    evidence(d.confirmed)
    heading(2,"Wording to clarify")
    evidence(d.unclear)
    heading(3,"Open decisions")
    if (!d.missing.length) text("No open decisions recorded.",{color:muted})
    d.missing.forEach(item=>text("[  ]   "+item))
    heading(4,"Suggested work plan")
    text("Confirm these proposed steps and deliverables with the client.",{color:muted})
    if (d.unclear.length || d.questions.length || d.missing.length) text("[  ]   Record the client’s answers before estimating the work.")
    if (d.confirmed.length) text("[  ]   Agree on how to test each confirmed requirement.")
    if (d.proposed.length) text("Deliverables checklist",{strong:true,keep:18})
    d.proposed.forEach(item=>text((item.done ? "[x]   " : "[  ]   ")+item.title))
    text("[  ]   Review the completed work with the client against the agreed scope.")
    heading(5,"Clarification questions")
    if (!d.questions.length) text("No questions recorded.",{color:muted})
    d.questions.forEach((q,i)=>text(num(i+1)+"   "+q))
    heading(6,"Original client request")
    text(data.source)
    let n=7
    if (data.translation) {
      heading(n++,"Working translation / "+data.translation.language)
      text(data.translation.text)
    }
    data.replies.forEach((reply,i)=>{heading(n++,"Client reply "+(i+1));text(reply)})
    endPage()

    objects[1] = "<< /Type /Catalog /Pages 2 0 R >>"
    objects[2] = "<< /Type /Pages /Kids ["+pages.map(id=>id+" 0 R").join(" ")+"] /Count "+pages.length+" >>"
    const parts = ["%PDF-1.7\n"]
    let offset = parts[0].length
    const index = ["0000000000 65535 f "]
    for (let id=1;id<objects.length;id++) {
      index.push(String(offset).padStart(10,"0")+" 00000 n ")
      const block = new Blob([id+" 0 obj\n",objects[id],"\nendobj\n"])
      parts.push(block)
      offset+=block.size
    }
    parts.push("xref\n0 "+objects.length+"\n"+index.join("\n")+"\ntrailer\n<< /Size "+
      objects.length+" /Root 1 0 R >>\nstartxref\n"+offset+"\n%%EOF\n")
    return new Blob(parts,{type:"application/pdf"})
  }
})
