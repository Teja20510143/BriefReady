import os, sqlite3, time, secrets, hashlib, re, json
from io import BytesIO
from typing import Literal
from PIL import Image
from pathlib import Path
from contextlib import closing
from collections import defaultdict, deque
from threading import Lock

import httpx
from dotenv import load_dotenv
from fastapi import Body, FastAPI, Request, Response, HTTPException, Depends
from fastapi.responses import FileResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from authlib.integrations.starlette_client import OAuth
from authlib.integrations.base_client.errors import OAuthError
import unicodedata
from pydantic import BaseModel, Field, field_validator
from urllib.parse import urlsplit
from .analysis import SAMPLE, RequestText, Brief, analyze

ROOT=Path(__file__).resolve().parents[2]
load_dotenv(ROOT/".env")
BASE=os.getenv("BASE_URL","http://127.0.0.1:8000").rstrip("/")
SECURE=BASE.startswith("https://")
SECRET=os.getenv("SESSION_SECRET") or secrets.token_urlsafe(48)
if os.getenv("APP_ENV")=="production" and (not SECURE or len(os.getenv("SESSION_SECRET",""))<32):
    raise RuntimeError("Set HTTPS BASE_URL and a strong SESSION_SECRET")
DB=os.getenv("DB_PATH") or str(ROOT/"data/briefready.db")
app=FastAPI(title="BriefReady API",version="1.0",docs_url=None if SECURE else "/docs")
app.mount("/static",StaticFiles(directory=ROOT/"frontend/static"),name="static")
app.add_middleware(TrustedHostMiddleware,allowed_hosts=[urlsplit(BASE).hostname])
app.add_middleware(SessionMiddleware,secret_key=SECRET,https_only=SECURE,max_age=36000)
ph=PasswordHasher()
oauth=OAuth()
providers=[]
for name,settings in {
    "google":dict(server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope":"openid email profile"}),
    "github":dict(authorize_url="https://github.com/login/oauth/authorize",
        access_token_url="https://github.com/login/oauth/access_token",
        api_base_url="https://api.github.com/",client_kwargs={"scope":"user:email"})
}.items():
    if all(os.getenv(name.upper()+suffix) for suffix in ("_CLIENT_ID","_CLIENT_SECRET")):
        oauth.register(name,**settings)
        providers.append(name)

def connect():
    return sqlite3.connect(DB,timeout=5)

with closing(connect()) as db:
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE, password TEXT, identity TEXT UNIQUE);
    CREATE TABLE IF NOT EXISTS account_settings(
        uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        theme TEXT CHECK(theme IN ('light','dark')),
        logo BLOB
    );
    CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,uid INTEGER,expires INTEGER);
    CREATE TABLE IF NOT EXISTS briefs(id INTEGER PRIMARY KEY,uid INTEGER,title TEXT,body TEXT,updated INTEGER);
    CREATE INDEX IF NOT EXISTS history ON briefs(uid,updated);
    """)

def sql(query,*params):
    with closing(connect()) as db, db:
        c=db.execute(query,params)
        if c.description:
            return c.fetchall()
        return c.lastrowid

limits=defaultdict(deque)
lock=Lock()
@app.middleware("http")
async def guard(req:Request,call_next):
    path=req.url.path
    if req.method not in ("GET","HEAD","OPTIONS"):
        if req.headers.get("origin")!=BASE or req.headers.get("x-briefready")!="1":
            return JSONResponse({"detail":"Origin rejected. Open the configured BASE_URL."},403)
        length=req.headers.get("content-length","")
        if not length.isdigit() or int(length)>256000:
            return JSONResponse({"detail":"Request too large"},413)
    if path.startswith(("/api/","/oauth/")):
        group="ai" if path in ("/api/analyze","/api/questions/send","/api/assistant","/api/translate") else "auth" if path.startswith(("/oauth/","/api/login","/api/signup")) else "other"
        now=time.monotonic()
        with lock:
            bucket=limits[req.client.host,group]
            while bucket and bucket[0]<now-60:
                bucket.popleft()
            if len(bucket)>={"auth":12,"ai":6,"other":100}[group]:
                return JSONResponse({"detail":"Too many requests. Retry in one minute."},429)
            bucket.append(now)
    res=await call_next(req)
    res.headers.update({"Cache-Control":"no-store","Referrer-Policy":"no-referrer",
        "X-Content-Type-Options":"nosniff","Content-Security-Policy":
        "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'self'"})
    if SECURE:
        res.headers["Strict-Transport-Security"]="max-age=31536000"
    return res

@app.get("/health")
def health_check():
    return {"status":"ok","application":"BriefReady"}

def digest(req):
    return hashlib.sha256(req.cookies.get("br","").encode()).hexdigest()

def current(req:Request):
    rows=sql("SELECT uid,email FROM sessions JOIN users ON users.id=uid WHERE token=? AND expires>?",digest(req),time.time())
    return rows[0] if rows else None

@app.get("/open-worker.js", include_in_schema=False)
def open_worker():
    # Serve at the root so the worker can handle homepage navigations.
    return FileResponse(ROOT / "frontend" / "open-worker.js", media_type="text/javascript")

@app.get("/", include_in_schema=False)
def home(user=Depends(current)):
    # Only the static asset directory is mounted. Both HTML documents are private to this route.
    page = "index.html" if user else "login.html"
    return FileResponse(ROOT / "frontend" / page)

def uid(user=Depends(current)):
    if not user:
        raise HTTPException(401,"Sign in to continue")
    return user[0]

@app.get("/api/me")
def me(user=Depends(current)):
    theme, has_logo = None, False
    if user:
        settings = sql("SELECT theme, logo IS NOT NULL FROM account_settings WHERE uid=?", user[0])
        if settings:
            theme, has_logo = settings[0]
    return dict(owner=user and user[0], mail=mail_ready(user and user[0]), email=user and user[1],
                providers=providers, sample=SAMPLE, live=bool(os.getenv("GEMINI_API_KEY")),
                theme=theme, has_logo=bool(has_logo))


class ThemeChoice(BaseModel):
    theme: Literal["light", "dark"]


@app.put("/api/profile/theme")
def set_theme(choice: ThemeChoice, user=Depends(uid)):
    sql("""INSERT INTO account_settings(uid, theme) VALUES(?, ?)
           ON CONFLICT(uid) DO UPDATE SET theme=excluded.theme""", user, choice.theme)
    return choice


@app.get("/api/profile/logo")
def get_logo(user=Depends(uid)):
    rows = sql("SELECT logo FROM account_settings WHERE uid=? AND logo IS NOT NULL", user)
    if not rows:
        raise HTTPException(404, "No profile logo")
    return Response(content=rows[0][0], media_type="image/png")


@app.put("/api/profile/logo")
def set_logo(pixels: bytes = Body(..., media_type="application/octet-stream"), user=Depends(uid)):
    # Fixed-size RGBA data from the browser. Never store or serve the original upload.
    size = 160
    if len(pixels) != size * size * 4:
        raise HTTPException(422, "Expected a 160 × 160 RGBA image.")
    image = Image.frombytes("RGBA", (size, size), pixels)
    png = BytesIO()
    image.save(png, format="PNG")
    sql("""INSERT INTO account_settings(uid, logo) VALUES(?, ?)
           ON CONFLICT(uid) DO UPDATE SET logo=excluded.logo""", user, png.getvalue())
    return {"has_logo": True}


@app.delete("/api/profile/logo")
def remove_logo(user=Depends(uid)):
    sql("UPDATE account_settings SET logo=NULL WHERE uid=?", user)
    return {"has_logo": False}

def start(req,res,user):
    token=secrets.token_urlsafe(32)
    sql("DELETE FROM sessions WHERE token=? OR expires<=?",digest(req),time.time())
    sql("INSERT INTO sessions VALUES(?,?,?)",hashlib.sha256(token.encode()).hexdigest(),user,time.time()+28800)
    res.set_cookie("br",token,max_age=28800,httponly=True,secure=SECURE,samesite="lax")
    return res

class Credentials(BaseModel):
    email:str=Field(max_length=254,pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password:str=Field(min_length=8,max_length=128)

class Registration(Credentials):
    @field_validator("password")
    @classmethod
    def check_password(cls, value):
        if unicodedata.category(value[0]) != "Lu":
            raise ValueError("Start with a capital letter.")
        if not any(char.isdecimal() for char in value):
            raise ValueError("Include at least one number.")
        if not any(unicodedata.category(char)[0] in {"P", "S"} for char in value):
            raise ValueError("Include at least one special character.")
        return value

@app.post("/api/signup")
def signup(req:Request,data:Registration):
    try:
        user=sql("INSERT INTO users(email,password) VALUES(?,?)",data.email.lower(),ph.hash(data.password))
    except sqlite3.IntegrityError:
        raise HTTPException(409,"Email unavailable. Try your original sign-in method.")
    return start(req,JSONResponse({"ok":True}),user)

@app.post("/api/login")
def login(req:Request,data:Credentials):
    rows=sql("SELECT id,password FROM users WHERE email=?",data.email.lower())
    if rows and rows[0][1]:
        try:
            ph.verify(rows[0][1],data.password)
            return start(req,JSONResponse({"ok":True}),rows[0][0])
        except VerificationError:
            pass
    raise HTTPException(401,"Invalid email or password")

@app.post("/api/logout")
def logout(req:Request):
    sql("DELETE FROM sessions WHERE token=?",digest(req))
    res=JSONResponse({"ok":True})
    res.delete_cookie("br",secure=SECURE)
    return res

@app.get("/oauth/{provider}")
async def begin(provider:str,request:Request):
    if provider not in providers:
        raise HTTPException(404)
    return await oauth.create_client(provider).authorize_redirect(request,BASE+"/oauth/"+provider+"/callback")

@app.get("/oauth/{provider}/callback")
async def callback(provider:str,request:Request):
    if provider not in providers:
        raise HTTPException(404)
    client=oauth.create_client(provider)
    try:
        token=await client.authorize_access_token(request)
        if provider=="google":
            info=token["userinfo"]
            if not info.get("email_verified"):
                raise ValueError()
            email,sub=info["email"],info["sub"]
        else:
            sub=(await client.get("user",token=token)).json()["id"]
            emails=(await client.get("user/emails",token=token)).json()
            email=[e["email"] for e in emails if e["primary"] and e["verified"]][0]
        identity=f"{provider}:{sub}"
        rows=sql("SELECT id FROM users WHERE identity=?",identity)
        user=rows[0][0] if rows else sql("INSERT INTO users(email,identity) VALUES(?,?)",email.lower(),identity)
        return start(request,RedirectResponse("/"),user)
    except (OAuthError,httpx.HTTPError,KeyError,IndexError,ValueError,TypeError,sqlite3.IntegrityError):
        return RedirectResponse("/?signin=failed")

@app.post("/api/analyze")
def generate(data:RequestText,user=Depends(uid)):
    try:
        result=analyze(data.source)
    except (httpx.HTTPError,KeyError,IndexError,TypeError,ValueError):
        raise HTTPException(502,"Analysis unavailable or evidence invalid. Check settings or retry.")
    if result is None:
        raise HTTPException(503,"Use the sample, create a manual draft or configure Gemini.")
    return result

@app.get("/api/briefs")
def history(user=Depends(uid)):
    return [dict(id=i,title=t,updated=d) for i,t,d in sql("SELECT id,title,updated FROM briefs WHERE uid=? ORDER BY updated DESC,id DESC",user)]

def owned(i,user):
    rows=sql("SELECT body FROM briefs WHERE id=? AND uid=?",i,user)
    if not rows:
        raise HTTPException(404,"Brief not found")
    return json.loads(rows[0][0])

@app.get("/api/briefs/{i}")
def get(i:int,user=Depends(uid)):
    return owned(i,user)

@app.post("/api/briefs")
def save(data:Brief,user=Depends(uid)):
    return {"id":sql("INSERT INTO briefs(uid,title,body,updated) VALUES(?,?,?,?)",user,data.title,data.model_dump_json(exclude_unset=True),int(time.time()))}

@app.put("/api/briefs/{i}")
def update(i:int,data:Brief,user=Depends(uid)):
    previous=owned(i,user)
    saved_replies=previous.get("replies",[])
    if data.replies[:len(saved_replies)]!=saved_replies:
        raise HTTPException(409,"Saved client replies cannot be removed or overwritten. Reopen the latest brief.")
    if previous["source"]!=data.source:
        raise HTTPException(409,"Source is immutable. Start a new brief.")
    sql("UPDATE briefs SET title=?,body=?,updated=? WHERE id=? AND uid=?",data.title,data.model_dump_json(exclude_unset=True),int(time.time()),i,user)
    return {"id":i}


from fastapi.exceptions import RequestValidationError

@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    if request.url.path == "/api/signup":
        return JSONResponse({"detail":"Enter a valid email and an 8–128 character password starting with a capital letter and including a number and a special character."},422)
    if request.url.path == "/api/login":
        return JSONResponse({"detail":"Check your email and password."},422)
    return JSONResponse({"detail":"Check field lengths, required values and exact source quotations."},422)

from . import delivery

def mail_ready(user_id):
    return bool(user_id and str(user_id)==os.getenv("MAIL_OWNER_ID") and
        all(os.getenv(k) for k in ("SMTP_HOST","SMTP_EMAIL","SMTP_PASSWORD")))

@app.post("/api/questions/pdf")
def export_questions(data:delivery.Questions,user=Depends(uid)):
    try:
        return Response(delivery.pdf(data.questions),media_type="application/pdf",
            headers={"Content-Disposition":'attachment; filename="questions.pdf"'})
    except ValueError:
        raise HTTPException(422,"This font cannot display some characters. Choose plain text.")

@app.post("/api/questions/send")
def send_questions(data:delivery.Delivery,user=Depends(uid)):
    if not mail_ready(user):
        raise HTTPException(403,"Direct email is not configured for this account.")
    try:
        delivery.deliver(data,os.environ["SMTP_HOST"],os.environ["SMTP_EMAIL"],os.environ["SMTP_PASSWORD"])
    except ValueError:
        raise HTTPException(422,"Unable to prepare this attachment. Try plain text.")
    except (OSError,delivery.smtplib.SMTPException):
        raise HTTPException(502,"Delivery unconfirmed. Check your sent mail and sender settings before retrying.")
    return {"accepted":True}

from . import assistant, handoff

@app.post("/api/assistant")
def ask_assistant(data:assistant.Chat,user=Depends(uid)):
    if data.mode!="review" and not data.message.strip():
        raise HTTPException(422,"Enter a question or client reply.")
    if data.mode=="reply" and len(data.brief.replies)>=16:
        raise HTTPException(422,"This brief already has 16 client replies.")
    try:
        return assistant.assist(data)
    except (httpx.HTTPError,KeyError,IndexError,TypeError,ValueError,RuntimeError):
        raise HTTPException(502,"The review could not be verified. Your brief is unchanged. Check Gemini settings or retry.")

@app.post("/api/translate")
def translate_text(data:assistant.TranslationRequest,user=Depends(uid)):
    if not os.getenv("GEMINI_API_KEY"):
        raise HTTPException(503,"Gemini is not configured. Try browser translation for supported languages.")
    if sum(map(len,data.texts))>50000:
        raise HTTPException(413,"Translate the request and brief separately or shorten the input.")
    try:
        return assistant.translate(data)
    except (httpx.HTTPError,KeyError,IndexError,TypeError,ValueError,RuntimeError):
        raise HTTPException(502,"Incomplete translation. Check the language and Gemini settings or retry.")

@app.post("/api/briefs/pdf")
def export_handoff(data:Brief,user=Depends(uid)):
    try:
        return Response(handoff.handoff(data), media_type="application/pdf",
                        headers={"Content-Disposition":'attachment; filename="freelancer-brief.pdf"'})
    except handoff.BrowserPrintRequired:
        raise HTTPException(422,"browser_print")
