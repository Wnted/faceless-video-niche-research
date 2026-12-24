"""Public domain pictures from museums and Wikimedia Commons, for sleep episodes that no stock clip can show (ancient Rome).

search("met:roman oil lamp", 12) -> [{"id", "url", "thumb", "page", "title", "by", "date", "medium", "rights", "source", "still": True}]
  met:  The Metropolitan Museum of Art, only objects its own record marks isPublicDomain (Open Access, CC0)
  cma:  The Cleveland Museum of Art, only share_license_status CC0
  aic:  The Art Institute of Chicago, only is_public_domain
  com:  Wikimedia Commons, only files whose licence field says public domain or CC0
Nothing without such a field is returned, and `rights` keeps the exact words, so the pin file records why we may show it.
Used by sleep_review.py (candidates --only "@met:roman lamp;com:Alma-Tadema") in GitHub Actions. No keys, no state."""
import html, re, sys, time

import requests

HEAD = {"User-Agent": "sleep-picture-review/1.0 (automated picture check; python-requests)"}
FREE = re.compile(r"^(public domain|pd\b|cc0|cc-zero|creative commons zero|no restrictions)", re.I)


def get(url, **params):
    for wait in (5, 20, 45, 0):
        r = requests.get(url, params=params, headers=HEAD, timeout=40)
        if r.status_code not in (429, 500, 502, 503, 504) or not wait: break
        time.sleep(wait)
    r.raise_for_status(); return r.json()


def clean(s): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", str(s or "")))).strip()


def met(q, n):
    base, out = "https://collectionapi.metmuseum.org/public/collection/v1/", []
    for i in (get(base + "search", q=q, hasImages="true").get("objectIDs") or [])[:n * 3]:
        time.sleep(0.1)
        try: o = get(f"{base}objects/{i}")
        except Exception as e: print("met", i, type(e).__name__); continue
        if o.get("isPublicDomain") is True and o.get("primaryImage"):
            out.append({"id": f"met:{i}", "url": o["primaryImage"], "thumb": o["primaryImageSmall"] or o["primaryImage"], "page": o["objectURL"],
                        "title": o["title"], "by": o.get("artistDisplayName", ""), "date": o.get("objectDate", ""), "medium": o.get("medium", ""),
                        "culture": o.get("culture") or o.get("period", ""), "rights": "isPublicDomain: true (Met Open Access, CC0)", "source": "The Metropolitan Museum of Art"})
        if len(out) >= n: break
    return out


def cma(q, n):
    out = []
    for o in get("https://openaccess-api.clevelandart.org/api/artworks/", q=q, cc0=1, has_image=1, limit=n).get("data", []):
        im = o.get("images") or {}
        if o.get("share_license_status") != "CC0" or not im.get("web"): continue
        out.append({"id": f"cma:{o['id']}", "url": (im.get("print") or im["web"])["url"], "thumb": im["web"]["url"], "page": o["url"], "title": o["title"],
                    "by": ", ".join(c.get("description", "") for c in o.get("creators", [])), "date": o.get("creation_date", ""), "medium": o.get("technique", ""),
                    "culture": ", ".join(o.get("culture") or []), "rights": "share_license_status: CC0", "source": "The Cleveland Museum of Art"})
    return out


def aic(q, n):
    f = "id,title,artist_display,date_display,medium_display,image_id,is_public_domain"
    d = requests.post("https://api.artic.edu/api/v1/artworks/search", headers=HEAD, timeout=40,
                      json={"q": q, "query": {"term": {"is_public_domain": True}}, "fields": f.split(","), "limit": n})
    d.raise_for_status(); out = []
    for o in d.json().get("data", []):
        if not o.get("is_public_domain") or not o.get("image_id"): continue
        u = f"https://www.artic.edu/iiif/2/{o['image_id']}/full/%s,/0/default.jpg"
        out.append({"id": f"aic:{o['id']}", "url": u % 1686, "thumb": u % 400, "page": f"https://www.artic.edu/artworks/{o['id']}", "title": o["title"],
                    "by": clean(o.get("artist_display")), "date": o.get("date_display") or "", "medium": o.get("medium_display") or "",
                    "rights": "is_public_domain: true (Art Institute of Chicago, CC0)", "source": "The Art Institute of Chicago"})
    return out


def com(q, n):
    """q is a Commons search, or "File:Name.jpg|File:Other.jpg" for exact files."""
    p = dict(action="query", format="json", prop="imageinfo", iiprop="url|size|mime|extmetadata", iiurlwidth=1920)
    if q.startswith("File:"): p["titles"] = q
    else: p |= dict(generator="search", gsrsearch=q + " filetype:bitmap", gsrnamespace=6, gsrlimit=min(50, n * 2))
    out = []
    for g in sorted((get("https://commons.wikimedia.org/w/api.php", **p).get("query", {}).get("pages") or {}).values(), key=lambda g: g.get("index", 0)):
        i = (g.get("imageinfo") or [None])[0]
        if not i or i["mime"] not in ("image/jpeg", "image/png") or i["width"] < 1100: continue
        m = {k: clean(v.get("value")) for k, v in i.get("extmetadata", {}).items()}
        lic = m.get("LicenseShortName", "")
        if not FREE.match(lic): continue
        out.append({"id": f"com:{g['pageid']}", "url": i.get("thumburl") or i["url"], "thumb": (i.get("thumburl") or i["url"]).replace("/1920px-", "/500px-"), "page": i["descriptionurl"],
                    "title": g["title"][5:], "by": m.get("Artist", "")[:120], "date": m.get("DateTimeOriginal", "")[:60], "medium": "",
                    "text": m.get("ImageDescription", "")[:400], "rights": f"Commons licence field: {lic}; {m.get('UsageTerms', '')}"[:120], "copyrighted": m.get("Copyrighted", ""),
                    "credit": m.get("Credit", "")[:200], "size": [i["width"], i["height"]], "source": "Wikimedia Commons"})
    return out[:n]


def search(spec, n=12):
    src, _, q = spec.strip().partition(":")
    return [dict(x, still=True) for x in {"met": met, "cma": cma, "aic": aic, "com": com}[src](q.strip(), n)]


if __name__ == "__main__":
    for x in search(sys.argv[1]): print(x["id"], x["title"], "|", x["by"], "|", x["date"], "|", x["rights"])
