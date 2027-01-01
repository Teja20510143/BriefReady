const test = require("node:test")
const assert = require("node:assert/strict")
const fs = require("node:fs")
const path = require("node:path")
const vm = require("node:vm")
const src = file => fs.readFileSync(path.join(__dirname, "..", file), "utf8")
const site = "https://briefready-b1uj.onrender.com"
const gmail = "https://mail.google.com"
const outlook = "https://outlook.office.com"
const config = src("config.js")
const capture = src("capture.js")

test("MV3 only runs persistently on the workspace, with no mailbox or send permissions", () => {
  const manifest = JSON.parse(src("manifest.json"))
  assert.equal(manifest.manifest_version, 3)
  assert.deepEqual(manifest.permissions.sort(), ["activeTab","alarms","scripting","storage"])
  for (const script of manifest.content_scripts) {
    assert.deepEqual(script.matches, [site + "/*"])
    assert.ok(!script.all_frames)
  }
  assert.deepEqual(manifest.content_scripts.map(c=>[c.world || "ISOLATED", ...c.js]),
    [["ISOLATED","recovery.js","workspace.js"],["MAIN","pdf-fallback.js"]])
  assert.equal(manifest.host_permissions, undefined)
  assert.equal(manifest.externally_connectable, undefined)
  assert.equal(vm.runInNewContext(config + "\nWORKSPACE"), site)
  assert.equal(vm.runInNewContext(config + "\nLIMIT"), 12000)
  for (const file of ["worker.js","workspace.js","capture.js","popup.js","pdf-fallback.js"]) {
    assert.doesNotMatch(src(file), /fetch\(|XMLHttpRequest|innerHTML|mailto:|#capture=|storage\.(sync|local)/)
  }
})

function popup(url, execute) {
  const elements = new Map()
  const element = id => {
    if (!elements.has(id)) elements.set(id, {id, value:"", classList:{toggle(){},add(){}},focus(){}})
    return elements.get(id)
  }
  const reads = [], sends = []
  const chrome = {
    tabs:{query:async () => [{id:1, url, windowId:5}]},
    scripting:{executeScript:async info => {
      reads.push(info.args)
      if (execute) return execute(info)
      return [{result:{text:"Original email"}}]
    }},
    runtime:{sendMessage:async message => {sends.push(message); return {ok:true}}}
  }
  const document = {getElementById:element, querySelectorAll:() => ["start","preview","client","draft"].map(element)}
  const ready = vm.runInNewContext([config,capture,src("pdf-fallback.js"),src("popup.js")].join("\n"), {chrome,document,URL,location:{protocol:"chrome-extension:"},window:{close(){}}})
  return {ready,reads,sends,element}
}

test("opening the popup does not read email, and only the edited text travels on approval", async () => {
  const {ready,reads,sends,element} = popup(gmail + "/mail/u/0")
  await ready
  assert.equal(reads.length, 0)
  await element("message").onclick()
  assert.equal(reads[0][0], "message")
  assert.equal(element("request").value, "Original email")
  assert.equal(sends.length, 0)
  element("discard").onclick()
  assert.equal(element("request").value, "")
  await element("selection").onclick()
  assert.equal(reads[1][0], "selection")
  element("request").value = "Reviewed excerpt"
  await element("open").onclick()
  assert.equal(sends.length, 1)
  assert.equal(sends[0].text, "Reviewed excerpt")
  assert.equal(element("request").value, "")
})

function pdfEditor(respond) {
  const requests=[], files=[], notices=[], actions=[]
  let click, section={}
  const button={disabled:false, addEventListener(type, fn, capture){
    assert.equal(type,"click")
    assert.equal(capture,true)
    click=fn
  }}
  const source=("Our private request for a bakery.\n\n").repeat(160)+"End of message"
  const brief={title:"Fresh draft",source,translation:null,replies:["One answer"],
    draft:{confirmed:[{note:"A bakery",quote:"bakery"}],unclear:[],missing:["Budget"],
      proposed:[{title:"Wireframes",done:true}],questions:["When do you need it?"]}}
  const window={
    payload:()=>{actions.push("payload"); return brief},
    notify:message=>notices.push(message),
    sessionRequest:async (...args)=>{requests.push(args); return respond?.()},
    confirm(){actions.push("confirm")},
    print(){actions.push("print")}
  }
  window.top=window
  const document={
    body:{hidden:false},
    querySelector:s=>s.includes("#section-confirmed") ? section : null,
    getElementById:id=>id==="downloadBrief"?button:null,
    createElement(tag) {
      if (tag==="canvas") return {getContext:()=>({measureText:s=>({width:s.length*6})})}
      assert.equal(tag,"a")
      return {click(){actions.push([this.download,this.href])}}
    }
  }
  const context={window,document,location:new URL(site),structuredClone,AbortSignal,Blob,
    URL:{createObjectURL:b=>{files.push(b);return "blob:private"}},setTimeout(){}}
  vm.runInNewContext(src("pdf-fallback.js"),context)
  return {brief,context,requests,files,notices,actions,button,
    switchBrief(){section={}},
    click: (isTrusted=true)=>click({isTrusted,preventDefault(){},stopImmediatePropagation(){}})}
}
const pdfResponse=body=>new Response(body,{headers:{"Content-Type":"application/pdf"}})
test("one trusted click reuses a healthy server PDF without a confirmation or another POST",async()=>{
  const pdf="%PDF-1.4\nserver fixture\n%%EOF"
  const p=pdfEditor(()=>pdfResponse(pdf))
  assert.equal(p.actions.length,0)
  await p.click(false)
  assert.equal(p.actions.length,0)
  await p.click()
  assert.deepEqual(p.actions,["payload",["freelancer-brief.pdf","blob:private"]])
  assert.equal(p.requests.length,1)
  assert.equal(p.requests[0][0],"/api/briefs/pdf")
  assert.equal(p.requests[0][1].method,"POST")
  assert.deepEqual(JSON.parse(p.requests[0][1].body),p.brief)
  assert.equal(await p.files[0].text(),pdf)
  assert.equal(p.button.disabled,false)
})
test("a 500, network error, browser font request or corrupt download produces a complete local PDF",async()=>{
  for (const response of [
    ()=>new Response("Internal Server Error",{status:500}),
    ()=>new Response("<html>maintenance</html>"),
    ()=>{throw Error("network unavailable")},
    ()=>Response.json({detail:"browser_print"},{status:422}),
    ()=>pdfResponse("%PDF-1.4\ntruncated")
  ]) {
    const p=pdfEditor(response)
    await p.click()
    assert.equal(p.requests.length,1)
    assert.deepEqual(p.actions,["payload",["freelancer-brief.pdf","blob:private"]])
    assert.equal(p.files.length,1)
    assert.equal(p.files[0].type,"application/pdf")
    const pdf=await p.files[0].text()
    assert.match(pdf,/^%PDF-1.7/)
    assert.match(pdf,/%%EOF\s*$/)
    assert.ok(pdf.match(/\/Type \/Page /g).length > 1)
    const xref=Number(pdf.match(/startxref\n(\d+)/)[1])
    assert.equal(pdf.slice(xref,xref+4),"xref")
    const strings=Array.from(pdf.matchAll(/<([a-f0-9]+)> Tj/g),m=>Buffer.from(m[1],"hex").toString("latin1")).join("\n")
    for(const t of ["Fresh draft","End of message","One answer","Budget","Wireframes","When do you need it?","Suggested work plan"]) {
      assert.ok(strings.includes(t))
    }
    assert.equal(strings.match(/Our private request/g).length,160)
  }
})
test("sign-in failures, invalid fields and quotes do not download or expose the request",async()=>{
  for(const status of [401,403,422]) {
    const p=pdfEditor(()=>Response.json({detail:"confidential data"},{status}))
    await p.click()
    assert.equal(p.files.length,0)
    assert.equal(p.button.disabled,false)
    assert.doesNotMatch(p.notices.join(" " ),/confidential/)
  }
  const p=pdfEditor()
  p.context.window.payload=()=>{throw Error("confidential quote")}
  await p.click()
  assert.equal(p.requests.length,0)
  assert.equal(p.files.length,0)
  assert.doesNotMatch(p.notices[0],/confidential/)
})
test("ignore duplicate clicks and never download after a brief switch or sign-out",async()=>{
  for (const change of [p=>p.switchBrief(),p=>p.context.document.body.hidden=true]) {
    let finish
    const p=pdfEditor(()=>new Promise(resolve=>{finish=resolve}))
    const first=p.click()
    assert.equal(p.button.disabled,true)
    await p.click()
    assert.equal(p.requests.length,1)
    change(p)
    finish(new Response("Internal Server Error",{status:500}))
    await first
    assert.equal(p.files.length,0)
    assert.equal(p.button.disabled,false)
  }
})
async function toolbarDownload(context) {
  let call, result
  const p=popup(site,async info=>{
    call=info
    result=await vm.runInNewContext("("+info.func.toString()+")",context)(...info.args)
    return [{result}]
  })
  await p.ready
  assert.equal(p.reads.length,0)
  await p.element("download").onclick()
  return {...p,call,result}
}
test("the toolbar downloads directly on an open tab without the server or a reply",async()=>{
  const page=pdfEditor()
  const p=await toolbarDownload(page.context)
  assert.equal(p.call.world,"MAIN")
  assert.equal(p.call.target.tabId,1)
  assert.deepEqual([...p.call.args],[site])
  assert.equal(p.result,"started")
  assert.equal(page.files.length,1)
  assert.deepEqual(page.actions,["payload",["freelancer-brief.pdf","blob:private"]])
  assert.equal(page.requests.length,0)
  assert.equal(p.sends.length,0)
  assert.equal(p.element("reply").value,"")
  assert.match(p.element("msg").textContent,/download started/)
  assert.equal(p.element("download").disabled,false)
  assert.equal(p.element("read").disabled,false)
})
test("toolbar ignores email, frames, other routes, hidden editors and open dialogs",async()=>{
  const mail=popup(gmail)
  await mail.ready
  await mail.element("download").onclick()
  assert.equal(mail.reads.length,0)
  for(const change of [
    ctx=>ctx.location=new URL(gmail),ctx=>ctx.location=new URL(site+"/other"),
    ctx=>ctx.window.top={},ctx=>ctx.document.body.hidden=true,
    ctx=>ctx.document.querySelector=()=>null,ctx=>ctx.document.querySelector=()=>true
  ]) {
    const page=pdfEditor()
    change(page.context)
    const p=await toolbarDownload(page.context)
    assert.notEqual(p.result,"started")
    assert.equal(page.actions.length,0)
    assert.equal(page.files.length,0)
  }
})

function fixture(origin, document, selection) {
  const context = {location:new URL(origin), document, window:{getSelection:() => selection},
    getComputedStyle:el => ({display:el.display || "block",visibility:"visible",opacity:"1"})}
  vm.runInNewContext(capture, context)
  return context
}
test("selection rejects a page change, input fields, empty or oversized text", () => {
  const page = "https://mail.example.org"
  const select = (value, doc={}) => fixture(page, doc, value).captureRequest("selection", page, 12000)
  assert.equal(select("  Request  ").text, "Request")
  assert.ok(select("   ").error)
  assert.ok(select("s".repeat(12001)).error)
  assert.ok(select("draft", {activeElement:{matches:()=>true}}).error)
  assert.ok(fixture(page, {}, "changed").captureRequest("selection", gmail, 12000).error)
  assert.ok(fixture(page, {}).captureRequest("message", page, 12000).error)
})

const text = data => ({nodeType:3, data})
function el(tag, ...childNodes) {
  return {nodeType:1, childNodes, closest:()=>null, getClientRects:()=>[{}],
    contains:child=>childNodes.includes(child), matches:s=>s.split(/,\s*/).includes(tag)}
}
function read(origin, ...bodies) {
  const document = {querySelectorAll:s => {
    assert.ok(s.includes(origin === gmail ? ".a3s" : "messageBody"))
    return bodies
  }}
  return fixture(origin, document).captureRequest("message", origin, 12000)
}
test("Gmail excludes hidden text, controls, known signatures, and quoted history", () => {
  const hidden = {...el("div", text("hidden")), display:"none"}
  const body = el("div", text("A new "), el("b", text("project")), hidden,
    el(".gmail_quote", text("old")), el(".gmail_signature", text("signature")),
    el("button", text("action")), el("blockquote", text("reply")))
  assert.equal(read(gmail, body).text, "A new project")
  assert.ok(read(gmail, body, el("div",text("another"))).error)
  assert.ok(read(gmail).error)
  assert.ok(read(gmail,el("div",text("x".repeat(12001)))).error)
})
test("Outlook stops before quoted replies and refuses multiple visible bodies", () => {
  const body = el("div", text("Latest"), el("#divRplyFwdMsg"), text("Previous"))
  assert.equal(read(outlook, el("div",body), body).text, "Latest")
  assert.ok(read(outlook, body, el("div",text("Other email"))).error)
})

test("the client preview uses only question rows, with an empty initial choice", () => {
  const page = fixture(site, {
    querySelector:s=>s === "#desk:not([hidden]) #editor:not([hidden])",
    querySelectorAll:s=>s === "#editor #section-questions .row textarea" ?
      [{value:" When? "},{value:"Which city?"},{value:" "}] : [{value:"PRIVATE WORK PLAN"}]
  })
  const {questions} = page.readQuestions(site)
  assert.deepEqual([...questions], ["When?","Which city?"])
  assert.equal(page.replyText([]), "")
  const reply = page.replyText([questions[1]])
  assert.match(reply, /^Hello,[\s\S]+1\. Which city\?[\s\S]+Best regards,$/)
  assert.doesNotMatch(reply, /PRIVATE|When\?/)
  assert.ok(page.readQuestions(gmail).error)
  assert.ok(fixture(site,{querySelector:()=>null}).readQuestions(site).error)
})
test("contact dialog respects unchecked rows and never falls back to the brief", () => {
  const checked = []
  const dialog = {querySelectorAll:s=>{assert.match(s,/:checked$/);return checked}}
  const page = fixture(site, {querySelector:s=>s === "#mailDialog[open]" ? dialog : true})
  assert.ok(page.readQuestions(site).error)
  checked.push({closest:()=>({querySelector:()=>({textContent:"Which format?"})})})
  assert.deepEqual([...page.readQuestions(site).questions], ["Which format?"])
})

function worker() {
  let next = 10, now = 10000, listener, removed, alarm
  const storage = new Map(), alarms = new Map(), urls = []
  const chrome = {
    runtime:{id:"test", getURL:p=>"chrome-extension://test/" + p, onMessage:{addListener:fn=>listener=fn}},
    storage:{session:{
      set:async obj=>Object.entries(obj).forEach(([key,v])=>storage.set(key,v)),
      get:async key=>({[key]:storage.get(key)}), remove:async key=>storage.delete(key)
    }},
    tabs:{
      onRemoved:{addListener:fn=>removed=fn},
      create:async opts=>{urls.push(opts.url);return {id:next++}},
      update:async (_,opts)=>urls.push(opts.url)
    },
    alarms:{create:async (key,opts)=>alarms.set(key,opts.when), clear:async key=>alarms.delete(key),
      onAlarm:{addListener:fn=>alarm=fn}}
  }
  const scope = vm.createContext({chrome,URL,Date:{now:()=>now},
    importScripts:file=>vm.runInContext(src(file), scope)})
  vm.runInContext(src("worker.js"), scope)
  function send(message, sender) {
    return new Promise(resolve => {
      if (listener(message, {id:"test", ...sender}, resolve) !== true) resolve(undefined)
    })
  }
  const open = text=>send({action:"open",text,windowId:2}, {url:chrome.runtime.getURL("popup.html")})
  const request = (action,id=10,override={})=>send({action},{tab:{id},frameId:0,url:site+"/",...override})
  return {storage,alarms,urls,open,request,removed,alarm,chrome,expire:()=>{now+=600001}}
}
test("handoff uses a clean URL and one destination tab, and tolerates two simultaneous takes", async () => {
  const w = worker()
  assert.equal(await w.open(""), undefined)
  assert.ok((await w.open("Client A")).ok)
  assert.deepEqual(w.urls, ["about:blank",site+"/"])
  assert.equal(w.alarms.size, 1)
  assert.equal((await w.request("status")).text, undefined)
  assert.equal((await w.request("take",11)).ok, false)
  for (const sender of [{id:"other"},{frameId:1},{url:gmail},{url:site+"/other"},{url:site+".example.org/"}])
    assert.equal(await w.request("take",10,sender), undefined)
  await w.open("Client B")
  const results = await Promise.all([w.request("take"),w.request("take")])
  assert.equal(results.filter(r=>r.text==="Client A").length, 1)
  assert.equal((await w.request("take",11)).text, "Client B")
  assert.equal(w.storage.size, 0)
  assert.equal(w.alarms.size, 0)
})
test("an expired request cannot be read even if the cleanup alarm was delayed", async () => {
  const w = worker()
  await w.open("expires")
  w.expire()
  assert.equal((await w.request("take")).ok,false)
  assert.equal(w.storage.size, 0)
})
test("discard, tab close, alarm and navigation errors remove pending content", async () => {
  const w = worker()
  await w.open("discard")
  await w.request("discard")
  await w.open("close")
  w.removed(11)
  await w.open("alarm")
  w.alarm({name:[...w.alarms.keys()][0]})
  w.chrome.tabs.update=async()=>{throw Error("closed")}
  assert.equal((await w.open("failed tab")).ok, false)
  assert.equal(w.storage.size,0)
  assert.equal(w.alarms.size,0)
})

async function workspace(login) {
  const actions = [], buttons = [], events = []
  const source = {value:"", focus(){}, dispatchEvent:event=>events.push(event.type)}
  const desk = {prepend(){}}
  const fields = login ? {auth:desk} : {desk,composer:{},source}
  const document = {
    getElementById:id=>fields[id],
    createElement:tag=>{
      const node = {setAttribute(){}, append(){}, remove(){}}
      if (tag === "button") buttons.push(node)
      return node
    }
  }
  const window = {}
  window.top = window
  const chrome = {runtime:{sendMessage:async ({action})=>{
    actions.push(action)
    return action==="status" ? {ok:true,expires:Date.now()+600000} : {ok:true,text:"Client request"}
  }}}
  await vm.runInNewContext(src("workspace.js"), {location:new URL(site),document,window,chrome,Event,
    setTimeout(){}, clearTimeout(){}})
  return {source,actions,events,buttons}
}
test("the signed-out page only offers discard and never takes the email", async () => {
  const {buttons,actions} = await workspace(true)
  assert.deepEqual(actions,["status"])
  assert.equal(buttons[0].onclick, undefined)
  await buttons[1].onclick()
  assert.deepEqual(actions,["status","discard"])
})
test("insert waits for a deliberate click and leaves existing work untouched", async () => {
  const {source,buttons,actions,events} = await workspace(false)
  const [insert] = buttons
  source.value = "Existing draft"
  await insert.onclick()
  assert.equal(source.value,"Existing draft")
  assert.deepEqual(actions,["status"])
  source.value = ""
  await insert.onclick()
  assert.equal(source.value,"Client request")
  assert.deepEqual(actions,["status","take"])
  assert.deepEqual(events,["input"])
})

test("sample works without a mailbox or page access, including on the extensions page", async () => {
  for (const url of [gmail + "/", "chrome://extensions/", "edge://extensions/", undefined]) {
    const {ready, element, reads, sends} = popup(url)
    await ready
    assert.equal(element("sample").disabled, false)
    element("sample").onclick()
    assert.equal(element("preview").hidden, false)
    assert.match(element("request").value, /bakery with online ordering/)
    assert.equal(reads.length, 0)
    assert.equal(sends.length, 0)
    element("request").value = "Reviewed sample"
    await element("open").onclick()
    assert.equal(sends[0].text, "Reviewed sample")
    assert.equal(sends[0].windowId, 5)
    assert.equal(reads.length, 0)
  }
})

test("sample on an open brief returns to the private tools on discard", async () => {
  const {ready,element,reads,sends} = popup(site + "/")
  await ready
  element("sampleWorkspace").onclick()
  assert.equal(element("preview").hidden, false)
  element("discard").onclick()
  assert.equal(element("client").hidden, false)
  assert.equal(element("request").value, "")
  assert.equal(reads.length + sends.length, 0)
})

test("manual paste does not read the clipboard or tab and requires a nonempty preview", async () => {
  const {ready,element,reads,sends} = popup("https://example.org")
  await ready
  element("paste").onclick()
  assert.equal(element("request").value, "")
  assert.ok(element("open").disabled)
  await element("open").onclick()
  assert.equal(sends.length, 0)
  element("request").value = "I need a new homepage"
  element("request").oninput()
  assert.equal(element("open").disabled, false)
  await element("open").onclick()
  assert.equal(sends[0].text, "I need a new homepage")
  assert.equal(reads.length, 0)
})

test("the demo request produces traceable evidence and a separate client question", async () => {
  const {ready, element} = popup("https://example.org/")
  await ready
  element("sample").onclick()
  const review = require("../../frontend/static/review.js")
  const {draft, source} = review(element("request").value)
  assert.ok(draft.confirmed.some(item => item.quote === "online ordering"))
  assert.ok(draft.unclear.some(item => item.quote === "soon"))
  assert.ok(draft.missing.includes("Budget range"))
  assert.ok(draft.proposed.length)
  const question = draft.questions.find(item => item.includes("exact date"))
  assert.ok(question)
  const reply = vm.runInNewContext(capture+"\nreplyText([question])", {question})
  assert.ok(reply.includes(question))
  assert.ok(!reply.includes(source))
  assert.doesNotMatch(reply, /online ordering|[Bb]udget|[Ww]ebsite layout/)
})

function gateway(status, {path="/", editor=false, failed=false}={}) {
  const log = {calls: [], opened: [], failed}
  let now = 1000, stored
  const window = {addEventListener() {}}
  window.top = window
  const location = new URL(site+path)
  location.replace = url => log.opened.push(url)
  const scope = {
    window, location, AbortSignal,
    Date:{now:()=>now}, setTimeout(fn,ms){now+=ms; fn()},
    document:{querySelector:()=>editor, body:{prepend(){}}, createElement(tag) {
      const el = {append(){}, setAttribute(){}}
      if (tag==="button") log.button=el
      return el
    }},
    performance:{getEntriesByType:()=>[{responseStatus:status}]},
    sessionStorage:{getItem:()=>stored, setItem:(key,value)=>{stored=value}},
    async fetch(url,options) {
      log.calls.push({url,options})
      return {ok:true, json:async()=>log.failed? {}:{status:"ok",application:"BriefReady"}}
    }
  }
  log.open = async () => {
    vm.runInNewContext(config + "\n" + src("recovery.js"),{...scope})
    await new Promise(resolve=>setImmediate(resolve))
  }
  return log
}
test("gateway recovery is restricted to the homepage and stops on a repeated 502", async()=>{
  for (const code of [502,503,504]) {
    const log=gateway(code,{path:"/?utm_source=sample"})
    await log.open()
    await log.open()
    assert.deepEqual(log.opened,[site+"/?utm_source=sample"])
    assert.equal(log.calls.length,1)
    const {url,options}=log.calls[0]
    assert.equal(url,"/health")
    assert.equal(options.credentials,"omit")
    assert.equal(options.method??"GET","GET")
    assert.equal(options.body,undefined)
  }
})
test("recovery leaves successful pages, editors, auth callbacks and unrelated errors alone", async()=>{
  for (const log of [gateway(200),gateway(401),gateway(500),gateway(502,{editor:true}),
      gateway(502,{path:"/oauth/google/callback"}),gateway(503,{path:"/api/briefs"})]) {
    await log.open()
    assert.equal(log.calls.length,0)
    assert.deepEqual(log.opened,[])
  }
})
test("unrecognized health responses time out and permit a manual retry",async()=>{
  const log=gateway(502,{failed:true})
  await log.open()
  assert.ok(log.calls.length>1 && log.calls.length<17)
  assert.deepEqual(log.opened,[])
  assert.equal(log.button.hidden,false)
  log.failed=false
  await log.button.onclick()
  assert.deepEqual(log.opened,[site+"/"])
})
