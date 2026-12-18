#!/usr/bin/env python3
"""Adds the polish layer to every page (idempotent):
 - links public/css/polish.css after style.css
 - lazy-loads images that are below the fold (not the logo or banner)
 - gives the logo a text description
 - gives each page its own meta description (from its first paragraph)
"""
import re, html, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent / "deploy"
GENERIC = ("3D Cellular is committed to developing the best and most current automation software",)

def first_paragraph(s):
    m = re.search(r'<div class="contentLeft">(.*?)</div>\s*</div>\s*<div class="col-lg-4">', s, re.S)
    if not m:
        return ""
    for p in re.findall(r"<p[^>]*>(.*?)</p>", m.group(1), re.S):
        t = html.unescape(re.sub(r"<[^>]+>", " ", p))
        t = re.sub(r"\s+", " ", t).strip()
        if len(t) >= 50:
            return t if len(t) <= 155 else t[:152].rsplit(" ", 1)[0] + "..."
    return ""

def lang_of(s):
    m = re.search(r'<html lang="(\w+)"', s)
    return m.group(1) if m else "en"

changed = 0
for f in sorted(ROOT.glob("*.html")):
    s = f.read_text(encoding="utf-8")
    t = s
    if "polish.css" not in t:
        t = t.replace('<link rel="stylesheet" href="/public/css/style.css">',
                      '<link rel="stylesheet" href="/public/css/style.css">\n    <link rel="stylesheet" href="/public/css/polish.css">', 1)
    if "nav-active.js" not in t:
        t = t.replace('<script src="/public/js/script.js"></script>', '<script src="/public/js/script.js"></script>\n    <script src="/public/js/nav-active.js"></script>', 1)
    # logo description
    alt = "3D Cellular" if lang_of(t) == "en" else "3D Cellular"
    t = t.replace('<img src="/public/images/logo.png" class="img-fluid" alt="">',
                  '<img src="/public/images/logo.png" class="img-fluid" alt="%s">' % alt, 1)
    # lazy loading: only images inside the main content area
    def lazy(m):
        i = m.group(0)
        return i if "loading=" in i else i[:-1].rstrip("/ ") + ' loading="lazy" decoding="async">'
    head, sep, tail = t.partition('<section class="contentBox">')
    if sep:
        tail = re.sub(r"<img\b[^>]*>", lazy, tail)
        t = head + sep + tail
    # per-page description
    desc = first_paragraph(t)
    if desc:
        t = re.sub(r'(<meta name="description"\s+content=")[^"]*(")',
                   lambda m: m.group(1) + html.escape(desc, quote=True) + m.group(2), t, count=1, flags=re.S)
        t = re.sub(r'(<meta name="title" content=")[^"]*(")',
                   lambda m: m.group(1) + html.escape(re.findall(r"<title>(.*?)</title>", t)[-1], quote=True) + m.group(2), t, count=1)
    if t != s:
        f.write_text(t, encoding="utf-8"); changed += 1
print("polish applied to %d pages" % changed)
