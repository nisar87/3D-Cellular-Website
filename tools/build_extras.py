#!/usr/bin/env python3
"""Builds 404.html, sitemap.xml and robots.txt."""
import re, html, pathlib, datetime, urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent / "deploy"
SITE = "https://3d-cellular.com"

# ---- 404 page, built from the company profile page so it has the same header, menu and footer
s = (ROOT / "company-profile.html").read_text(encoding="utf-8")
body = '''<div class="contentLeft">
                        <h2>Page not found</h2>
                        <p>Sorry, we could not find the page you were looking for. It may have moved, or the address may be mistyped.</p>
                        <p>You can go back to the <a href="/home">home page</a>, look at our <a href="/product-overview">products</a> and <a href="/services">services</a>, or <a href="/contact-us">contact us</a> and we will help you find what you need.</p>
                        <p>Vous cherchez la version française&nbsp;? <a href="/accueil">Retourner à l'accueil</a>.</p>
                    </div>
                </div>
                <div class="col-lg-4">'''
s = re.sub(r'<div class="contentLeft">.*?</div>\s*</div>\s*<div class="col-lg-4">', lambda m: body, s, count=1, flags=re.S)
tt = list(re.finditer(r"<title>.*?</title>", s))[-1]
s = s[:tt.start()] + "<title>Page not found - 3d-cellular.com</title>" + s[tt.end():]
s = re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="noindex, follow">', s, count=1)
s = re.sub(r'    <!-- seo-extras -->.*?(?=</head>)', '', s, flags=re.S)
(ROOT / "404.html").write_text(s, encoding="utf-8")

# ---- sitemap
skip = {"index", "search", "recherche", "404"}
today = datetime.date.today().isoformat()
urls = []
for f in sorted(ROOT.glob("*.html")):
    if f.stem in skip:
        continue
    urls.append(SITE + "/" + urllib.parse.quote(f.stem))
xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for u in urls:
    xml.append("  <url><loc>%s</loc><lastmod>%s</lastmod></url>" % (html.escape(u), today))
xml.append("</urlset>")
(ROOT / "sitemap.xml").write_text("\n".join(xml) + "\n", encoding="utf-8")

# ---- robots
(ROOT / "robots.txt").write_text("User-agent: *\nAllow: /\nDisallow: /search\nDisallow: /recherche\n\nSitemap: %s/sitemap.xml\n" % SITE, encoding="utf-8")
print("404.html, sitemap.xml (%d urls) and robots.txt written" % len(urls))
