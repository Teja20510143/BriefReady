// Only the open project is sent to the assistant. A private chat is never evidence.
const chatPanel=$("assistantPanel"), languagePanel=$("languagePanel")
let turns=[],pendingReview=null, translated=null, toolBusy=false, translationController=null
const inEditor=()=>!$("editor").hidden
const emptyDraft=()=>Object.fromEntries(Object.keys(labels).map(key=>[key,[]]))
function workingBrief(){
  if(inEditor())return payload()
  const text=$("source").value
  if(!text.trim())throw Error("Paste the client's message first.")
  return {title:reviewRequest(text).title,
          source:text,replies:[],draft:emptyDraft(),translation}
}
function clearProjectTools(){
  replies=[];translation=null;turns=[];pendingReview=null;translated=null
  $("chatLog").replaceChildren()
  $("chatText").value=""
  document.querySelector('[name="chatType"][value="ask"]').checked=true
  $("chatStatus").textContent=""
  $("sourceReading").hidden=$("briefReading").hidden=true
  $("replyLog").replaceChildren()
  $("translationPreview").replaceChildren()
  $("suggestions").replaceChildren()
  $("suggestions").hidden=true
  $("chatEntry").hidden=false
}
function showSources(){
  for(const key of ["sourceReading","briefReading"]){
    const box=$(key)
    box.replaceChildren();box.hidden=!translation
    if(translation){
      node(box,"strong","Translation · "+translation.language)
      node(box,"pre",translation.text).dir="auto"
    }
  }
  $("replyLog").replaceChildren()
  replies.forEach((text,index)=>{
    node($("replyLog"),"strong","Client reply "+(index+1))
    node($("replyLog"),"pre",text).dir="auto"
  })
}
function highlightEvidence(quote){
  const entries=[source,...replies]
  const index=quote?entries.findIndex(text=>text.includes(quote)):-1
  const nodes=[$("original"),...$("replyLog").querySelectorAll("pre")]
  nodes.forEach((el,i)=>el.textContent=entries[i])
  if(index<0)return notify("Quote not found in the request or replies.")
  const el=nodes[index],text=entries[index],start=text.indexOf(quote)
  el.textContent=text.slice(0,start)
  const mark=node(el,"mark",quote)
  el.append(text.slice(start+quote.length))
  const box=el.closest(".original")
  if(box.scrollHeight>box.clientHeight)box.scrollTop+=mark.getBoundingClientRect().top-box.getBoundingClientRect().top-48
}
for(const modal of [chatPanel,languagePanel]){
  modal.querySelector("[data-close]").onclick=()=>modal.close()
  modal.oncancel=e=>{if(toolBusy){e.preventDefault();translationController?.abort()}}
}
function lockTool(panel,locked){
  toolBusy=locked
  for(const el of panel.querySelectorAll("button,select,input,textarea"))el.disabled=locked
  panel.setAttribute("aria-busy",String(locked))
}
function say(role,text,remember=true){
  const line=node($("chatLog"),"div")
  line.className="turn "+role
  node(line,"strong",role==="assistant"?"Assistant":role==="reply"?"Client reply for review":"You")
  node(line,"div",text).dir="auto"
  if(remember)turns.push({role,text:text.slice(0,4000)})
  while($("chatLog").children.length>20)$("chatLog").firstChild.remove()
  turns=turns.slice(-6)
  $("chatLog").scrollTop=$("chatLog").scrollHeight
}
function setChatType(){
  const reply=document.querySelector('[name="chatType"]:checked').value==="reply"
  $("chatSend").textContent=reply?"Review reply":"Ask"
  $("chatText").placeholder=reply?"Paste the client's exact response…":"What should I clarify before building this?"
  $("chatHelp").textContent=reply?"After review, this becomes part of the source record.":"Private chat stays out of client messages."
}
document.querySelectorAll('[name="chatType"]').forEach(input=>input.onchange=setChatType)
for(const btn of document.querySelectorAll("[data-open-chat]"))btn.onclick=()=>{
  if(!inEditor()&&!$("source").value.trim()){
    $("source").focus()
    return notify("Paste a client request or choose an example to start.")
  }
  $("assistantMode").textContent=me.live?
    "Gemini receives this brief, client replies and recent conversation. Remove sensitive details first.":
    "Local checks · English keyword rules. Configure Gemini in .env for AI conversations."
  if(!$("chatLog").childElementCount)
    say("assistant","I can review the request for gaps, suggest questions or check a new client reply. You choose what goes into the brief.",false)
  setChatType()
  chatPanel.showModal()
  if(!pendingReview)$("chatText").focus()
}
function keyOf(item){
  return (typeof item==="string"?item:item.title||item.note+"\n"+item.quote).toLowerCase().trim()
}
function description(item){
  return typeof item==="string"?item:item.title||(item.note===item.quote?item.quote:item.note+" — “"+item.quote+"”")
}
function choiceBlock(title,items,checked){
  if(!items.length)return
  const box=$("suggestions")
  node(box,"strong",title)
  for(const change of items){
    const label=node(box,"label")
    change.check=node(label,"input")
    change.check.type="checkbox";change.check.checked=checked
    node(label,"span",description(change.item)).dir="auto"
  }
}
function dropReview(){
  pendingReview=null
  $("suggestions").replaceChildren()
  $("suggestions").hidden=true
  $("chatEntry").hidden=false
  $("chatStatus").textContent=""
}
function propose(base,result){
  const changes=[]
  const additions=result.review||{questions:result.questions}
  for(const [key,items] of Object.entries(additions)){
    const old=base.draft[key]
    const known=new Set(old.map(keyOf))
    for(const item of items){
      if(known.has(keyOf(item)))continue
      known.add(keyOf(item))
      changes.push({key,item,add:true})
    }
    if(result.reply&&["missing","questions","unclear"].includes(key)){
      const updated=new Set(items.map(keyOf))
      for(const item of old)if(!updated.has(keyOf(item)))changes.push({key,item,add:false})
    }
  }
  if(!changes.length&&!result.reply){
    if(result.review)say("assistant","No new items were flagged. This does not establish that the scope is complete.",false)
    return
  }
  pendingReview={base,changes,reply:result.reply}
  const box=$("suggestions")
  box.hidden=false;$("chatEntry").hidden=true;box.replaceChildren()
  node(box,"h3",result.reply?"Review the client update":"Review additions")
  if(result.reply)node(box,"p","Applying appends the reply as evidence. Check any removals yourself. Once saved, replies cannot be edited.")
  for(const key of Object.keys(labels)){
    choiceBlock("Add · "+labels[key],changes.filter(c=>c.key===key&&c.add),true)
  }
  choiceBlock("Remove only if answered or superseded",changes.filter(c=>!c.add),false)
  const actions=node(box,"div");actions.className="review-actions"
  node(actions,"button","Discard").onclick=dropReview
  const apply=node(actions,"button","Apply to brief");apply.className="primary"
  apply.onclick=applyReview
  box.scrollTop=0
}
function applyReview(){
  const {base,changes,reply}=pendingReview
  if(!reply&&!changes.some(c=>c.check.checked))return dropReview()
  const updated=structuredClone(base)
  for(const c of changes.filter(c=>!c.add&&c.check.checked))
    updated.draft[c.key]=updated.draft[c.key].filter(item=>keyOf(item)!==keyOf(c.item))
  for(const c of changes.filter(c=>c.add&&c.check.checked))updated.draft[c.key].push(c.item)
  if(Object.values(updated.draft).some(items=>items.length>40)){
    $("chatStatus").textContent="Choose fewer items. Each section holds up to 40."
    return
  }
  if(reply)updated.replies.push(reply)
  const wasEditing=inEditor()
  const session=turns
  dropReview();chatPanel.close()
  if(wasEditing){
    draft=updated.draft;replies=updated.replies
    showSources();draw();resetContact()
  }else{
    openBrief(updated)
    turns=session
    for(const t of turns)say(t.role,t.text,false)
  }
  changed()
  say("assistant","The working brief is updated. Save the brief to keep your changes.",false)
  notify("Updated the working brief. Save to keep your changes.")
}
async function askProject(mode,message){
  if(toolBusy||pendingReview)return
  const info=$("chatStatus")
  if(mode!=="review"&&!message.trim()){info.textContent="Enter your message first.";return}
  lockTool(chatPanel,true);info.textContent="Reviewing the project…"
  try{
    const base=workingBrief()
    const result=await api("assistant",{brief:base,mode,message,history:turns})
    say(mode==="reply"?"reply":"user",message||"Check for missing details.",mode==="ask")
    if(mode==="ask"){
      const answer=[result.answer,...result.questions.map(q=>"• "+q)].join("\n")
      say("assistant",answer)
    }else{
      const d=result.review
      say("assistant","Open decisions: "+d.missing.length+" · Unclear phrases: "+d.unclear.length+" · Questions: "+d.questions.length+"\nReview the evidence before applying changes.",false)
    }
    if($("chatText").value===message)$("chatText").value=""
    info.textContent=""
    propose(base,result)
  }catch(err){info.textContent=err.message}
  finally{lockTool(chatPanel,false)}
}
$("gapCheck").onclick=()=>askProject("review","")
$("generateQuestions").onclick=()=>askProject("ask","What questions should I ask the client about this project?")
$("showScope").onclick=()=>askProject("ask","What scope has the client explicitly confirmed?")
$("chatSend").onclick=()=>askProject(document.querySelector('[name="chatType"]:checked').value,$("chatText").value)
$("chatText").onkeydown=e=>{
  if(e.key==="Enter"&&(e.ctrlKey||e.metaKey)&&!e.isComposing){e.preventDefault();$("chatSend").click()}
}

