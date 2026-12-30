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
  assert.deepEqual(manifest.content_scripts.flatMap(c => c.matches), [site + "/*"])
  assert.equal(manifest.host_permissions, undefined)
  assert.equal(manifest.externally_connectable, undefined)
  assert.equal(vm.runInNewContext(config + "\nWORKSPACE"), site)
  assert.equal(vm.runInNewContext(config + "\nLIMIT"), 12000)
  for (const file of ["worker.js","workspace.js","capture.js","popup.js"]) {
    assert.doesNotMatch(src(file), /fetch\(|XMLHttpRequest|innerHTML|mailto:|#capture=|storage\.(sync|local)/)
  }
})

function popup(url) {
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
