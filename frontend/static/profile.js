// The signed-out screen uses a device preference. Signed-in choices follow the account.
function setupProfile(user) {
  const root = document.documentElement
  const panel = $("profilePanel")
  const status = $("profileFeedback")
  const switches = document.querySelectorAll(".theme-toggle")
  const loginKey = "briefready:login-theme"
  let loginTheme = "dark"
  try {
    if (localStorage.getItem(loginKey) === "light") loginTheme = "light"
  } catch { /* Browser storage can be disabled. */ }

  function paint(theme) {
    root.dataset.theme = theme
    const title = theme === "dark" ? "Switch to light mode" : "Switch to dark mode"
    for (const button of switches) {
      button.title = title
      button.setAttribute("aria-label", title)
    }
  }
  function feedback(text) {
    if (panel.open) status.textContent = text
    else notify(text)
  }
  async function changeTheme(theme) {
    const previous = root.dataset.theme
    if (theme === previous) return
    paint(theme)
    if (!user.email) {
      try { localStorage.setItem(loginKey, theme) } catch { /* Keep the in-page choice. */ }
      return
    }
    switches.forEach(button => button.disabled = true)
    try {
      await api("profile/theme", {theme}, "PUT")
      status.textContent = ""
    } catch {
      paint(previous)
      feedback("Could not save the theme. Please try again.")
    } finally {
      switches.forEach(button => button.disabled = false)
    }
  }
  paint(user.theme || loginTheme)
  switches.forEach(button => {
    button.onclick = () => changeTheme(root.dataset.theme === "dark" ? "light" : "dark")
  })
  if (!user.email) return
  $("profileEmail").textContent = user.email
  const first = user.email.split("@")[0].match(/[\p{L}\p{N}]/u)
  const initial = first ? Array.from(first[0].toUpperCase())[0] : "?"
  $("openProfile").onclick = () => {
    status.textContent = ""
    panel.showModal()
  }
  $("closeProfile").onclick = () => panel.close()

  function renderAvatar(present) {
    $("chooseLogo").textContent = present ? "Change picture" : "Upload picture"
    $("removeLogo").hidden = !present
    const url = "/api/profile/logo?v=" + Date.now()
    for (const avatar of document.querySelectorAll(".avatar")) {
      const image = avatar.querySelector("img")
      const fallback = avatar.querySelector(".initial")
      fallback.textContent = initial
      fallback.hidden = false
      image.hidden = true
      image.onload = () => {
        if (image.getAttribute("src") !== url) return
        fallback.hidden = true
        image.hidden = false
      }
      if (present) image.src = url
      else image.removeAttribute("src")
    }
  }
  renderAvatar(user.has_logo)

  // Send only a fixed-size raster, without the original file, filename or metadata.
  async function logoPixels(file) {
    if (!["image/png","image/jpeg","image/webp"].includes(file.type) || file.size > 5*1024*1024) {
      throw Error("Choose a PNG, JPEG or WebP up to 5 MB.")
    }
    let image
    try { image = await createImageBitmap(file) }
    catch { throw Error("Could not read this image. Choose another file.") }
    try {
      const canvas = document.createElement("canvas")
      const size = 160
      canvas.width = canvas.height = size
      const ctx = canvas.getContext("2d")
      const scale = size / Math.max(image.width, image.height)
      const width = image.width * scale, height = image.height * scale
      ctx.imageSmoothingQuality = "high"
      ctx.drawImage(image, (size-width)/2, (size-height)/2, width, height)
      return ctx.getImageData(0,0,size,size).data
    } finally { image.close() }
  }
  async function changeLogo(file) {
    $("chooseLogo").disabled = $("removeLogo").disabled = true
    status.textContent = "Saving…"
    try {
      if (file) {
        const pixels = await logoPixels(file)
        const result = await sessionRequest("/api/profile/logo", {
          method:"PUT",
          headers:{"Content-Type":"application/octet-stream","X-BriefReady":"1"},
          body:pixels
        })
        if (!result.ok) throw Error("Could not save this picture. Check your session and retry.")
      } else {
        await api("profile/logo", {}, "DELETE")
      }
      renderAvatar(Boolean(file))
      feedback(file ? "Picture saved." : "Picture removed.")
    } catch (error) {
      feedback(error.message)
    } finally {
      $("chooseLogo").disabled = $("removeLogo").disabled = false
    }
  }
  $("chooseLogo").onclick = () => $("logoFile").click()
  $("logoFile").onchange = event => {
    const file = event.target.files[0]
    event.target.value = ""
    if (file) changeLogo(file)
  }
  $("removeLogo").onclick = () => {
    if (confirm("Remove your profile picture and show your initial?")) changeLogo(null)
  }
}
