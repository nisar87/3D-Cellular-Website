#!/usr/bin/env python3
"""Build the in-browser search for the static 3D Cellular site.

Run from the repository root:  python3 tools/build_search.py

It does three things, and is safe to run again and again:
  1. Puts the search box back into every page that has an empty search area.
  2. Creates the English results page (search.html) and the French one (recherche.html).
  3. Writes deploy/public/js/search-index.json with the text of every page.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "deploy"
FRENCH = {"accueil", "nous-contacter", "produits", "service", "soutien", "à-propos-de-nous", "recherche"}
SKIP = {"search", "recherche", "index", "our-team", "notre-equipe"}  # index.html is identical to home.html

PLACEHOLDER_COMMENT = "<!-- resources/views/common/search_box.blade.php -->"

BOX = """<div class="SearchBox mt-2">
    <form action="{action}" method="get" class="site-search">
        <div class="search">
            <input name="q" id="searchInput" maxlength="40" alt="{alt}" class="inputbox InpSearch" type="text"
                size="40" value="{word}" onblur="if(this.value=='') this.value='{word}';"
                onfocus="if(this.value=='{word}') this.value='';">
            <input type="submit" value="" class="button BtnSearch">
        </div>
    </form>
</div>"""


def is_french(stem: str) -> bool:
    return stem in FRENCH


def box_for(stem: str) -> str:
    if is_french(stem):
        return BOX.format(action="/recherche", alt="Recherche", word="Recherche")
    return BOX.format(action="/search", alt="Search", word="Search")


EMPTY_BOX = re.compile(r'(<div class="SearchBox">)\s*(?:<!--[^>]*search_box[^>]*-->)?\s*(</div>)', re.S)


def restore_boxes() -> int:
    changed = 0
    for f in ROOT.glob("*.html"):
        text = f.read_text(encoding="utf-8", newline="")
        if 'class="site-search"' in text:
            continue
        box = box_for(f.stem)
        new_text, n = EMPTY_BOX.subn(lambda m: m.group(1) + "\n" + box + "\n" + m.group(2), text, count=1)
        if n:
            f.write_text(new_text, encoding="utf-8", newline="")
            changed += 1
    return changed


def find_block(html: str, start_marker: str):
    """Return the inner HTML of the <div> that starts with start_marker."""
    i = html.find(start_marker)
    if i < 0:
        return None
    j = i + len(start_marker)
    depth = 1
    for m in re.finditer(r"<(/?)div\b[^>]*>", html[j:], re.I):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return html[j:j + m.start()]
    return None


def clean_text(fragment: str) -> str:
    fragment = re.sub(r"<!--.*?-->", " ", fragment, flags=re.S)
    fragment = re.sub(r"<(script|style)\b.*?</\1>", " ", fragment, flags=re.S | re.I)
    fragment = re.sub(r"<[^>]+>", " ", fragment)
    for a, b in (("&nbsp;", " "), ("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&#39;", "'"), ("&rsquo;", "'")):
        fragment = fragment.replace(a, b)
    return re.sub(r"\s+", " ", fragment).strip()


def page_title(fragment: str, fallback: str) -> str:
    m = re.search(r"<h[1-3][^>]*>(.*?)</h[1-3]>", fragment, re.S | re.I)
    if m:
        t = clean_text(m.group(1))
        if t:
            return t
    return fallback


def build_index():
    pages = []
    for f in sorted(ROOT.glob("*.html")):
        stem = f.stem
        if stem in SKIP:
            continue
        html = f.read_text(encoding="utf-8")
        body = find_block(html, '<div class="contentLeft">')
        if body is None:
            m = re.search(r'<section class="contentBox">(.*?)</section>', html, re.S)
            body = m.group(1) if m else ""
        if not body:
            m = re.search(r"<main>(.*?)</main>", html, re.S)
            body = m.group(1) if m else ""
        title = page_title(body, stem.replace("-", " ").title())
        pages.append({
            "url": "/" + stem,
            "title": title,
            "lang": "fr" if is_french(stem) else "en",
            "text": clean_text(body),
        })
    out = ROOT / "public" / "js" / "search-index.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(pages, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return len(pages)


def make_results_page(template_stem: str, out_stem: str, lang: str):
    src = (ROOT / f"{template_stem}.html").read_text(encoding="utf-8", newline="")
    left_start = src.find('<div class="contentLeft">')
    block = find_block(src, '<div class="contentLeft">')
    if left_start < 0 or block is None:
        sys.exit(f"cannot find content area in {template_stem}.html")
    full = '<div class="contentLeft">' + block
    heading = "Search" if lang == "en" else "Recherche"
    results = (
        '<div class="contentLeft">\n'
        f'                        <h2 id="search-heading">{heading}</h2>\n'
        '                        <div id="search-results" class="search-results" data-lang="%s"></div>\n'
        "                    " % lang
    )
    page = src.replace(full, results, 1)
    titles = list(re.finditer(r"<title>.*?</title>", page, re.S))
    last = titles[-1]
    page = page[:last.start()] + f"<title>{heading} - 3d-cellular.com</title>" + page[last.end():]
    page = page.replace('<link rel="stylesheet" href="/public/css/style.css">',
                        '<link rel="stylesheet" href="/public/css/style.css">\n    <link rel="stylesheet" href="/public/css/search.css">', 1)
    page = page.replace('<script src="/public/js/script.js"></script>',
                        '<script src="/public/js/script.js"></script>\n    <script src="/public/js/site-search.js"></script>', 1)
    (ROOT / f"{out_stem}.html").write_text(page, encoding="utf-8", newline="")


if __name__ == "__main__":
    n = restore_boxes()
    make_results_page("support", "search", "en")
    make_results_page("soutien", "recherche", "fr")
    restore_boxes()  # the two new pages need their box too
    count = build_index()
    print(f"search boxes restored on {n} pages; index has {count} pages")
