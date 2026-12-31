import os, tempfile, json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
tmp=tempfile.TemporaryDirectory()
base="http://127.0.0.1:8000"
os.environ.update(DB_PATH=str(Path(tmp.name)/"test.db"),APP_ENV="development",BASE_URL=base,GEMINI_API_KEY="")
from backend.app.main import app,sql
from backend.app.analysis import SAMPLE,parse
def client():
    return TestClient(app,base_url=base,headers={"origin":base,"x-briefready":"1"})

def test_workflow():
    c=client()
    for url in ["/","/health","/static/styles.css","/static/app.js","/docs"]:
        assert c.get(url).status_code==200
    assert c.get("/api/briefs").status_code==401
    creds=dict(email="one@example.org",password="Local-test-1234")
    assert c.post("/api/signup",json=creds,headers={"origin":"https://evil.invalid"}).status_code==403
    assert c.post("/api/signup",json=creds).status_code==200
    assert sql("SELECT password FROM users")[0][0].startswith("$argon2id")
    assert c.post("/api/signup",json=creds).status_code==409
    r=c.post("/api/analyze",json={"source":"Build a modern website quickly"}).json()
    assert len(r["confirmed"])==1 and r["confirmed"][0]["note"]=="Build a website"
    assert [v["quote"] for v in r["unclear"]]==["modern","quickly"]
    assert len(r["missing"])==4 and len(r["questions"])==5 and not r["proposed"]
    d=c.post("/api/analyze",json={"source":SAMPLE}).json()
    assert parse(SAMPLE,json.dumps(d)).confirmed
    v=dict(title="Bakery",source=SAMPLE,draft=d)
    key=c.post("/api/briefs",json=v).json()["id"]
    path="/api/briefs/"+str(key)
    v["title"]="Updated"
    assert c.put(path,json=v).status_code==200
    assert c.get(path).json()==v
    d["confirmed"][0]["quote"]="invented"
    assert c.put(path,json=v).status_code==422
    for raw in ["invalid","{}",json.dumps(d)]:
        with pytest.raises(ValueError):
            parse(SAMPLE,raw)
    old=c.cookies["br"]
    c.post("/api/logout",json={})
    c.cookies.set("br",old)
    assert c.get(path).status_code==401
    c.cookies.clear()
    assert c.post("/api/login",json={**creds,"password":"wrong-password"}).status_code==401
    assert c.post("/api/login",json=creds).status_code==200
    assert len(c.get("/api/briefs").json())==1
    other=client()
    other.post("/api/signup",json={**creds,"email":"two@example.org"})
    assert other.get(path).status_code==404
    assert other.put(path,json=c.get(path).json()).status_code==404
    assert other.get("/api/briefs").json()==[]


@pytest.mark.parametrize("value", [
    "Start1!",          # 7 characters
    "testAb1!",         # uppercase appears later
    "1Start!s",         # first character must be uppercase
    "Abcdefg!",         # no number
    "Abcdefg1",         # no symbol
    "Abcdef1 ",         # whitespace is not a symbol
    "A1!" + "a"*126,    # over the limit
])
def test_invalid_registration(value):
    from backend.app.main import Registration
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        Registration(email="rules@example.org", password=value)

def test_password_endpoints():
    from backend.app.main import ph
    c=client()
    data={"email":"rules@example.org","password":"Abcdef1!"}
    invalid="legacy-invalid-1"
    result=c.post("/api/signup",json={**data,"password":invalid})
    assert result.status_code==422 and invalid not in result.text
    assert not sql("SELECT 1 FROM users WHERE email=?",data["email"])
    assert c.post("/api/signup",json=data).status_code==200
    assert c.post("/api/logout",json={}).is_success
    assert c.post("/api/login",json=data).status_code==200
    legacy={"email":"returning@example.org","password":"old-password"}
    sql("INSERT INTO users(email,password) VALUES(?,?)",legacy["email"],ph.hash(legacy["password"]))
    assert client().post("/api/login",json=legacy).status_code==200

def test_password_max_length():
    from backend.app.main import Registration
    value="A1#" + "a"*125
    assert Registration(email="limit@example.org",password=value).password==value

def test_account_appearance():
    from io import BytesIO
    from PIL import Image
    first, second = client(), client()
    theme = "/api/profile/theme"
    logo = "/api/profile/logo"
    assert first.get(logo).status_code == 401
    assert first.put(theme,json={"theme":"dark"}).status_code == 401
    for index, person in enumerate((first,second)):
        creds = {"email":f"style{index}@example.org","password":"Example-123!"}
        assert person.post("/api/signup",json=creds).is_success
        assert person.get("/api/me").json()["has_logo"] is False
    assert first.put(theme,json={"theme":"red"}).status_code == 422
    assert first.put(theme,json={"theme":"light"},headers={"origin":"https://bad.invalid"}).status_code == 403
    assert first.put(theme,json={"theme":"light"}).is_success
    headers={"content-type":"application/octet-stream"}
    assert first.put(logo,content=b"not a raster",headers=headers).status_code==422
    pixels=bytes([128,20,90,255])*(160*160)
    assert first.put(logo,content=pixels,headers=headers).is_success
    data=first.get("/api/me").json()
    assert data["theme"]=="light" and data["has_logo"]
    assert first.put(theme,json={"theme":"dark"}).is_success
    result=first.get(logo)
    assert result.headers["content-type"]=="image/png"
    assert Image.open(BytesIO(result.content)).tobytes()==pixels
    assert second.get("/api/me").json()["theme"] is None
    assert second.get(logo).status_code==404
    assert second.request("DELETE",logo,json={}).is_success
    assert first.get(logo).is_success
    assert first.request("DELETE",logo,json={}).is_success
    assert first.get(logo).status_code==404
    assert first.get("/api/me").json()["theme"]=="dark"

