"""Write a shortcut to the running BriefReady site. Login requires the server."""
from html import escape
from pathlib import Path
import os
import sys
from urllib.parse import urlsplit


def launcher(origin):
    origin = origin.strip().rstrip("/")
    url = urlsplit(origin)
    if (url.scheme not in {"http", "https"} or not url.hostname
            or url.username or url.password or url.path or url.query or url.fragment):
        raise ValueError("Set BASE_URL to your BriefReady server origin.")
    target = escape(origin + "/", quote=True)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Open BriefReady</title>
<meta http-equiv="refresh" content="0;url={target}">
</head>
<body>
<p>Start the BriefReady server, then <a href="{target}">open BriefReady to sign in</a>.</p>
</body>
</html>
"""


if __name__ == "__main__":
    output = Path(sys.argv[1] if len(sys.argv) > 1 else "BriefReady.html")
    output.write_text(launcher(os.getenv("BASE_URL", "http://127.0.0.1:8000")), encoding="utf-8")
    print("Wrote", output)
