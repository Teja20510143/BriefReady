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
    [["ISOLATED","workspace.js"],["MAIN","pdf-fallback.js"]])
  assert.equal(manifest.host_permissions, undefined)
  assert.equal(manifest.externally_connectable, undefined)
  assert.equal(vm.runInNewContext(config + "\nWORKSPACE"), site)
  assert.equal(vm.runInNewContext(config + "\nLIMIT"), 12000)
  for (const file of ["worker.js","workspace.js","capture.js","popup.js","pdf-fallback.js"]) {
    assert.doesNotMatch(src(file), /fetch\(|XMLHttpRequest|innerHTML|mailto:|#capture=|storage\.(sync|local)/)
  }
})

function legacyEditor({approve=true, updated=false} = {}) {
  let click, listener, timer, section = {}
  const events = []
  const button = {onclick(){}, addEventListener(event, fn, capturePhase){
    assert.equal(event,"click")
    assert.equal(capturePhase,true)
    click = fn
  }}
  const status = {textContent:""}
  const document = {
    body:{hidden:false},
    getElementById:id=>({downloadBrief:button, status, printBrief:{}})[id],
    querySelector:s=>s.includes("#section-confirmed") ? section : null
  }
  class MutationObserver {
    constructor(fn){listener=fn}
    observe(){}
    disconnect(){listener=null}
  }
  const window = {
    notify:text=>status.textContent=text,
    confirm:text=>{assert.match(text,/Save as PDF/); events.push("offer"); return approve},
    payload:()=>{events.push("payload");return {title:"Private edit"}},
    printHandoff:data=>{assert.equal(data.title,"Private edit");events.push("print")}
  }
  window.top=window
  if (updated) window.offerPrivatePrint=()=>{}
  vm.runInNewContext(src("pdf-fallback.js"), {window,document,location:new URL(site),
    MutationObserver, setTimeout:fn=>{timer=fn},clearTimeout:()=>{timer=null}})
  return {
    events, button, status, document,
    watching:()=>!!listener, switchBrief:()=>{section={}}, expire:()=>timer?.(),
    start(isTrusted=true) {
      click?.({isTrusted})
      button.disabled=true
      listener?.([{target:button}])
    },
    finish(message) {
      const changes=[{target:button}]
      if (message!==undefined) {
        status.textContent=message
        changes.push({target:status})
      }
      button.disabled=false
      listener?.(changes)
    }
  }
}
const plainError = `Unexpected token 'I', "Internal S"... is not valid JSON`
test("the legacy PDF button offers one private preview for a plain-text server error", () => {
  const page=legacyEditor()
  page.start()
  assert.deepEqual(page.events,[])
  page.finish(plainError)
  assert.deepEqual(page.events,["offer","payload","print"])
  assert.equal(page.status.textContent,"")
  assert.equal(page.watching(),false)
  page.finish(plainError)
  assert.equal(page.events.length,3)
  const cancel=legacyEditor({approve:false})
  cancel.start()
  cancel.finish(plainError)
  assert.deepEqual(cancel.events,["offer"])
})
test("successful downloads, stale errors, invalid quotes and sign-in keep their usual behavior", () => {
  for (const text of [undefined, "Check the highlighted source quote.", "Please sign in again."]) {
    const page=legacyEditor()
    page.status.textContent=plainError
    page.start()
    page.finish(text)
    assert.deepEqual(page.events,[])
    assert.equal(page.status.textContent,text ?? plainError)
    assert.equal(page.watching(),false)
  }
})
test("no fallback for another brief, a hidden page, a synthetic click or a newer editor", () => {
  for (const action of ["switch","hidden","synthetic","updated","timeout"]) {
    const page=legacyEditor({updated:action==="updated"})
    page.start(action!=="synthetic")
    if(action==="switch")page.switchBrief()
    if(action==="hidden")page.document.hidden=true
    if(action==="timeout")page.expire()
    page.finish(plainError)
    assert.deepEqual(page.events,[])
    assert.equal(page.watching(),false)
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
  const ready = vm.runInNewContext([config,capture,src("popup.js")].join("\n"), {chrome,document,URL,window:{close(){}}})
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

function printPage() {
  const draft = {source:"Confidential client text"}
  const printed = []
  const window = {payload:()=>draft, printHandoff:data=>printed.push(data)}
  window.top = window
  const document = {
    body:{hidden:false},
    querySelector:selector=>selector === "#desk:not([hidden]) #editor:not([hidden])",
    getElementById:id=>id === "printBrief"
  }
  return {context:{window,document,location:new URL(site)}, draft, printed}
}
function runPrint(info, context) {
  // The injected function must work without popup globals or closures.
  return vm.runInNewContext("(" + info.func.toString() + ")", context)(...info.args)
}
async function clickPrint(context) {
  let result
  const p = popup(site, info=>{
    result = runPrint(info, context)
    return [{result}]
  })
  await p.ready
  await p.element("print").onclick()
  return {...p, result}
}
test("private print runs only on click and returns no brief content to the popup", async () => {
  const {context, draft, printed} = printPage()
  let call, result
  const {ready,reads,sends,element} = popup(site + "/", info=>{
    call = info
    result = runPrint(info, context)
    return [{result}]
  })
  await ready
  assert.equal(element("client").hidden, false)
  assert.equal(reads.length, 0)
  await element("print").onclick()
  assert.equal(call.target.tabId, 1)
  assert.equal(call.target.allFrames, undefined)
  assert.equal(call.world, "MAIN")
  assert.deepEqual([...call.args], [site])
  assert.equal(printed.length, 1)
  assert.equal(printed[0], draft)
  assert.equal(result, "opened")
  assert.equal(sends.length, 0)
  assert.equal(element("reply").value, "")
  assert.match(element("msg").textContent, /Save as PDF/)
  assert.equal(element("read").disabled, false)
  assert.equal(element("print").disabled, false)
})
test("private print rejects mail tabs, navigated tabs, frames, sign-in and open dialogs", async () => {
  const mail = popup(gmail)
  await mail.ready
  await mail.element("print").onclick()
  assert.equal(mail.reads.length, 0)
  for (const [change, code] of [
    [ctx=>ctx.location = new URL(gmail), "closed"],
    [ctx=>ctx.location = new URL(site + "/other"), "closed"],
    [ctx=>ctx.window.top = {}, "closed"],
    [ctx=>ctx.document.body.hidden = true, "closed"],
    [ctx=>ctx.document.querySelector = ()=>null, "closed"],
    [ctx=>ctx.document.querySelector = ()=>true, "dialog"],
    [ctx=>ctx.window.printHandoff = undefined, "unavailable"]
  ]) {
    const {context, printed} = printPage()
    change(context)
    let accessed = false
    context.window.payload = ()=>{accessed = true}
    const {result} = await clickPrint(context)
    assert.equal(result, code)
    assert.equal(accessed, false)
    assert.equal(printed.length, 0)
  }
})
test("validation and print errors never expose text or disable subsequent actions", async () => {
  for (const field of ["payload","printHandoff"]) {
    const {context} = printPage()
    context.window[field] = ()=>{throw Error("Confidential quote")}
    const p = await clickPrint(context)
    assert.equal(p.result, field === "payload" ? "quote" : "unavailable")
    assert.doesNotMatch(p.element("msg").textContent, /Confidential/)
    assert.equal(p.element("print").disabled, false)
    assert.equal(p.element("read").disabled, false)
    assert.equal(p.sends.length, 0)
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
