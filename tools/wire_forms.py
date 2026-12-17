#!/usr/bin/env python3
"""Point the contact and careers forms at the new browser script.

Run from the repository root:  python3 tools/wire_forms.py   (safe to run again)
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "deploy"
SCRIPT_TAGS = (
    '<script src="/public/js/script.js"></script>\n'
    '    <script src="/public/js/form-config.js"></script>\n'
    '    <script src="/public/js/site-forms.js"></script>'
)


def wire(text: str) -> str:
    # form no longer posts to the old Laravel server
    text = re.sub(r'(<form class="contFormm") action="[^"]*"\s*method="post"', r'\1 action="#" method="post"', text)
    # old picture captcha -> empty span, filled with a question by site-forms.js
    text = re.sub(r'<span><img src="/captcha/default\?[^"]*"\s*></span>', '<span></span>', text)
    # old inline scripts that talked to the Laravel server
    def drop(m):
        body = m.group(0)
        return "" if ("reload-captcha" in body or "contFormm22" in body) else body
    text = re.sub(r"<script(?![^>]*\bsrc)[^>]*>.*?</script>", drop, text, flags=re.S)
    # stale Laravel security token inside the form
    def clean_form(m):
        return re.sub(r'\s*<input type="hidden" name="_token"[^>]*>', "", m.group(0))
    text = re.sub(r'<form class="contFormm".*?</form>', clean_form, text, flags=re.S)
    if "site-forms.js" not in text:
        text = text.replace('<script src="/public/js/script.js"></script>', SCRIPT_TAGS, 1)
    return text


if __name__ == "__main__":
    n = 0
    for f in sorted(ROOT.glob("*.html")):
        t = f.read_text(encoding="utf-8", newline="")
        if 'class="contFormm"' not in t:
            continue
        new = wire(t)
        if new != t:
            f.write_text(new, encoding="utf-8", newline="")
            n += 1
            print("wired", f.name)
    print(f"{n} pages updated")
