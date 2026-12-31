#!/usr/bin/env python3
"""The site's own rules, checked on the pages alone, with no network.

- A page runs no script and loads nothing from another site.
- Every page has its twin in the other language, and the two hold the same
  numbers. A number written as a word is not seen.
- A link to a page, a file or an anchor of this site finds it.
"""
import collections
import html.parser
import pathlib
import re
import sys

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent.parent)
SITE = "https://mollendorff.ai/"
# Attributes that make a browser fetch something. A link's href does not,
# unless its rel is one of LOADS
FETCH = {"src", "srcset", "poster", "data", "background"}
LOADS = {"stylesheet", "icon", "apple-touch-icon", "preload", "modulepreload", "prefetch", "preconnect", "dns-prefetch", "manifest"}


class Page(html.parser.HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.ids, self.links, self.loads, self.scripts = set(), [], [], []
        self.twins, self.text, self.css, self.canonical = {}, [], [], None
        self.inside = None
        self.feed(source)
        for url in re.findall(r"""(?:url\(\s*|@import\s+)["']?([^"')\s;]+)""", " ".join(self.css)):
            self.loads.append(url)

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag == "style":
            self.inside = tag
        if tag in ("script", "iframe", "object", "embed"):
            self.scripts.append(f"<{tag}>")
        self.scripts += [k for k in a if k.startswith("on")]
        self.css.append(a.get("style", ""))
        if "id" in a:
            self.ids.add(a["id"])
        for k in FETCH & a.keys():
            self.loads += [part.split()[0] for part in a[k].split(",") if part.strip()] if k == "srcset" else [a[k]]
        if tag == "a" and "href" in a:
            self.links.append(a["href"])
            if a["href"].lower().startswith("javascript:"):
                self.scripts.append(a["href"])
        if tag == "link":
            rel = set(a.get("rel", "").lower().split())
            if rel & LOADS:
                self.loads.append(a.get("href", ""))
            if "canonical" in rel:
                self.canonical = a.get("href")
            if "alternate" in rel and "hreflang" in a:
                self.twins[a["hreflang"]] = a.get("href")

    def handle_endtag(self, tag):
        if tag == self.inside:
            self.inside = None

    def handle_data(self, data):
        (self.css if self.inside == "style" else self.text).append(data)


def numbers(page, french):
    text = " ".join(page.text)
    if french:
        text = re.sub(r"(?<=\d)[ \u00a0\u202f](?=\d{3}(?!\d))", "", text)
        text = re.sub(r"(?<=\d),(?=\d)", ".", text)
    else:
        text = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", text)
    return collections.Counter(re.findall(r"\d+(?:\.\d+)?", text))


def address(path):
    return SITE + path.relative_to(ROOT).as_posix().removesuffix("index.html")


files = sorted(p for p in ROOT.rglob("*.html") if ".git" not in p.parts)
pages = {address(p): Page(p.read_text(encoding="utf-8")) for p in files}
problems = []


def find(link, base):
    """None if the link is another site's or finds something here, else why not."""
    target, _, anchor = link.partition("#")
    if target.startswith(SITE):
        target = target[len(SITE) - 1:]
    if re.match(r"[a-z][a-z0-9+.-]*:|//", target, re.I):
        return None
    if target.startswith("/"):
        url = SITE + target[1:]
    elif target:
        url = base + target
    else:
        url = base
    if url in pages:
        return None if not anchor or anchor in pages[url].ids else f"has no #{anchor}"
    return None if (ROOT / url[len(SITE):]).is_file() else "is not there"


for url, page in pages.items():
    name = url[len(SITE):] or "/"
    problems += [f"{name}: runs a script: {s}" for s in page.scripts]
    for load in page.loads:
        if re.match(r"(?!data:)[a-z][a-z0-9+.-]*:|//", load, re.I) and not load.startswith(SITE):
            problems.append(f"{name}: loads {load} from another site")
    for link in page.links + page.loads:
        why = find(link, url)
        if why:
            problems.append(f"{name}: links to {link}, which {why}")
    if page.canonical != url:
        problems.append(f"{name}: its canonical address is {page.canonical}")
    french = url.startswith(SITE + "fr/")
    here, there = ("fr", "en") if french else ("en", "fr")
    twin = page.twins.get(there)
    if page.twins.get(here) != url or twin not in pages or pages[twin].twins != page.twins:
        problems.append(f"{name}: has no twin that names it back")
        continue
    if twin.replace(SITE, "/") not in page.links:
        problems.append(f"{name}: does not link to its twin")
    if not french:
        a, b = numbers(page, False), numbers(pages[twin], True)
        if a != b:
            problems.append(f"{name}: only in English {sorted((a - b).elements())}, only in French {sorted((b - a).elements())}")

if not pages:
    problems.append("no pages found")
for p in problems:
    print(p)
if not problems:
    count = sum(sum(numbers(p, False).values()) for u, p in pages.items() if not u.startswith(SITE + "fr/"))
    print(f"{len(pages)} pages: no scripts, nothing from other sites, links work: ok")
    print(f"{len(pages) // 2} pairs of twins, {count} numbers the same in both languages: ok")
sys.exit(bool(problems))
