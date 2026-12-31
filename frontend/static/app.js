const labels={confirmed:"Confirmed requirements",unclear:"Unclear wording",missing:"Missing decisions",proposed:"Deliverables checklist",questions:"Client questions"}
let replies=[],translation=null
let me,id=null,draft,source,dirty=false,timer
function notify(t){if($("mailDialog").open){$("mailError").textContent=t;return}$("status").textContent=t;clearTimeout(timer);timer=setTimeout(()=>$("status").textContent="",6500)}
function bind(key,fn,event="click"){
 $(key)["on"+event]=async e=>{
 e.preventDefault()
 const el=$(key)
 el.disabled=true
 try{await fn()}catch(err){notify(err.message)}finally{el.disabled=false}
 }
}
function node(parent,tag,text){
 const n=document.createElement(tag)
 if(text)n.textContent=text
 parent.append(n)
 return n
}
function discard(){return !dirty||confirm("Discard unsaved changes?")}
window.onbeforeunload=e=>{if(dirty){e.preventDefault();e.returnValue=true}}
let leaving = false
function leaveWorkspace(expired) {
 if (leaving) return
 leaving = true
 // Preserve unfinished work for this tab and this same account on timeout.
 if (expired && me?.owner && dirty) {
   try {
     const work = inEditor() ? {title:$("title").value,source,draft,replies,translation} : {source:$("source").value}
     sessionStorage.setItem("reviewPending",JSON.stringify({owner:me.owner,email:me.email,work}))
   } catch { /* Signing out must still work without browser storage. */ }
 }
 dirty = false
 document.body.hidden = true
 location.replace(expired ? "/?signin=expired" : "/")
}
window.addEventListener("sessionexpired", () => leaveWorkspace(true))
window.addEventListener("pageshow", event => { if (event.persisted) leaveWorkspace(false) })
bind("logout",async()=>{
 if(!discard())return
 await api("logout",{})
 try {
   sessionStorage.removeItem("reviewPending")
   sessionStorage.removeItem("pending")
 } catch {}
 leaveWorkspace(false)
})
let edited=false
const quick="Build a modern website quickly."
const examples={
 quick,
 sample:"We need a simple booking app for our yoga studio. Clients should be able to browse classes, book a spot and cancel a reservation. It should work on iOS and Android. Maybe add online payments later. We'd love to launch soon.",
 identity:"We’re opening a coffee shop and need a fresh new logo. It will go on takeaway cups, signs and our social media. We like dark green and cream. Maybe a matching menu design too. Our budget is $800."
}
const sectionInfo={
  confirmed:["Confirmed","check","No explicit requirements identified. Add only what the client said."],
  unclear:["Unclear","unclear","No ambiguous phrases flagged. Review the source for anything missed."],
  missing:["Missing","missing","No open decisions flagged. Check the scope before starting."],
  proposed:["Deliverables","list","Add a proposed deliverable for client review."],
  questions:["Questions","chat","Add a question to clarify the scope."]
}
const icons={"check":"<svg class=\"glyph\" aria-hidden=\"true\" viewBox=\"0 0 24 24\"><path d=\"M21 12a9 9 0 1 1-9-9 9 9 0 0 1 9 9Zm-13 0 3 3 5-6\"/></svg>","unclear":"<svg class=\"glyph\" aria-hidden=\"true\" viewBox=\"0 0 24 24\"><path d=\"m3 19 8-15a1 1 0 0 1 2 0l8 15a1 1 0 0 1-1 2H4a1 1 0 0 1-1-2ZM12 10v4m0 3v.1\"/></svg>","missing":"<svg class=\"glyph\" aria-hidden=\"true\" viewBox=\"0 0 24 24\"><path d=\"M12 3a9 9 0 1 0 9 9M12 3h.1M16 4h.1M19 7h.1M21 11h.1M9 12h6\"/></svg>","list":"<svg class=\"glyph\" aria-hidden=\"true\" viewBox=\"0 0 24 24\"><path d=\"m2 6 2 2 4-5m-6 14 2 2 4-5m4-8h10m-10 11h10\"/></svg>","chat":"<svg class=\"glyph\" aria-hidden=\"true\" viewBox=\"0 0 24 24\"><path d=\"M21 5v11a2 2 0 0 1-2 2H9l-6 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2ZM7 8h10M7 12h6\"/></svg>"}
function library(show) {
 $("library").hidden=!show
 $("savedToggle").setAttribute("aria-expanded",String(show))
}
bind("savedToggle",()=>library($("library").hidden))
document.addEventListener("keydown",e=>{
 if(e.key==="Escape")library(false)
 if((e.ctrlKey||e.metaKey)&&e.key==="Enter"&&e.target===$("source")){
  e.preventDefault();$("analyze").click()
 }
})
document.addEventListener("click",e=>{
 if(!e.target.closest("#savedToggle,#library"))library(false)
})
function setSource(text){
 if($("status").textContent)notify("")
 clearProjectTools()
 const box=$("source")
 if(text!==undefined)box.value=text
 $("counter").textContent=box.value.length.toLocaleString("en-US")+" / 12,000"
 $("clearText").hidden=!box.value
 box.removeAttribute("aria-invalid")
 dirty=!!box.value
}
function startOver(reuse){
 if((edited||(!inEditor()&&dirty)||replies.length)&&!discard())return
 const text=reuse?source:""
 library(false);notify("")
 id=null;edited=false;$("composer").hidden=false;$("editor").hidden=true
 setSource(text);$("source").focus({preventScroll:true});window.scrollTo(0,0)
}
bind("fresh",()=>startOver(false))
bind("newRequest",()=>startOver(false))
bind("editRequest",()=>startOver(true))
bind("clearText",()=>{setSource("");$("source").focus()})
for(const [key,text] of Object.entries(examples))bind(key,()=>{
 if(!Object.values(examples).includes($("source").value)&&!discard())return
 setSource(text);$("source").focus()
})
bind("paste",async()=>{
 if(!discard())return
 let text
 try{text=await navigator.clipboard.readText()}catch{ $("source").focus();throw Error("Paste directly in the box with ⌘V or Ctrl+V.") }
 if(!text.trim()||text.length>12000)throw Error("Copy between 1 and 12,000 characters.")
 setSource(text);$("source").focus()
})
$("source").oninput=()=>setSource()
$("source").addEventListener("paste",e=>{
 const total=$("source").value.length-$("source").selectionEnd+$("source").selectionStart+e.clipboardData.getData("text").length
 if(total>12000){e.preventDefault();notify("That request exceeds 12,000 characters. Paste a shorter selection.")}
})
async function list(){
 const items=await api("briefs")
 $("history").textContent=items.length?"":"No saved briefs yet"
 for(const b of items){
  const btn=node($("history"),"button",b.title)
  node(btn,"span",new Date(b.updated*1000).toLocaleDateString())
  btn.onclick=async()=>{if(discard())try{const v=await api("briefs/"+b.id);openBrief(v,b.id)}catch(e){notify(e.message)}}
 }
}

