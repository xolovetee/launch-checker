#!/usr/bin/env python3
"""The part of a launch check a computer can do: open every link on a page and look for leftovers.

  launch_check.py PAGE [PAGE ...] [--must "$49"] [--never "$39"] [--email]

PAGE is a web address or an .html file. Plain Python 3.9+, nothing to install.
It only reads. It never submits a form, buys anything or signs in.
FAIL = fix it. OPEN = look at it yourself in a browser. --email = also check email-only things.
"""
import argparse
import html
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path

HOLES = r"lorem ipsum|\bTBD\b|\bTODO\b|\bX{3,}\b|\[(?:name|first name|date|time|price|link|insert[^\]]*|your [^\]]*)\]|\bINSERT [A-Z]+"
MERGE = r"\{\{[^}\n]*\}\}|\{[a-z_ ]{2,30}\}|\*\|[A-Z_:]+\|\*|%[A-Z_]{3,}%"
VAGUE = {"click here", "here", "link", "read more", "learn more", "button"}
BLOCKED = {401, 403, 405, 406, 429, 999}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.images, self.ids, self.text, self.forms = [], [], set(), [], []
        self.title, self.phone, self._a, self._skip, self._in_title = "", False, None, 0, False

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        self.ids |= {a[k] for k in ("id", "name") if a.get(k)}
        if tag in ("script", "style", "noscript", "template"):
            self._skip += 1
        elif tag == "title":
            self._in_title = True
        elif tag == "a":
            self._a = [a.get("href"), a.get("aria-label", "")]
        elif tag == "img":
            self.images.append((a.get("src", ""), "alt" in a))
            if self._a:
                self._a[1] += a.get("alt", "")
        elif tag == "iframe" and a.get("src"):
            self.links.append((a["src"], "embedded frame"))
        elif tag == "form":
            self.forms.append(a.get("action", ""))
        elif tag == "meta" and a.get("name", "").lower() == "viewport":
            self.phone = True

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "template"):
            self._skip = max(self._skip - 1, 0)
        elif tag == "title":
            self._in_title = False
        elif tag == "a" and self._a:
            self.links.append((self._a[0], " ".join(self._a[1].split())))
            self._a = None

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self._skip:
            self.text.append(data)
            if self._a:
                self._a[1] += data


def fetch(url):
    """(status, final address, body). Status 0 means nothing answered."""
    parts = urllib.parse.urlsplit(url)
    url = urllib.parse.urlunsplit(parts._replace(path=urllib.parse.quote(parts.path, safe="/%:@!$&'()*+,;=~-._"), fragment=""))
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; launch-check)"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.geturl(), r.read(3_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, url, ""
    except Exception as e:
        return 0, url, str(e)


def online():
    """Can this computer open any website at all? Asked only when something didn't answer."""
    if online.known is None:
        online.known = any(fetch(u)[0] for u in ("https://example.com", "https://www.wikipedia.org", "https://www.google.com"))
    return online.known


online.known = None


def read(raw):
    page = Page()
    page.feed(raw)
    page.close()
    return page