chatPanel.addEventListener("close",()=>{if(pendingReview)dropReview()})

// Translate a separate reading copy. Evidence and the request never change.
const languages={en:"English",te:"Telugu",hi:"Hindi",ta:"Tamil",kn:"Kannada",ml:"Malayalam",mr:"Marathi",
  bn:"Bengali",gu:"Gujarati",pa:"Punjabi",ur:"Urdu",or:"Odia",ne:"Nepali",ar:"Arabic",fr:"French",es:"Spanish",
  de:"German",pt:"Portuguese",it:"Italian",nl:"Dutch",id:"Indonesian",ja:"Japanese",ko:"Korean",zh:"Chinese",
  ru:"Russian",uk:"Ukrainian",tr:"Turkish",th:"Thai",vi:"Vietnamese",pl:"Polish",he:"Hebrew",fa:"Persian",
  ms:"Malay",sw:"Swahili",cs:"Czech",el:"Greek",sv:"Swedish",da:"Danish",ro:"Romanian",fi:"Finnish"}
function languageCode(name){
  return Object.keys(languages).find(key=>languages[key].toLowerCase()===name.toLowerCase())||name
}
function hideTranslation(){
  translated=null
  $("translationResult").hidden=true
  $("translationPreview").replaceChildren()
  $("translateStatus").textContent=""
}
function languageKey(){return "briefready:language:"+me.owner}
for(const btn of document.querySelectorAll("[data-open-language]"))btn.onclick=()=>{
  try{
    workingBrief()
    hideTranslation()
    $("fromLanguage").replaceChildren()
    $("languageList").replaceChildren()
    if(me.live)node($("fromLanguage"),"option","Detect automatically").value="auto"
    for(const [key,name] of Object.entries(languages)){
      node($("fromLanguage"),"option",name).value=key
      node($("languageList"),"option").value=name
    }
    $("fromLanguage").disabled=me.live
    let target=languages[navigator.language.split("-")[0]]||"English"
    try{target=localStorage.getItem(languageKey())||target}catch{}
    $("targetLanguage").value=!me.live&&target==="English"?"":target
    $("languageInfo").textContent=me.live?
      "Gemini detects the source language. Enter any target language. The selected text is sent to Google.":
      "Browser translation · Choose both languages. Supported pairs depend on the browser and may need a language download. Configure Gemini for automatic detection."
    $("languageScope").textContent=inEditor()?
      "Preview the request, title, notes, checklist and questions. Applying replaces editable text. The source, client replies and evidence quotes stay in the original language.":
      "The translation appears below the request. The original remains the source for analysis."
    $("applyTranslation").textContent=inEditor()?"Apply translated text":"Show below request"
    languagePanel.showModal()
  }catch(e){notify(e.message)}
}
$("targetLanguage").oninput=$("fromLanguage").onchange=hideTranslation
function translationParts(brief){
  const entries=[{label:"Client request",text:brief.source}]
  if(!inEditor())return entries
  entries.push({label:"Project title",text:brief.title,set:value=>brief.title=value,limit:120})
  for(const [key,items] of Object.entries(brief.draft)){
    items.forEach((item,i)=>{
      const field=typeof item==="string"?null:key==="proposed"?"title":"note"
      entries.push({label:labels[key],text:field?item[field]:item,limit:1000,
        set:value=>{if(field)item[field]=value;else items[i]=value}})
    })
  }
  return entries
}
async function browserTranslate(texts,language){
  const targetLanguage=languageCode(language),sourceLanguage=$("fromLanguage").value
  if(targetLanguage===sourceLanguage)throw Error("Choose a different target language.")
  if(!window.Translator)throw Error("Browser translation unavailable. Use a supported Chrome desktop installation or configure Gemini in .env.")
  let engine
  const controller=new AbortController()
  translationController=controller
  const stop=$("cancelDownload")
  stop.hidden=false;stop.disabled=false
  stop.onclick=()=>controller.abort()
  const timeout=setTimeout(()=>controller.abort(),90000)
  const {signal}=controller
  try{
    $("translateStatus").textContent="Preparing the browser language pack. Allow any download prompt."
    engine=await window.Translator.create({sourceLanguage,targetLanguage,signal,monitor(m){
      m.addEventListener("downloadprogress",e=>$("translateStatus").textContent="Downloading language pack · "+Math.round(e.loaded*100)+"%")
    }})
    const parts=[]
    for(const text of texts){
      $("translateStatus").textContent="Translating "+(parts.length+1)+" of "+texts.length+"…"
      parts.push(await engine.translate(text,{signal}))
    }
    return parts
  }catch{
    if(signal.aborted)throw Error("Translation cancelled or timed out. Your text is unchanged.")
    throw Error("This browser could not translate this pair. Try another pair or configure Gemini.")
  }finally{
    clearTimeout(timeout);engine?.destroy();stop.hidden=true;translationController=null
  }
}
$("translateNow").onclick=async()=>{
  if(toolBusy)return
  hideTranslation()
  lockTool(languagePanel,true)
  const status=$("translateStatus")
  status.textContent="Translating…"
  try{
    const language=$("targetLanguage").value.trim()
    if(!/^[\p{L}\p{M} .()\-]{2,60}$/u.test(language))throw Error("Enter the target language name.")
    const next=structuredClone(workingBrief())
    const parts=translationParts(next), texts=parts.map(p=>p.text)
    if(texts.some(text=>!text.trim()))throw Error("Complete or remove empty fields first.")
    const results=me.live?(await api("translate",{language,texts})).texts:await browserTranslate(texts,language)
    if(results.length!==parts.length||results.some((v,i)=>!v.trim()||v.length>(parts[i].limit||30000)))
      throw Error("Incomplete or oversized translation. The brief is unchanged.")
    next.translation={language,text:results[0]}
    const preview=$("translationPreview")
    let last=""
    parts.forEach((part,i)=>{
      if(part.label!==last)node(preview,"strong",part.label)
      last=part.label
      node(preview,"p",results[i]).dir="auto"
      if(i)part.set(results[i])
    })
    translated={next,text:results.join("\n\n")}
    $("translationResult").hidden=false
    status.textContent="Check the translation before using it."
    try{localStorage.setItem(languageKey(),language)}catch{}
  }catch(e){status.textContent=e.message}
  finally{lockTool(languagePanel,false);$("fromLanguage").disabled=me.live}
}
$("copyTranslation").onclick=async()=>{
  try{await navigator.clipboard.writeText(translated.text);$("translateStatus").textContent="Translation copied."}
  catch{$("translateStatus").textContent="Select the text and copy it manually."}
}
$("applyTranslation").onclick=()=>{
  if(!translated)return
  const next=translated.next
  translation=next.translation
  if(inEditor()){
    draft=next.draft;$("title").value=next.title
    resetContact();draw()
  }
  showSources();dirty=true;languagePanel.close()
  notify(inEditor()?"Working translation applied. Save to keep it.":"Translation shown below the original.")
}
languagePanel.addEventListener("close",hideTranslation)