function openBrief(v,key=null,mode=""){
 clearProjectTools();replies=v.replies||[];translation=v.translation||null;showSources()
 id=key;dirty=!key;edited=false;source=v.source;draft=v.draft
 $("title").value=v.title;$("original").textContent=source
 $("reviewNote").textContent=(mode?mode+" · ":"")+"Edit any item below. Select a quote to see it in context."
 $("composer").hidden=true;$("editor").hidden=false
 library(false);resetContact();$("contactClient").open=false;draw();window.scrollTo(0,0)
 $("newRequest").focus({preventScroll:true})
}
function changed(){dirty=edited=true}
$("title").oninput=changed
function fitField(field){
 if(CSS.supports("field-sizing","content"))return
 field.style.height="auto"
 field.style.height=(field.scrollHeight+3)+"px"
}
function proofMatches(quote){
 return quote.trim()&&[source,...replies].some(part=>part.includes(quote))
}
function draw(){
 updateContactCount()
 $("groups").replaceChildren();$("outline").replaceChildren()
 for(const [k,label] of Object.entries(labels)){
  const [short,icon,empty]=sectionInfo[k]
  const panel=node($("groups"),"article")
  panel.className=k;panel.id="section-"+k
  const items=draft[k],quoted=["confirmed","unclear"].includes(k),proposal=k==="proposed"
  const jump=node($("outline"),"button")
  jump.className=k;jump.innerHTML=icons[icon]
  node(jump,"span",short);node(jump,"span",String(items.length))
  jump.onclick=()=>{panel.scrollIntoView({block:"start"});panel.querySelector("h3").focus({preventScroll:true})}
  const heading=node(panel,"h3")
  heading.tabIndex=-1;heading.innerHTML=icons[icon]
  node(heading,"span",label);node(heading,"span",String(items.length)).className="total"
  if(proposal)node(panel,"p","Proposed · Unconfirmed. Checking an item marks progress only.").className="caption"
  if(!items.length)node(panel,"p",empty).className="caption"
  items.forEach((item,i)=>{
   const row=node(panel,"div");row.className="row"
   let box
   if(proposal){
    box=node(row,"input");box.type="checkbox";box.checked=item.done;box.setAttribute("aria-label","Completed "+item.title)
    box.onchange=()=>{item.done=box.checked;changed()}
   }else if(k==="questions")node(row,"span",String(i+1)+".").className="number"
   else node(row,"span").className="dot"
   const fields=node(row,"div")
   for(const field of quoted?["note","quote"]:[proposal?"title":null]){
    const group=field==="quote"?node(fields,"div"):fields
    if(field==="quote")group.className="evidence"
    const input=node(group,"textarea")
    input.dir="auto";input.rows=1;input.maxLength=1000;input.value=field?item[field]:item
    input.placeholder=field==="quote"?"Paste an exact quote from the request":label
    input.setAttribute("aria-label",(field==="quote"?short+" source quote":label)+" "+(i+1))
    input.oninput=()=>{
     changed()
     if(field)item[field]=input.value;else items[i]=input.value
     if(field==="title")box.setAttribute("aria-label","Completed "+item.title)
     if(k==="questions")updateContactCount()
     if(field==="quote"){
      input.setAttribute("aria-invalid",String(!proofMatches(input.value)))
      if(proofMatches(input.value))highlightEvidence(input.value)
     }
     fitField(input)
    }
    if(field==="quote"){
     input.className="quote"
     input.onfocus=()=>{if(proofMatches(input.value))highlightEvidence(input.value)}
     node(group,"span","Use the exact wording from the original message.").className="quote-error"
    }
    fitField(input)
   }
   const remove=node(row,"button","×");remove.setAttribute("aria-label","Remove "+label+" "+(i+1));remove.title="Remove item"
   remove.onclick=()=>{items.splice(i,1);changed();draw()}
  })
  const add=node(panel,"button","+ Add "+({confirmed:"requirement",unclear:"phrase",missing:"decision",proposed:"deliverable",questions:"question"})[k])
  add.className="add"
  add.onclick=()=>{
   if(items.length>=40)return notify("Maximum 40 items per section")
   items.push(quoted?{note:"",quote:""}:proposal?{title:"",done:false}:"")
   changed();draw()
   const rows=$("section-"+k).querySelectorAll(".row")
   rows[rows.length-1].querySelector("textarea").focus()
  }
 }
}
window.addEventListener("resize",()=>{
 if(!CSS.supports("field-sizing","content"))document.querySelectorAll("#groups textarea").forEach(fitField)
})
async function create(auto){
 const s=$("source").value
 notify("")
 if(!s.trim()){$("source").focus();$("source").setAttribute("aria-invalid","true");throw Error("Paste a client request or try an example first.")}
 const result=reviewRequest(s)
 let mode="Local draft"
 if(!auto){result.draft=emptyDraft();mode="Manual draft"}
 else if(me.email&&me.live){
   try{
    const live=await api("analyze",{source:s})
    if(!live.proposed.length)live.proposed=result.draft.proposed
    result.draft=live;mode="Gemini draft"
   }catch{
    if(leaving)return
    mode="Local draft · Gemini unavailable"
    notify("Gemini couldn’t produce a verified draft. Review the local suggestions below.")
   }
 }
 if($("source").value!==s||$("composer").hidden)return
 openBrief({...result,translation},null,mode)
}
bind("manual",()=>create(false))
bind("analyze",async()=>{
 const text=$("analyze").querySelector("span")
 text.textContent="Reviewing…"
 try{await create(true)}finally{text.textContent="Generate brief"}
})
function payload(){
 const invalid=[...document.querySelectorAll("#groups .quote")].find(field=>!proofMatches(field.value))
 if(invalid){
  invalid.setAttribute("aria-invalid","true");invalid.focus()
  throw Error("Check the highlighted source quote. It must match the request or a client reply.")
 }
 return {title:$("title").value,source,draft,replies,translation}
}
bind("save",async()=>{
 const data=payload(),before=JSON.stringify(data)
 const result=await api(id?"briefs/"+id:"briefs",data,id?"PUT":"POST")
 id=result.id;edited=dirty=before!==JSON.stringify(payload());notify(dirty?"Saved earlier edits. Save again for latest changes.":"Brief saved");await list()
})

