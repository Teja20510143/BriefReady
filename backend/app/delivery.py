from io import BytesIO
from email.message import EmailMessage
import smtplib
import ssl
from typing import Literal
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pydantic import BaseModel, Field, ConfigDict, field_validator

pdfmetrics.registerFont(TTFont("QuestionText","Vera.ttf"))

class Questions(BaseModel):
    model_config=ConfigDict(extra="forbid")
    questions:list[str]=Field(min_length=1,max_length=40)

    @field_validator("questions")
    @classmethod
    def clean(cls,items):
        if any(not q.strip() or len(q)>1000 or any(ord(c)<32 and c not in "\n\r\t" for c in q) for q in items):
            raise ValueError("Invalid question")
        return [q.strip() for q in items]

class Delivery(Questions):
    recipient:str=Field(max_length=254,pattern=r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,63}$")
    format:Literal["text","pdf"]

def pdf(items):
    font=pdfmetrics.getFont("QuestionText")
    if any(ord(c) not in font.face.charToGlyph for q in items for c in q if not c.isspace()):
        raise ValueError("Use text for unsupported characters")
    buf=BytesIO()
    doc=SimpleDocTemplate(buf,pagesize=A4,leftMargin=52,rightMargin=52,topMargin=58,bottomMargin=55)
    style=ParagraphStyle("Question",fontName="QuestionText",fontSize=12,leading=19,spaceAfter=16,textColor="#19151a")
    doc.build([Paragraph(escape(q).replace("\n","<br/>"),style) for q in items])
    return buf.getvalue()

def deliver(data,host,sender,password):
    msg=EmailMessage()
    msg["Subject"]="Project clarification questions"
    msg["From"]=sender
    msg["To"]=data.recipient
    if data.format=="text":
        msg.set_content("\n".join(data.questions))
    else:
        msg.add_attachment(pdf(data.questions),maintype="application",subtype="pdf",filename="questions.pdf")
    with smtplib.SMTP_SSL(host,465,context=ssl.create_default_context(),timeout=15) as server:
        server.login(sender,password)
        server.send_message(msg)