def test_project_tools(monkeypatch):
    from backend.app.analysis import QUICK,project_checks
    from backend.app.main import limits
    limits.clear()
    c=client()
    body=dict(title="Website",source=QUICK,draft=project_checks(QUICK).model_dump())
    chat=dict(brief=body,mode="ask",message="Which pages?")
    for url,payload in [("assistant",chat),("translate",dict(language="Hindi",texts=["Text"])),("briefs/pdf",body)]:
        assert c.post("/api/"+url,json=payload).status_code==401
    assert c.post("/api/signup",json=dict(email="writer@example.org",password="Sample-1234")).is_success
    assert c.post("/api/assistant",json=chat,headers={"origin":"https://bad.invalid"}).status_code==403
    assert c.post("/api/assistant",json=chat).json()["questions"]
    assert c.post("/api/translate",json=dict(language="Spanish",texts=["App"])).status_code==503
    assert c.post("/api/briefs/pdf",json=body).content.startswith(b"%PDF")
    body["replies"]=["I will provide the photos."]
    body["translation"]={"language":"Spanish","text":"Un sitio web"}
    key=c.post("/api/briefs",json=body).json()["id"]
    url="/api/briefs/"+str(key)
    assert c.get(url).json()==body
    assert c.put(url,json={**body,"replies":[]}).status_code==409
    assert c.put(url,json={**body,"replies":["Other text"]}).status_code==409
    limits.clear()


def test_private_pdf_with_multiline_email_at_page_break():
    from io import BytesIO
    from pypdf import PdfReader
    from backend.app.main import limits

    # This spacing puts an empty line on a page boundary in the original renderer.
    sentence = "Please review our requirements and contact us with questions. "
    source = "\n\n".join((sentence * n).strip() for n in [4] * 11 + [2, 3, 1])
    item = {"quote": "review our requirements", "note": "Request a review"}
    data = dict(title="Project brief", source=source, draft=dict(
        confirmed=[item] * 24, unclear=[item] * 4, missing=["Open point"] * 4,
        proposed=[{"title": "Plan it"}] * 3, questions=["When do you need this?"] * 6))
    limits.clear()
    c = client()
    assert c.post("/api/signup", json=dict(email="pdf@example.org", password="Sample-1234")).is_success
    path = "/api/briefs/pdf"
    system_font = c.post(path, json={**data, "title": "Project brief 📄"})
    assert system_font.status_code == 422 and system_font.json()["detail"] == "browser_print"
    response = c.post(path, json=data)
    assert response.status_code == 200 and response.headers["content-type"] == "application/pdf"
    doc = PdfReader(BytesIO(response.content))
    assert len(doc.pages) > 2
    pages = [page.extract_text() for page in doc.pages]
    assert all("PRIVATE" in text for text in pages)
    # The running header and footer are drawn before the body on every page.
    # Strip them so a sentence spanning two pages can be checked in full.
    bodies = [text.split(f"\n{n:02d}\n", 1)[1] for n, text in enumerate(pages, 1)]
    joined = " ".join(" ".join(bodies).split())
    assert joined.count("Request a review") == 28
    assert joined.count("When do you need this?") == 6
    assert "Suggested work plan" in joined and "Original client request" in joined
    assert joined.split("Original client request ", 1)[1] == " ".join(source.split())
    limits.clear()


def test_login_page_is_the_only_signed_out_entry():
    from backend.app.main import limits
    limits.clear()
    browser = client()
    other = client()
    def login_screen(page):
        assert page.status_code == 200
        assert page.headers["cache-control"] == "no-store"
        assert 'id="auth"' in page.text and 'id="email"' in page.text
        assert 'id="desk"' not in page.text and 'id="backDesk"' not in page.text
        assert 'static/app.js' not in page.text
    login_screen(browser.get("/"))
    login_screen(browser.get("/?signin=failed"))
    for asset in ("login.js", "session.js", "login.css"):
        assert browser.get("/static/" + asset).status_code == 200
    creds = {"email":"first-screen@example.org","password":"Test-user-452"}
    assert browser.post("/api/signup", json=creds).is_success
    assert 'id="desk"' in browser.get("/").text
    assert 'id="auth"' not in browser.get("/").text
    login_screen(other.get("/"))
    assert browser.post("/api/logout",json={}).is_success
    login_screen(browser.get("/"))
    assert browser.get("/api/briefs").status_code == 401
    assert browser.post("/api/login",json=creds).is_success
    assert 'id="desk"' in browser.get("/").text
    owner = browser.get("/api/me").json()["owner"]
    sql("UPDATE sessions SET expires=0 WHERE uid=?", owner)
    login_screen(browser.get("/"))
    assert browser.get("/api/briefs").status_code == 401
    limits.clear()
