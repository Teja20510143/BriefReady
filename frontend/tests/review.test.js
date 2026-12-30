// Run using node --test frontend/tests/review.test.js
const test=require("node:test")
const assert=require("node:assert/strict")
const review=require("../static/review.js")
function check(source) {
  const {draft,title}=review(source)
  assert.ok(title)
  for(const key of ["confirmed","unclear","missing","proposed","questions"]){
    assert.ok(Array.isArray(draft[key])&&draft[key].length<=40)
    for(const item of draft[key]){
      for(const text of typeof item==="string"?[item]:Object.values(item).filter(t=>typeof t==="string"))
        assert.ok(text.length>0&&text.length<=1000)
    }
  }
  for(const item of draft.confirmed.concat(draft.unclear))assert.ok(source.includes(item.quote))
  assert.ok(draft.proposed.length&&draft.proposed.every(task=>task.done===false))
  assert.ok(draft.questions.every(q=>q.endsWith("?")))
  return draft
}
test("Short website request leaves decisions open",()=>{
  const d=check("Build a modern website quickly.")
  assert.deepEqual(d.confirmed.map(i=>i.note),["Build a website"])
  assert.deepEqual(d.unclear.map(i=>i.quote),["modern","quickly"])
  for(const topic of ["Page count","functionality","Content ownership","Target delivery date","Budget"])
    assert.ok(d.missing.some(t=>t.includes(topic)),topic)
})
test("A date, price, page count and assigned content resolve their own gaps",()=>{
  const d=check("I need a clean five-page website for my bakery with online ordering. I’ll supply copy and photos. My budget is $2,000. Launch by June 5.")
  assert.ok(d.confirmed.some(i=>i.note.includes("five-page")))
  assert.doesNotMatch(d.missing.join(),/Page count|Target delivery date|Budget|Content ownership/)
  assert.match(d.questions.join(),/pay/)
})
test("Optional features and exclusions do not become tasks",()=>{
  const d=check("We need a website with a contact form. Maybe add online ordering. No payments or login.")
  assert.match(d.unclear.map(i=>i.quote).join(),/Maybe add online ordering/)
  assert.doesNotMatch(d.proposed.map(i=>i.title).join(),/payment|login|sign-in|ordering/i)
  assert.match(d.confirmed.map(i=>i.note).join(),/No payments or login/)
})
test("App and brand prompts have different checklists and decisions",()=>{
  const app=check("Please create a booking app for our studio. Make it simple.")
  const logo=check("Please design a premium logo for our stall.")
  assert.match(app.missing.join(),/platforms/)
  assert.match(logo.missing.join(),/Final files/)
  assert.notDeepEqual(logo.proposed,app.proposed)
  assert.doesNotMatch(logo.missing.join(),/Page count/)
})
test("A video about an app is a video request",()=>{
  const d=check("I need a 30-second animated explainer video with voiceover and subtitles for our app.")
  assert.match(d.missing.join(),/Publishing format/)
  assert.doesNotMatch(d.missing.join(),/Supported platforms/)
})
test("Performance is distinct from launch timing",()=>{
  const d=check("Build a modern website. The site should load quickly. Finish by April 10.")
  assert.match(d.questions.join(),/load or response time/)
  assert.doesNotMatch(d.missing.join(),/delivery date/)
})
test("Price conflicts and tentative dates stay unresolved",()=>{
  const d=check("Build a store website. Budget is $3000. Budget is $5000. Maybe launch by May 5.")
  assert.ok(d.unclear.length>=3)
  assert.match(d.missing.join(),/Budget/)
  assert.doesNotMatch(d.confirmed.map(i=>i.note).join(),/[$]|May 5/)
})
test("Quoted chat statements skip freelancer suggestions",()=>{
  const d=check("Client: I need a website.\nDesigner: Add a blog and a booking calendar.\nClient: Maybe include payment integration.")
  assert.doesNotMatch(JSON.stringify(d.confirmed),/blog|calendar|payment/)
})
test("Non-English and unusually long passages return reviewable drafts",()=>{
  check("新しいサイトが必要です。")
  check("a".repeat(12000))
  check("I need a flyer and a brochure. ".repeat(300))
})

test("Estimated page ranges and trailing conditions are not fixed scope",()=>{
  const d=check("Build a website with a menu and booking if possible. About 4-5 pages. No budget set yet.")
  assert.match(d.unclear.map(i=>i.quote).join(),/booking if possible/)
  assert.match(d.missing.join(),/Page count/)
  assert.doesNotMatch(d.confirmed.map(i=>i.note).join(),/Booking|4-5 pages/)
  assert.doesNotMatch(d.proposed.map(i=>i.title).join(),/Booking/)
})
test("Mentioning product images does not assign an owner",()=>{
  const d=check("I want the website to have premium product images. Customers should be able to browse products, search for items and place orders online. I need an admin dashboard.")
  assert.ok(d.missing.includes("Content ownership"))
  assert.ok(d.proposed.some(i=>i.title==="Online ordering"))
})