bind("copyClose",()=>$("copyPanel").close())
async function copy(text,message="Copied"){
 if(!text.trim())throw Error("Add a question first.")
 try{await navigator.clipboard.writeText(text)}
 catch{
  const area=$("copyText")
  area.value=text;$("copyPanel").showModal();area.select()
  try{if(!document.execCommand("copy"))return}catch{return}
  $("copyPanel").close()
 }
 notify(message)
}
function briefText(v){
 const sections=Object.entries(labels).map(([k,label])=>{
  const rows=v.draft[k].map(x=>{
   if(typeof x==="string")return x.trim()?"• "+x:""
   if("quote" in x)return "• "+x.note+" — “"+x.quote+"”"
   return x.title.trim()?(x.done?"[x] ":"[ ] ")+x.title:""
  }).filter(Boolean)
  return label+(k==="proposed"?" · Proposed, unconfirmed":"")+"\n"+(rows.join("\n")||"No items recorded.")
 })
 return [v.title||"Draft brief","Original request\n“"+v.source+"”",...v.replies.map((r,i)=>"Client reply "+(i+1)+"\n“"+r+"”"),...sections].join("\n\n")
}
bind("ask",()=>copy(draft.questions.map(q=>q.trim()).filter(Boolean).join("\n"),"Client questions copied"))
bind("copy",()=>copy(briefText(payload()),"Brief copied"))
async function init(){
 try {
   me=await api("me")
 } catch {
   $("sessionError").hidden=false
   return
 }
 if(!me?.email || !me.owner){leaveWorkspace(true);return}
 setupProfile(me)
 paintWaves()
 $("savedToggle").hidden=false
 $("workspaceHeader").hidden=false
 $("desk").hidden=false
 $("privacy").textContent=me.live?"Generating a brief sends the request to Google Gemini. Remove confidential details first.":"Local analysis · Your request stays in this browser until you save."
 let pending="", previous=null
 try{
   pending=sessionStorage.getItem("pending")||""
   sessionStorage.removeItem("pending")
   const saved=JSON.parse(sessionStorage.getItem("reviewPending"))
   // A fresh database may reuse numeric IDs from a previous installation.
   if(saved?.owner===me.owner && saved.email===me.email && !pending){
     previous=saved.work
     sessionStorage.removeItem("reviewPending")
   }
 }catch{}
 setSource(pending||previous?.source||"")
 if(!pending&&previous?.draft)openBrief(previous)
 await list()
}
window.addEventListener("DOMContentLoaded",()=>init().catch(e=>notify(e.message)))
