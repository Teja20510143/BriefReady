import json
from io import BytesIO
from unittest.mock import patch
import pytest
from pypdf import PdfReader
from backend.app.analysis import QUICK, Brief, project_checks
from backend.app.assistant import Chat, TranslationRequest, assist, translate


def current_brief():
    return Brief(title="Website brief",source=QUICK,draft=project_checks(QUICK))


def test_new_evidence_and_tampering():
    brief=current_brief()
    update="We need 4 pages. We will provide content and photos. Launch by 15/10/2027."
    result=assist(Chat(mode="reply",brief=brief,message=update))
    assert result["reply"]==update
    fresh=result["review"]
    assert {i.quote for i in fresh.confirmed} >= {"We need 4 pages.","We will provide content and photos."}
    assert set(fresh.missing)=={"Required functionality","Page names and purpose"}
    assert not any("How many pages" in q for q in fresh.questions)
    assert all(i.quote!="quickly" for i in fresh.unclear)
    combined=Brief(source=brief.source,title=brief.title,draft=fresh,replies=[update])
    with pytest.raises(ValueError):
        Brief(source=brief.source,title=brief.title,draft=fresh)
    assert combined.source==brief.source
    assert "Page count and structure" in brief.draft.missing


def test_project_questions():
    q=project_checks("We need a website for appointment booking.")
    assert any("calendar" in t for t in q.questions)
    assert not any("checkout" in t for t in q.questions)
    q=project_checks("Build an online store with a cart.")
    assert any("pay" in t for t in q.questions)
    assert not any("calendar" in t for t in q.questions)


def test_gemini_paths(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY","mock")
    brief=current_brief()
    with patch("backend.app.analysis.httpx.post") as post:
        def fake(data):
            post.return_value.json.return_value={"candidates":[{"finishReason":"STOP",
            "content":{"parts":[{"text":json.dumps(data)}]}}]}
        fake({"answer":"The request is ambiguous.","questions":["What is the date?"]})
        result=assist(Chat(mode="ask",brief=brief,message="What is missing?"))
        assert result["questions"]==["What is the date?"]
        assert "tools" not in post.call_args.kwargs["json"]
        fake(brief.draft.model_dump())
        assert assist(Chat(mode="review",brief=brief))["review"]==brief.draft
        bad=brief.draft.model_dump()
        bad["confirmed"][0]["quote"]="A claim in a private message"
        fake(bad)
        with pytest.raises(ValueError):
            assist(Chat(mode="review",brief=brief,history=[dict(role="user",text=bad["confirmed"][0]["quote"])]))
        fake({"texts":["నమస్కారం"]})
        assert translate(TranslationRequest(language="Telugu",texts=["Hello"])).texts==["నమస్కారం"]
        with pytest.raises(ValueError):
            translate(TranslationRequest(language="Telugu",texts=["Hello","Website"]))
        fake({"incomplete":True})
        with pytest.raises(ValueError):
            translate(TranslationRequest(language="French",texts=["Hello"]))


def test_handoff_pdf():
    from backend.app.handoff import handoff, BrowserPrintRequired
    brief=current_brief()
    brief.replies=["We need a portfolio."]
    doc=PdfReader(BytesIO(handoff(brief)))
    text="\n".join(p.extract_text() for p in doc.pages)
    assert "PRIVATE" in text and "Confirmed scope" in text and QUICK in text
    assert "We need a portfolio." in text
    assert len(doc.pages)==2
    brief.title="తెలుగు"
    with pytest.raises(BrowserPrintRequired):
        handoff(brief)
    brief.title="Long request"
    brief.source+="\n"+"a"*11500
    assert len(PdfReader(BytesIO(handoff(brief))).pages)>2
