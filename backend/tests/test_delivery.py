from backend.app import delivery
from unittest.mock import patch
from pypdf import PdfReader
from io import BytesIO
import pytest

def test_email():
    with patch.object(delivery.smtplib,"SMTP_SSL") as smtp:
        send=smtp.return_value.__enter__.return_value.send_message
        for fmt in ("text","pdf"):
            qs=["How many pages?","Who supplies the content?"]
            data=delivery.Delivery(questions=qs,recipient="client@example.com",format=fmt)
            delivery.deliver(data,"smtp.invalid","sender@example.com","dummy")
            msg=send.call_args.args[0]
            assert msg["To"]==data.recipient
            if fmt=="text":
                assert msg.get_content().strip()=="\n".join(qs)
            else:
                parts=list(msg.iter_parts())
                assert len(parts)==1 and parts[0].get_filename()=="questions.pdf"
                reader=PdfReader(BytesIO(parts[0].get_payload(decode=True)))
                assert reader.pages[0].extract_text().splitlines()==qs
        with pytest.raises(ValueError):
            delivery.Delivery(questions=qs,recipient="a@example.org\nBcc: other@example.org",format="text")
