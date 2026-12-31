// Run with node --test frontend/tests/pdf.test.js
const test = require("node:test")
const assert = require("node:assert/strict")
const vm = require("node:vm")
const fs = require("node:fs")
const path = require("node:path")
const tools = fs.readFileSync(path.join(__dirname, "../static/project-tools.js"), "utf8")

function workspace(response, {approve = true, leaving = false} = {}) {
  const history = {prompts: [], prints: [], files: [], requests: []}
  const editors = new Map()
  const controls = {}
  const $ = id => {
    if (!editors.has(id)) editors.set(id, {
      children: [], querySelector: () => ({}), addEventListener() {},
      replaceChildren() { this.children = [] }
    })
    return editors.get(id)
  }
  const data = {title: "Sample brief", source: "Private request\n\nSecond paragraph",
    draft: {questions: ["What date?"], confirmed: [{note:"Task", quote:"Private request"}]},
    translation: null, replies: ["Private answer"]}
  const classList = new Set()
  const context = {
    $, leaving, payload: () => data, labels: {questions:"Questions", confirmed:"Confirmed"},
    bind: (key, handler) => { controls[key] = handler },
    sessionRequest: async (url, options) => {
      history.requests.push(url)
      if (response instanceof Error) throw response
      return response
    },
    document: {
      querySelectorAll: () => [],
      body: {classList: {add: key => classList.add(key), remove: key => classList.delete(key)}},
      createElement: tag => {
        assert.equal(tag, "a")
        return {click() { history.files.push(this.download) }}
      }
    },
    node(parent, tag, text) {
      const el = {tag, text, children: []}
      parent.children.push(el)
      return el
    },
    confirm(message) { history.prompts.push(message); return approve },
    window: {print() {
      assert.ok(classList.has("printing-brief"))
      history.prints.push(JSON.stringify($("printBrief").children))
    }},
    URL: {createObjectURL: () => "blob:sample", revokeObjectURL() {}},
    setTimeout: fn => fn()
  }
  vm.runInNewContext(tools, context)
  return {download: controls.downloadBrief, history, classList, printView: $("printBrief")}
}

test("a PDF response downloads the freelancer file once without printing", async () => {
  const w = workspace(new Response("%PDF-1.4\n", {headers: {"Content-Type":"application/pdf"}}))
  await w.download()
  assert.deepEqual(w.history.files, ["freelancer-brief.pdf"])
  assert.equal(w.history.prompts.length, 0)
  assert.equal(w.history.prints.length, 0)
})

test("plain text 500, HTML, font issues and connection loss offer a private print preview", async () => {
  for (const response of [
    new Response("Internal Server Error", {status:500}),
    new Response("<html>Service unavailable</html>", {headers: {"Content-Type":"text/html"}}),
    new Response("Invalid PDF", {headers: {"Content-Type":"application/pdf"}}),
    Response.json({detail:"browser_print"}, {status:422}),
    new Error("Could not connect")
  ]) {
    const w = workspace(response)
    await w.download()
    assert.deepEqual(w.history.requests, ["/api/briefs/pdf"])
    assert.equal(w.history.files.length, 0)
    assert.match(w.history.prompts[0], /Save as PDF/)
    assert.equal(w.history.prints.length, 1)
    for (const text of ["Private request", "Second paragraph", "Private answer", "What date?", "Suggested work plan"])
      assert.ok(w.history.prints[0].includes(text))
    assert.equal(w.classList.size, 0)
    assert.equal(w.printView.children.length, 0)
  }
})

test("declining print never exports a file or opens a dialog", async () => {
  const w = workspace(new Response("Bad Gateway", {status:502}), {approve:false})
  await w.download()
  assert.equal(w.history.prompts.length, 1)
  assert.equal(w.history.prints.length, 0)
  assert.equal(w.history.files.length, 0)
})

test("validation and session failures stay visible without opening print", async () => {
  for (const [response, pattern] of [
    [Response.json({detail:"Please check the quote."}, {status:422}), /check the quote/],
    [new Response("Rejected", {status:403}), /Check the brief/],
    [new Error("Please sign in again."), /sign in/]
  ]) {
    const w = workspace(response, {leaving: response instanceof Error})
    await assert.rejects(w.download(), pattern)
    assert.equal(w.history.prompts.length, 0)
    assert.equal(w.history.files.length, 0)
  }
})