// Keep the private print view separate from the client question export.
function printHandoff(data){
  const page=$("printBrief")
  page.replaceChildren()
  node(page,"strong","BriefReady   /   Freelancer copy   /   Private")
  node(page,"h1",data.title).dir="auto"
  for(const [key,items] of Object.entries(data.draft)){
    node(page,"h2",labels[key])
    if(!items.length)node(page,"p","No items recorded.")
    for(const item of items){
      const line=node(page,"div")
      node(line,"p",item.title?(item.done?"[x] ":"[ ] ")+item.title:item.note||item).dir="auto"
      if(item.quote)node(line,"blockquote",item.quote).dir="auto"
    }
  }
  node(page,"h2","Suggested work plan")
  node(page,"p","Resolve open decisions, agree on tests for confirmed requirements and review the completed work with the client.")
  node(page,"h2","Original client request")
  node(page,"pre",data.source).dir="auto"
  if(data.translation){
    node(page,"h2","Translation · "+data.translation.language)
    node(page,"pre",data.translation.text).dir="auto"
  }
  data.replies.forEach((text,i)=>{
    node(page,"h2","Client reply "+(i+1));node(page,"pre",text).dir="auto"
  })
  document.body.classList.add("printing-brief")
  try{window.print()}finally{document.body.classList.remove("printing-brief");page.replaceChildren()}
}
function offerPrivatePrint(data){
  if(confirm("BriefReady couldn't create the PDF. Open the print dialog and choose Save as PDF for your private copy?")){
    printHandoff(data)
  }
}
bind("downloadBrief",async()=>{
  const data=payload()
  let res
  try{
    res=await sessionRequest("/api/briefs/pdf",{method:"POST",headers:{"Content-Type":"application/json","X-BriefReady":"1"},body:JSON.stringify(data)})
  }catch(error){
    if(leaving)throw error // The sign-in flow is already handling an expired session.
    return offerPrivatePrint(data)
  }
  // The host can return a plain-text 500 or an HTML error page.
  if(res.status>=500)return offerPrivatePrint(data)
  if(!res.ok){
    const detail=(await res.json().catch(()=>null))?.detail
    if(detail==="browser_print")return offerPrivatePrint(data)
    throw Error(typeof detail==="string"?detail:"Check the brief fields and try exporting again.")
  }
  if(res.headers.get("content-type")?.split(";")[0].trim().toLowerCase()!=="application/pdf"){
    return offerPrivatePrint(data)
  }
  const file=await res.blob()
  if(await file.slice(0,5).text()!=="%PDF-")return offerPrivatePrint(data)
  const a=document.createElement("a")
  a.download="freelancer-brief.pdf";a.href=URL.createObjectURL(file);a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),60000)
})
