const test = require("node:test")
const assert = require("node:assert/strict")
const vm = require("node:vm")
const fs = require("node:fs")
const path = require("node:path")
const script = fs.readFileSync(path.join(__dirname, "../open-worker.js"), "utf8")
const origin = "https://briefready-b1uj.onrender.com"

function visit(results, overrides = {}) {
  const request = {mode:"navigate", method:"GET", destination:"document", url:origin+"/?utm_source=example",
    signal:new AbortController().signal, ...overrides}
  const run = {seen:[], waits:[]}
  let dispatch
  vm.runInNewContext(script, {
    self:{location:{origin}, addEventListener(name,handler) { if (name==="fetch") dispatch=handler }},
    URL, setTimeout(cb,delay) { run.waits.push(delay); cb() },
    async fetch(r) {
      run.seen.push(r)
      const value = results.shift()
      if (value instanceof Error) throw value
      return typeof value === "number" ? new Response("response", {status:value}) : value
    }
  })
  dispatch({request, respondWith(result){run.result=result}})
  return run
}

test("a temporary gateway failure recovers on the original URL without storing the response",async()=>{
  const run=visit([502,503,504,200])
  assert.equal((await run.result).status,200)
  assert.ok(run.seen.every(request=>request===run.seen[0]))
  assert.deepEqual(run.waits,[1200,3000,6000])
})
test("successful, unrelated and rate-limited responses pass straight through",async()=>{
  for (const code of [200,400,401,403,404,429,500,502,503]) {
    const response=new Response("test",{status:code,headers:{"Retry-After":"20"}})
    const run=visit([response])
    assert.equal(await run.result,response)
    assert.deepEqual(run.waits,[])
  }
})
test("failure is bounded and leaves a readable last response",async()=>{
  const run=visit([502,502,502,502])
  assert.equal(await (await run.result).text(),"response")
  assert.equal(run.seen.length,4)
  assert.equal((await visit([504,new Error("offline")]).result).status,504)
})
test("never handles a form post, API, callback, iframe, static asset or another origin",()=>{
  for (const input of [{method:"POST"},{mode:"cors"},{destination:"iframe"},{url:origin+"/api/me"},
      {url:origin+"/oauth/google/callback"},{url:origin+"/static/app.js"},{url:"https://example.org/"}]) {
    const run=visit([],input)
    assert.equal(run.result,undefined)
    assert.equal(run.seen.length,0)
  }
})