def check(where, must=(), never=(), email=False):
    """Returns (rows, how many links were opened). A row is (FAIL|OPEN, message)."""
    rows, web = [], where.lower().startswith(("http://", "https://"))
    if web:
        status, base, raw = fetch(where)
        if not status and not online():
            return [("OPEN", "I can't open websites from here, so nobody has checked this page yet")], 0
        if status != 200:
            return [("FAIL", f"the page itself didn't open ({status or 'no answer'})")], 0
    else:
        file = Path(where).expanduser().resolve()
        raw, base = file.read_text(encoding="utf-8", errors="replace"), file.as_uri()
    page = read(raw)
    text = " ".join(" ".join(page.text).split())
    whole = html.unescape(text + " " + page.title).lower()
    if not text:
        rows.append(("OPEN", "I see no words on this page. It may be drawn by code, so check it in a browser."))
    for m in {m[0] for m in re.finditer(HOLES, text + " " + page.title, re.I)}:
        rows.append(("FAIL", f'leftover text: "{m}"'))
    for m in {m[0] for m in re.finditer(MERGE, text)}:
        rows.append(("OPEN", f'"{m}" has to turn into a real word. Send yourself a test.') if email
                    else ("FAIL", f'"{m}" shows on the page'))
    for x in must:
        if " ".join(x.lower().split()) not in whole:
            rows.append(("FAIL", f'"{x}" should be on this page and is not'))
    for x in never:
        if " ".join(x.lower().split()) in whole:
            rows.append(("FAIL", f'"{x}" should not be on this page'))
    if not email:
        if not page.title.strip():
            rows.append(("FAIL", "the page has no title for the browser tab and search results"))
        if not page.phone:
            rows.append(("FAIL", "no phone setting (viewport), so it will look tiny on a phone"))
    for action in page.forms:
        rows.append(("OPEN", f"a form ({action or 'no address in the code'}). Look up where it sends people. Don't submit it."))

    todo = {}
    for href, words in page.links:
        name = f'"{words[:50]}"' if words else "a link with no words"
        if href is None:
            continue                                    # <a> used as an anchor, not a link
        href = href.strip()
        low = href.lower()
        if low in ("", "#") or low.startswith("javascript:"):
            rows.append(("OPEN", f"{name} has no address. Tap it: it may open something, or do nothing."))
        elif low.startswith("mailto:"):
            if not re.match(r"mailto:[^@\s?]+@[^@\s?]+\.[a-z]{2,}", low):
                rows.append(("FAIL", f"{name} has a broken email address: {href}"))
        elif low.startswith(("tel:", "sms:")):
            if len(re.sub(r"\D", "", low)) < 7:
                rows.append(("FAIL", f"{name} has a broken phone number: {href}"))
        elif href.startswith("#"):
            if low != "#top" and urllib.parse.unquote(href[1:]) not in page.ids:
                rows.append(("FAIL", f"{name} jumps to {href}, which isn't on this page"))
        elif email and not low.startswith(("http://", "https://")):
            if not re.search(MERGE, href):
                rows.append(("FAIL", f"{name} has an address that won't work in an email: {href}"))
        elif re.search(MERGE, href):
            rows.append(("OPEN", f"{name} has an address filled in when it sends. Send yourself a test."))
        else:
            todo.setdefault(urllib.parse.urljoin(base, href), []).append(name)
        if words.lower().strip(" .>→") in VAGUE:
            rows.append(("OPEN", f"{name} doesn't say where it goes: {href}"))
    for src, alt in page.images:
        if src and not src.startswith("data:"):
            todo.setdefault(urllib.parse.urljoin(base, src), []).append("a picture")
        if not alt:
            rows.append(("OPEN", f"a picture has no description for people who can't see it: {src[:70]}"))

    def visit(url):
        if url.startswith("file:"):
            path = Path(urllib.parse.unquote(urllib.parse.urlsplit(url).path))
            path = path / "index.html" if path.is_dir() else path
            return (200, url, path.read_text(encoding="utf-8", errors="replace")) if path.exists() else (404, url, "")
        return fetch(url) if url.startswith(("http://", "https://")) else (200, url, "")

    with ThreadPoolExecutor(8) as pool:
        for (url, names), (status, final, body) in zip(todo.items(), pool.map(visit, todo)):
            who, part = names[0], urllib.parse.unquote(urllib.parse.urlsplit(url).fragment)
            if status in BLOCKED or status >= 500:
                rows.append(("OPEN", f"{who} answered {status}. Some sites turn away robots, so open it yourself: {url}"))
            elif not status and not online():
                rows.append(("OPEN", f"{who} not checked, because I can't open websites from here: {url}"))
            elif status != 200:
                rows.append(("FAIL", f"{who} doesn't open ({status or 'no answer'}): {url}"))
            else:
                if part and part not in read(body).ids and who != "a picture":
                    rows.append(("OPEN", f"{who} should jump to #{part}. I can't find that spot: {url}"))
                a, b = (urllib.parse.urlsplit(x) for x in (url, final))
                if (a.netloc.lower().removeprefix("www."), a.path.rstrip("/")) != (b.netloc.lower().removeprefix("www."), b.path.rstrip("/")):
                    rows.append(("OPEN", f"{who} ends up somewhere else. Is it the right place? {url} > {final}"))
    rows = list(dict.fromkeys(rows))
    rows.sort(key=lambda r: r[0] != "FAIL")
    return rows, len(todo) - sum("can't open websites from here" in r[1] for r in rows)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("pages", nargs="+")
    p.add_argument("--must", action="append", default=[])
    p.add_argument("--never", action="append", default=[])
    p.add_argument("--email", action="store_true")
    a = p.parse_args()
    bad = 0
    for where in a.pages:
        rows, n = check(where, a.must, a.never, a.email)
        bad += sum(r[0] == "FAIL" for r in rows)
        print(f"\n{where}\n{n} links and pictures opened")
        for kind, why in rows:
            print(f"  {kind}  {why}")
    print(f"\n{bad} to fix." + (" Settle every OPEN line, then walk the customer's path yourself." if not bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
