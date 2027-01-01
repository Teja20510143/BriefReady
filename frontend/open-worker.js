// Handle only a new visit to the workspace. Never store a private HTML
// response, intercept OAuth callbacks, or retry a sign-in or save request.
self.addEventListener("fetch", event => {
  const request = event.request
  if (request.mode !== "navigate" || request.method !== "GET" || request.destination !== "document") return
  const url = new URL(request.url)
  if (url.origin !== self.location.origin || url.pathname !== "/") return
  event.respondWith(openWorkspace(request))
})

async function openWorkspace(request) {
  let response = await fetch(request)
  for (const delay of [1200, 3000, 6000]) {
    if (![502, 503, 504].includes(response.status) || request.signal.aborted) break
    // Respect a gateway's explicit backoff rather than retrying earlier.
    if (response.headers.has("Retry-After")) break
    await new Promise(resolve => setTimeout(resolve, delay))
    if (request.signal.aborted) break
    const previous = response
    try {
      response = await fetch(request)
    } catch {
      return previous
    }
    if (previous.body) previous.body.cancel().catch(() => {})
  }
  return response
}
