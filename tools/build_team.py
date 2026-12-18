#!/usr/bin/env python3
"""Builds the Our Team pages (English and French) from existing pages.

Draft mode: pages are hidden from search engines, the site search and the menu.
Set PUBLISHED = True once the company has approved the page.
"""
import re, pathlib, html

ROOT = pathlib.Path(__file__).resolve().parent.parent / "deploy"
PUBLISHED = True

PEOPLE = [  # name, (title en, title fr), group, (dept en, dept fr)
    ("Jeff Sajedi", ("President", "Président"), "lead", ("Leadership", "Direction")),
    ("Leo Prendergast", ("Product Manager", "Chef de produit"), "lead", ("Product", "Produit")),
    ("Igor Erokhin", ("Senior Software Engineer", "Ingénieur logiciel senior"), "crew", ("Software Engineering", "Génie logiciel")),
    ("Nisar Ahmad", ("Senior Software Engineer", "Ingénieur logiciel senior"), "crew", ("Software Engineering", "Génie logiciel")),
    ("Khalid Sohail", ("Senior Software Engineer", "Ingénieur logiciel senior"), "crew", ("Software Engineering", "Génie logiciel")),
    ("Kamran Sohail", ("Senior Software QA Engineer", "Ingénieur senior en assurance qualité logicielle"), "crew", ("Quality Assurance", "Assurance qualité")),
]

TEXT = {
    0: dict(file="our-team.html", template="company-profile.html", title="Our Team - 3d-cellular.com",
            h2="Our Team", intro="The people behind 3D Cellular's wireless automation tools.",
            lead="Leadership", crew="Engineering and quality"),
    1: dict(file="notre-equipe.html", template="à-propos-de-nous.html", title="Notre équipe - 3d-cellular.com",
            h2="Notre équipe", intro="Les personnes derrière les outils d'automatisation sans fil de 3D Cellular.",
            lead="Direction", crew="Génie et qualité"),
}

def initials(name):
    p = name.split()
    return (p[0][0] + p[-1][0]).upper()

def card(person, i, n):
    name, title, _, dept = person
    return ('<div class="team-card" style="--i:%d"><div class="team-banner" aria-hidden="true"></div>'
            '<div class="team-avatar" aria-hidden="true">%s</div>'
            '<h3>%s</h3><p class="team-role">%s</p><p class="team-dept">%s</p></div>'
            % (n, initials(name), html.escape(name), html.escape(title[i]), html.escape(dept[i])))

def build(i):
    t = TEXT[i]
    s = (ROOT / t["template"]).read_text(encoding="utf-8")
    body = ['<div class="contentLeft">', '<h2>%s</h2>' % t["h2"], '<p class="team-intro">%s</p>' % t["intro"]]
    for g in ("lead", "crew"):
        body.append('<h5 class="team-label">%s</h5><div class="team-grid %s">' % (t[g], g))
        body += [card(p, i, n) for n, p in enumerate([q for q in PEOPLE if q[2] == g])]
        body.append('</div>')
    body.append('</div>\n                </div>\n                <div class="col-lg-4">')
    s = re.sub(r'<div class="contentLeft">.*?</div>\s*</div>\s*<div class="col-lg-4">',
               lambda m: "\n".join(body), s, count=1, flags=re.S)
    s = re.sub(r"    <!-- seo-extras -->.*?(?=</head>)", "", s, flags=re.S)  # polish.py adds the right ones
    titles = list(re.finditer(r"<title>.*?</title>", s))
    last = titles[-1]
    s = s[:last.start()] + "<title>%s</title>" % t["title"] + s[last.end():]
    if "team.css" not in s:
        s = s.replace("</head>", '    <link rel="stylesheet" href="/public/css/team.css">\n</head>', 1)
    robots = "index, follow" if PUBLISHED else "noindex, nofollow"
    s = re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="%s">' % robots, s, count=1)
    (ROOT / t["file"]).write_text(s, encoding="utf-8")

EN_ITEM = '<li><a href="/company-profile">Company Profile</a></li>'
FR_NAV = re.compile(r'<li class="nav-item">\s*<a class="nav-link" href="/%C3%A0-propos-de-nous">\s*À propos de nous\s*</a>\s*</li>')
FR_NEW = (
    '<li class="nav-item">\n'
    '                                        <a class="nav-link" href="/%C3%A0-propos-de-nous"> À propos de nous <span\n'
    '                                                class="caret">\n'
    '                                                <i class="fas fa-caret-down"></i>\n'
    '                                            </span>\n'
    '                                        </a>\n'
    '                                        <i class="fas fa-caret-down"></i>\n'
    '                                        <ul class="submenu">\n'
    '                                            <li><a href="/%C3%A0-propos-de-nous">À propos de nous</a></li>\n'
    '                                            <li><a href="/notre-equipe">Notre équipe</a></li>\n'
    '                                        </ul>\n'
    '                                    </li>')

def add_menu_links():
    n = 0
    for f in sorted(ROOT.glob("*.html")):
        s = f.read_text(encoding="utf-8")
        t = s
        if "/our-team" not in t and EN_ITEM in t:
            t = t.replace(EN_ITEM, EN_ITEM + '\n                                            <li><a href="/our-team">Our Team</a></li>', 1)
        if "/notre-equipe" not in t and FR_NAV.search(t):
            t = FR_NAV.sub(lambda m: FR_NEW, t, count=1)
        if t != s:
            f.write_text(t, encoding="utf-8"); n += 1
    return n

if __name__ == "__main__":
    for i in (0, 1):
        build(i)
    if PUBLISHED:
        print("menu links added on %d pages" % add_menu_links())
    print("team pages built (published=%s)" % PUBLISHED)
