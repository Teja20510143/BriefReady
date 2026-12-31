// The FastAPI origin serves both sign-in and the authenticated workspace.
const WORKSPACE = "https://briefready-b1uj.onrender.com"
const LIMIT = 12000
const validRequest = text => typeof text === "string" && text.length <= LIMIT && !!text.trim()
