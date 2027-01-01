// Shared by the public account page and the signed-in workspace.
const $ = id => document.getElementById(id)

// A successful first visit enables a bounded retry on later visits. The
// sign-in page and editor must work even when browser policy blocks workers.
if (window.isSecureContext && "serviceWorker" in navigator) {
  navigator.serviceWorker.register("/open-worker.js", {updateViaCache: "none"}).catch(() => {})
}

// The extension sends its selection in a fragment. Consume it only after sign-in.
if (location.hash.startsWith("#capture=")) {
  try {
    sessionStorage.setItem("pending", decodeURIComponent(location.hash.slice(9)).slice(0,12000))
  } catch { /* A malformed selection must never interrupt sign-in. */ }
  history.replaceState(null, "", location.pathname + location.search)
}

async function sessionRequest(path, options = {}) {
  let response
  try {
    response = await fetch(path, options)
  } catch {
    throw Error("Couldn’t reach BriefReady. Check the connection and try again.")
  }
  if (response.status === 401 && $("desk")) {
    window.dispatchEvent(new Event("sessionexpired"))
    throw Error("Please sign in again.")
  }
  return response
}

async function api(path, data, method) {
  const response = await sessionRequest("/api/" + path, {
    method: method || (data ? "POST" : "GET"),
    headers: {"Content-Type":"application/json", "X-BriefReady":"1"},
    body: JSON.stringify(data)
  })
  let result
  try { result = await response.json() }
  catch { throw Error("BriefReady couldn’t read the response. Try again.") }
  if (!response.ok) throw Error(typeof result.detail === "string" ? result.detail : "Check required fields, length limits and exact source quotes.")
  return result
}

function paintWaves() {
  const svg = $("waves")
  if (!svg || svg.childElementCount) return
  function add(parent, tag, attrs = {}) {
    const el = document.createElementNS(svg.namespaceURI, tag)
    for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value)
    parent.append(el)
    return el
  }
  // Both ribbons reference the same artwork. CSS moves them as whole layers.
  const defs = add(svg, "defs")
  const ink = add(defs, "linearGradient", {
    id: "wave-ink", gradientUnits: "userSpaceOnUse", x1: 0, x2: 1500
  })
  for (const [offset, color] of [[0,"#dc092e"], [.12,"#ff3047"], [.32,"#b3082b"],
                                 [.5,"#850e2c"], [.68,"#bd082c"], [.88,"#ff233f"], [1,"#e90e31"]]) {
    add(ink, "stop", {offset, "stop-color": color})
  }
  const strands = add(defs, "g", {id: "wave-strands", stroke: "url(#wave-ink)"})
  for (let i = 0; i < 38; i++) {
    add(strands, "path", {
      d: `M-80 ${126+8*i} C170 ${520-10*i} 230 ${42+13*i} 480 ${395+i*5}
          S935 ${462.5+7.5*i} 1020 ${380+i*4} C1190 ${215-3*i} 1310 ${590-i*10} 1590 ${94+7*i}`,
      opacity: .16 + .46 * Math.pow(Math.cos(i * .092), 6)
    })
  }
  add(svg, "use", {href: "#wave-strands", class: "wave-turn"})
  add(svg, "use", {href: "#wave-strands", class: "wave-flow"})
}
