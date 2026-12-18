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

import urllib.parse
SITE = "https://3d-cellular.com"
FRENCH = {"accueil", "produits", "service", "soutien", "à-propos-de-nous", "nous-contacter", "recherche", "notre-equipe"}
changed = 0
for f in sorted(ROOT.glob("*.html")):
    s = f.read_text(encoding="utf-8")
    t = s
    # jQuery: local 3.7.1 instead of the 2013 copy loaded from a third-party host
    t = t.replace('<script src="//ajax.googleapis.com/ajax/libs/jquery/1.9.1/jquery.min.js"></script>',
                  '<script src="/public/js/jquery-3.7.1.min.js"></script>')
    # keep one <title> only (the last one wins, the first one is the stale original)
    ts = list(re.finditer(r"<title>.*?</title>\s*", t, re.S))
    if len(ts) > 1:
        last = ts[-1].group(0).strip()
        o, pos = t[:ts[0].start()] + last + "\n    ", ts[0].end()
        for x in ts[1:]:
            o += t[pos:x.start()]; pos = x.end()
        t = o + t[pos:]
    # French pages were marked lang="en": correct that
    if f.stem in FRENCH:
        t = t.replace('<html lang="en">', '<html lang="fr">', 1)
    # French pages all shared one title: use each page's own heading
    if f.stem in FRENCH and f.stem not in ("accueil", "recherche", "notre-equipe", "404"):
        h = re.search(r'<div class="contentLeft">\s*<h2[^>]*>(.*?)</h2>', t, re.S)
        if h:
            title = html.unescape(re.sub(r"<[^>]+>", "", h.group(1))).strip()
            tt = list(re.finditer(r"<title>.*?</title>", t))
            if tt and title:
                t = t[:tt[-1].start()] + "<title>%s - 3d-cellular.com</title>" % html.escape(title, quote=False) + t[tt[-1].end():]
    # icons, canonical link and share tags
    if "<!-- seo-extras -->" not in t and f.stem != "404":
        stem = "home" if f.stem == "index" else f.stem
        url = SITE + "/" + urllib.parse.quote(stem)
        ttl = html.escape(re.findall(r"<title>(.*?)</title>", t)[-1], quote=True)
        dm = re.search(r'<meta name="description"\s+content="([^"]*)"', t)
        d = dm.group(1) if dm else ""
        extras = ('    <!-- seo-extras -->\n'
                  '    <link rel="icon" type="image/png" sizes="32x32" href="/public/images/favicon-32.png">\n'
                  '    <link rel="icon" type="image/png" sizes="16x16" href="/public/images/favicon-16.png">\n'
                  '    <link rel="apple-touch-icon" href="/public/images/apple-touch-icon.png">\n'
                  '    <link rel="canonical" href="%s">\n'
                  '    <meta property="og:type" content="website">\n'
                  '    <meta property="og:site_name" content="3D Cellular">\n'
                  '    <meta property="og:title" content="%s">\n'
                  '    <meta property="og:description" content="%s">\n'
                  '    <meta property="og:url" content="%s">\n'
                  '    <meta property="og:image" content="%s/public/images/share-image.png">\n'
                  '    <meta name="twitter:card" content="summary_large_image">\n'
                  '    <meta name="theme-color" content="#0e5972">\n' % (url, ttl, d, url, SITE))
        t = t.replace("</head>", extras + "</head>", 1)
    if "polish.css" not in t:
        t = t.replace('<link rel="stylesheet" href="/public/css/style.css">',
                      '<link rel="stylesheet" href="/public/css/style.css">\n    <link rel="stylesheet" href="/public/css/polish.css">', 1)
    if "nav-active.js" not in t:
        t = t.replace('<script src="/public/js/script.js"></script>', '<script src="/public/js/script.js"></script>\n    <script src="/public/js/nav-active.js"></script>', 1)
    # logo description
    alt = "3D Cellular"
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
