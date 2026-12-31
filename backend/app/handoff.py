"""Freelancer-only planning PDF. This module is separate from client delivery."""
import re
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
from reportlab.platypus.doctemplate import LayoutError
from .analysis import Brief

pdfmetrics.registerFont(TTFont("BriefText","Vera.ttf"))
pdfmetrics.registerFont(TTFont("BriefHeading","VeraBd.ttf"))
INK="#181B26"
RED="#B81736"
MUTED="#495366"
W,H=A4


class BrowserPrintRequired(ValueError):
    pass


def handoff(brief:Brief):
    buffer=BytesIO()
    doc=SimpleDocTemplate(buffer,pagesize=A4,leftMargin=39,rightMargin=39,topMargin=69,
        bottomMargin=57,title="Freelancer project brief",author="BriefReady")
    story=[]
    d=brief.draft

    def frame(c,_):
        c.saveState()
        c.setFillColor(colors.HexColor(INK))
        c.setFont("BriefHeading",15)
        c.drawString(45,H-45,"Brief")
        c.setFillColor(colors.HexColor(RED))
        c.drawString(45+pdfmetrics.stringWidth("Brief","BriefHeading",15),H-45,"Ready")
        c.setFont("BriefHeading",8)
        c.drawRightString(W-45,H-44,"FREELANCER COPY   /   PRIVATE")
        c.setStrokeColor(colors.HexColor("#DDE0E6"))
        for y in (H-57,44):
            c.line(45,y,W-45,y)
        c.setFont("BriefText",8)
        c.setFillColor(colors.HexColor(MUTED))
        c.drawString(45,28,"Working brief   /   Verify open decisions with the client before committing.")
        c.drawRightString(W-45,28,str(c.getPageNumber()).zfill(2))
        c.restoreState()

    def line(value,size=10,bold=False,color=INK,before=0,after=5,keep=False,indent=0):
        value=value.replace("\r\n","\n").replace("\r","\n").replace("\t","    ")
        face="BriefHeading" if bold else "BriefText"
        chars=pdfmetrics.getFont(face).face.charToGlyph
        if any(c!="\n" and ord(c) not in chars for c in value):
            raise BrowserPrintRequired()
        # A run of <br/> tags at a page boundary can leave ReportLab with
        # an empty fragment list. Let each line wrap and paginate independently.
        rows=[(i,s) for i,s in enumerate(value.split("\n")) if s.strip()]
        leading=size*1.43
        for pos,(index,text) in enumerate(rows):
            last=pos==len(rows)-1
            # Keep single line breaks tight and use one gap between paragraphs.
            gap=before if pos==0 else (leading if index>rows[pos-1][0]+1 else 0)
            style=ParagraphStyle("line",fontName=face,fontSize=size,leading=leading,
                textColor=colors.HexColor(color),spaceBefore=gap,spaceAfter=after if last else 0,
                leftIndent=indent,keepWithNext=keep and last,allowWidows=1,allowOrphans=1,
                splitLongWords=True)
            story.append(Paragraph(escape(text),style))

    def heading(number,text):
        line(number+"   /   "+text,13,True,RED,10,6,True)

    def evidence(item):
        src="Original request" if item.quote in brief.source else next(
            "Reply "+str(i) for i,s in enumerate(brief.replies,1) if item.quote in s)
        if item.note==item.quote:
            line(src+'   /   "'+item.quote+'"',10,after=8)
        else:
            line(item.note,10,True,keep=len(item.note)+len(item.quote)<550)
            line(src+'   /   "'+item.quote+'"',9,False,MUTED,after=8,indent=12)

    line(brief.title,21,True,after=9)
    metrics=Table([[str(len(d.confirmed)),str(len(d.missing)),str(len(d.questions))],
                   ["Confirmed items","Open decisions","Client questions"]],colWidths=[(W-90)/3]*3)
    metrics.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,-1),colors.HexColor("#F2F3F7")),
        ("FONTNAME",(0,0),(-1,0),"BriefHeading"),("FONTNAME",(0,1),(-1,1),"BriefText"),
        ("FONTSIZE",(0,0),(-1,0),15),("FONTSIZE",(0,1),(-1,1),9),
        ("TEXTCOLOR",(0,0),(-1,-1),colors.HexColor(INK)),("TOPPADDING",(0,0),(-1,0),12),
        ("BOTTOMPADDING",(0,1),(-1,1),10),("LEFTPADDING",(0,0),(-1,-1),14)]))
    story.extend([metrics,Spacer(1,4)])
    heading("01","Confirmed scope and evidence")
    if not d.confirmed:
        line("No confirmed requirements recorded. Review the client text before planning the build.",color=MUTED)
    for item in d.confirmed:
        evidence(item)
    heading("02","Wording to clarify")
    for item in d.unclear:
        evidence(item)
    if not d.unclear:
        line("No ambiguous phrases flagged.",color=MUTED)
    heading("03","Decisions before implementation")
    for gap in d.missing:
        line("[  ]   "+gap)
    if not d.missing:
        line("No gaps flagged. Check for unanswered questions below.",color=MUTED)
    heading("04","Suggested work plan")
    line("Planning guidance only. These steps and proposals do not imply client approval.",9,color=MUTED)
    if d.missing or d.unclear or d.questions:
        line("[  ]   Resolve the open questions and record the client's answers before estimating work.")
    if d.confirmed:
        line("[  ]   Map each confirmed requirement to an implementation task and agree how to test it.")
    scope=" ".join(item.note for item in d.confirmed)
    for pattern,task in (
        (r"website|pages?\b","Sketch the page map and confirm the purpose of each page before starting layouts."),
        (r"content|copy|photos","Create an asset list for each page and record who will deliver each item."),
        (r"booking|appointment","Confirm availability rules, then test successful and conflicting bookings."),
        (r"cart|order|checkout","Map the order flow and ask the client to verify each step before implementation."),
        (r"contact form|enquiry","Check the destination and test both successful and failed form submissions."),
        (r"dashboard|account|portal","Agree on the access rules and test each role separately.")):
        if re.search(pattern,scope,re.I):
            line("[  ]   "+task)
    for proposal in d.proposed:
        line(("[x]" if proposal.done else "[  ]")+"   Proposed, unconfirmed: "+proposal.title)
    line("[  ]   Review the build with the client against the agreed scope.")
    story.append(PageBreak())
    line("Client review and source record",18,True)
    heading("05","Clarification questions")
    if not d.questions:
        line("No questions recorded.",color=MUTED)
    for n,question in enumerate(d.questions,1):
        line(f"{n:02d}    {question}",after=8)
    heading("06","Original client request")
    line(brief.source)
    if brief.translation:
        line("Working translation / "+brief.translation.language,10,True,RED,8,5,True)
        line(brief.translation.text,color=MUTED)
    for n,reply in enumerate(brief.replies,1):
        line(f"Client reply {n}",10,True,RED,8,5,True)
        line(reply)
    try:
        doc.build(story,onFirstPage=frame,onLaterPages=frame)
    except (LayoutError, IndexError) as error:
        # Keep the fallback limited to PDF layout. No draft text in error responses.
        raise BrowserPrintRequired() from error
    return buffer.getvalue()
