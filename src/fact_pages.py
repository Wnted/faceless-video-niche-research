"""Opens the source pages of a script and returns their plain text. No AI. Used by src/second_check.py.

text(url) -> the text, or raises PageError with the reason. NCBI pages (PMC, PubMed) come through NCBI's own open service, arXiv and
NTRS papers as PDF, everything else as the normal page. One polite request at a time per site; pages are kept in .cache/pages (never in git)."""
import hashlib, html, io, re, threading, time
from pathlib import Path
from urllib.parse import urlparse

import requests

CACHE = Path(__file__).resolve().parent.parent / ".cache" / "pages"
UA = {"User-Agent": "Mozilla/5.0 (compatible; fact-checker/1.0)", "Accept-Language": "en"}
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
MAX_BYTES, MIN_WORDS, GAP = 40_000_000, 60, 0.5
_locks, _last, _guard = {}, {}, threading.Lock()


class PageError(Exception): pass


def _get(url, **params):
    host = urlparse(url).netloc
    with _guard: lock = _locks.setdefault(host, threading.Lock())
    why = ""
    with lock:
        for wait in (0, 3, 10):
            time.sleep(max(wait, _last.get(host, 0) + GAP - time.time(), 0))
            try:
                r = requests.get(url, params=params or None, headers=UA, timeout=(10, 40), stream=True)
                body = r.raw.read(MAX_BYTES + 1, decode_content=True)
            except requests.exceptions.ProxyError: why = "blocked by the network here"; break
            except requests.RequestException as e: why = type(e).__name__; continue
            except Exception as e: why = type(e).__name__; continue
            finally: _last[host] = time.time()
            if r.status_code == 200:
                if len(body) > MAX_BYTES: raise PageError("page is too big")
                return body, r.headers.get("content-type", "").lower(), r.encoding
            why = f"HTTP {r.status_code}"
            if r.status_code not in (429, 500, 502, 503, 504): break
    raise PageError(why)


def _clean(t):
    t = html.unescape(t).replace("\u00a0", " ").replace("\u2009", " ").replace("\u202f", " ")
    t = re.sub(r"[ \t\r\f\v]+", " ", t)
    return re.sub(r"\s*\n\s*", "\n", t).strip()


def from_html(raw):
    from lxml import html as H
    try: doc = H.fromstring(raw)
    except Exception as e: raise PageError(f"unreadable page ({type(e).__name__})")
    for e in doc.xpath("//script|//style|//noscript|//nav|//footer|//form|//svg|//iframe|//template|//comment()"):
        e.drop_tree() if e.getparent() is not None else None
    for e in doc.xpath("//sup"):   # 10<sup>9</sup> is 10^9, not 109; a footnote number is nothing
        s = (e.text_content() or "").strip()
        before = (e.getprevious().tail if e.getprevious() is not None else e.getparent().text) or ""
        e.text = ("^" + s) if re.fullmatch(r"[\u2212-]?\d+", s) and re.search(r"(10|[a-z])\s*$", before) and not re.search(r"[a-z]{3}\s*$", before) else ""
        for c in list(e): e.remove(c)
    for e in doc.xpath("//p|//br|//li|//h1|//h2|//h3|//h4|//h5|//tr|//div|//section|//td|//th|//figcaption"):
        e.tail = "\n" + (e.tail or "")
    return _clean(doc.text_content())


def from_pdf(raw):
    import logging
    from pypdf import PdfReader
    logging.getLogger("pypdf").setLevel(logging.CRITICAL)
    try: t = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(raw)).pages[:80])
    except Exception as e: raise PageError(f"unreadable PDF ({type(e).__name__})")
    return _clean(re.sub(r"(\w)-\n(\w)", r"\1\2", t).replace("\n", " "))


def from_ncbi(raw):
    """PMC and PubMed XML: title, abstract and body, one line per paragraph, 10^9 kept."""
    from lxml import etree
    try: doc = etree.fromstring(raw)
    except Exception as e: raise PageError(f"unreadable answer from NCBI ({type(e).__name__})")
    for e in doc.iter("sup"):
        s = "".join(e.itertext()).strip()
        for c in list(e): e.remove(c)
        e.text = "^" + s if re.fullmatch(r"[\u2212-]?\d+", s) else ""
    for e in list(doc.iter("xref")):
        if e.get("ref-type") == "bibr": e.text = ""; [e.remove(c) for c in list(e)]
    tags = ("article-title", "ArticleTitle", "title", "p", "AbstractText", "td", "th")
    skip = {"ref-list", "ReferenceList", "back"}
    rows = []
    for e in doc.iter(*tags):
        if any(a.tag in skip for a in e.iterancestors()) or any(a.tag in tags for a in e.iterancestors()): continue
        rows.append(" ".join("".join(e.itertext()).split()))
    return _clean("\n".join(rows))


def _open(url):
    u = urlparse(url); host = u.netloc.lower()
    m = re.search(r"/(?:articles/)?PMC(\d+)", u.path) if host in ("pmc.ncbi.nlm.nih.gov", "www.ncbi.nlm.nih.gov") else None
    if m:
        t = from_ncbi(_get(EUTILS, db="pmc", id=m[1], retmode="xml", tool="fact-checker")[0])
        if len(t.split()) >= MIN_WORDS: return t
        raise PageError("NCBI gives no text for this article")
    m = re.match(r"/(\d+)", u.path) if host == "pubmed.ncbi.nlm.nih.gov" else None
    if m: return from_ncbi(_get(EUTILS, db="pubmed", id=m[1], retmode="xml", tool="fact-checker")[0])
    raw, kind, enc = _get(url)
    if raw[:5] == b"%PDF-" or "pdf" in kind: return from_pdf(raw)
    if "html" in kind or raw.lstrip()[:1] == b"<": return from_html(raw)
    if kind.startswith("text/"): return _clean(raw.decode(enc or "utf-8", "replace"))
    raise PageError(f"not a readable page ({kind or 'no type'})")


def text(url):
    f = CACHE / (hashlib.sha1(url.encode()).hexdigest() + ".txt")
    if f.exists(): return f.read_text(encoding="utf-8")
    t = _open(url)
    if len(t.split()) < MIN_WORDS: raise PageError(f"only {len(t.split())} words of text on the page")
    if len(t.split()) < 400 and re.search(r"captcha|are you a robot|access denied|enable javascript|verify you are human", t, re.I): raise PageError("the site shows a robot check")
    CACHE.mkdir(parents=True, exist_ok=True); f.write_text(t, encoding="utf-8")
    return t
