"""Inline src/ into one self-contained index.html.

Run:  python attendee-doc/build.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"

TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lion's Rock Airways · DevFest HK 2026 hands-on</title>
<meta name="description" content="Step-by-step guide for the DevFest Hong Kong 2026 MCP + agents hands-on session.">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Ccircle cx='4' cy='4' r='3' fill='%234285F4'/%3E%3Ccircle cx='12' cy='4' r='3' fill='%23EA4335'/%3E%3Ccircle cx='4' cy='12' r='3' fill='%23FBBC04'/%3E%3Ccircle cx='12' cy='12' r='3' fill='%2334A853'/%3E%3C/svg%3E">
<style>
@@CSS@@
</style>
</head>
<body>
@@BODY@@
<script>
@@JS@@
</script>
</body>
</html>
"""


def main():
    css = (SRC / "styles.css").read_text(encoding="utf-8")
    js = (SRC / "app.js").read_text(encoding="utf-8")
    body = (SRC / "content.html").read_text(encoding="utf-8")
    head, rest = TEMPLATE.split("@@CSS@@")
    mid, tail = rest.split("@@BODY@@")
    pre_js, end = tail.split("@@JS@@")
    out = head + css + mid + body + pre_js + js + end
    (ROOT / "index.html").write_text(out, encoding="utf-8", newline="\n")
    print(f"built {ROOT / 'index.html'} ({len(out):,} bytes)")


if __name__ == "__main__":
    main()
