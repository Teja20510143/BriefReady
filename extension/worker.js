importScripts("config.js")

const prefix = "import:"
const ttl = 10 * 60 * 1000
const session = chrome.storage.session

async function clear(key) {
  await session.remove(key)
  await chrome.alarms.clear(key)
}

chrome.tabs.onRemoved.addListener(tabId => void clear(prefix + tabId))
chrome.alarms.onAlarm.addListener(alarm => {
  if (alarm.name.startsWith(prefix)) void clear(alarm.name)
})

async function openRequest(text, windowId) {
  // Reserve a fresh tab before navigating. The upload never enters a URL.
  const tab = await chrome.tabs.create({windowId, active: false, url: "about:blank"})
  const key = prefix + tab.id
  try {
    const expires = Date.now() + ttl
    await chrome.alarms.create(key, {when: expires})
    await session.set({[key]: {text, expires}})
    await chrome.tabs.update(tab.id, {url: WORKSPACE + "/", active: true})
    return {ok: true}
  } catch (error) {
    await clear(key)
    // Never close a tab the user could have navigated elsewhere.
    throw error
  }
}

// Serialize requests for each tab so a reload cannot consume an import twice.
const queues = new Map()
async function handle(key, action) {
  const record = (await session.get(key))[key]
  if (!record) return {ok: false}
  if (action === "discard" || record.expires <= Date.now() || !validRequest(record.text)) {
    await clear(key)
    return {ok: false}
  }
  if (action === "status") return {ok: true, expires: record.expires}
  await clear(key)
  return {ok: true, text: record.text}
}

chrome.runtime.onMessage.addListener((message, sender, reply) => {
  if (sender.id !== chrome.runtime.id || !message) return
  let task
  if (message.action === "open" && sender.url === chrome.runtime.getURL("popup.html") &&
      validRequest(message.text) && Number.isInteger(message.windowId)) {
    task = openRequest(message.text, message.windowId)
  } else {
    if (!["status", "take", "discard"].includes(message.action) ||
        !Number.isInteger(sender.tab?.id) || sender.frameId !== 0 || !sender.url) return
    const url = new URL(sender.url)
    if (url.origin !== WORKSPACE || url.pathname !== "/") return
    const key = prefix + sender.tab.id
    task = (queues.get(key) || Promise.resolve()).then(() => handle(key, message.action))
    const done = task.catch(() => {}).finally(() => {
      if (queues.get(key) === done) queues.delete(key)
    })
    queues.set(key, done)
  }
  task.then(reply, () => reply({ok: false}))
  return true
})
