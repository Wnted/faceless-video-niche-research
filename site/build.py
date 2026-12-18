"""Build the link-in-bio site into a static folder (stdlib only, no API keys).

python site/build.py [--out _site] [--offline]

Latest videos come from each channel's public YouTube RSS feed. If a feed can't be
fetched, the last deployed feeds.json is reused so a YouTube hiccup never blanks the site.
"""
import argparse, html, json, re, shutil, sys, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote_plus
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
UA = {"User-Agent": "Mozilla/5.0 (link-site builder)", "Accept-Language": "en"}
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
      "m": "http://search.yahoo.com/mrss/"}
E = lambda s: html.escape(str(s or ""), quote=True)

T = {
    "en": dict(latest="Latest videos", sub="Subscribe on YouTube", tiktok="Follow on TikTok", shop="Shop",
               soon="Coming soon", get="Get it", picks="Recommended", disclosure="As an Amazon Associate I earn from qualifying purchases.",
               picks_note="Amazon links are affiliate links. Buying through them costs you nothing extra and keeps the videos coming.",
               none="The first videos are on the way. Subscribe so you don't miss them.", privacy="Privacy policy",
               all="All channels", more="More videos", today="today", ago="{n}d ago", views="{v} views", play="Play"),
    "es": dict(latest="Últimos vídeos", sub="Suscríbete en YouTube", tiktok="Síguenos en TikTok", shop="Tienda",
               soon="Muy pronto", get="Consíguelo", picks="Recomendados",
               disclosure="Como Afiliado de Amazon, obtengo ingresos por las compras adscritas que cumplen los requisitos. (As an Amazon Associate I earn from qualifying purchases.)",
               picks_note="Los enlaces de Amazon son de afiliado. No te cuestan nada extra y ayudan al canal.",
               none="Los primeros vídeos están en camino. Suscríbete para no perderte nada.", privacy="Privacidad",
               all="Todos los canales", more="Más vídeos", today="hoy", ago="hace {n} d", views="{v} vistas", play="Reproducir"),
}


def fetch(url, timeout=20):
    for _ in range(2):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read().decode("utf8", "ignore")
        except Exception as e:  # noqa: BLE001
            err = e
    print(f"  fetch failed {url}: {err}", file=sys.stderr)
    return None


def resolve_id(handle):
    t = fetch("https://www.youtube.com/" + handle.lstrip("/")) if handle else None
    m = t and re.search(r'<link rel="canonical" href="https://www\.youtube\.com/channel/(UC[\w-]{22})"', t)
    return m.group(1) if m else ""


def read_feed(cid):
    t = fetch(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}")
    if t is None:
        return None
    out = []
    for e in ET.fromstring(t).findall("a:entry", NS):
        vid = e.findtext("yt:videoId", "", NS)
        link = (e.find("a:link", NS).get("href") if e.find("a:link", NS) is not None else "")
        st = e.find("m:group/m:community/m:statistics", NS)
        out.append({"id": vid, "title": e.findtext("a:title", "", NS), "published": e.findtext("a:published", "", NS),
                    "short": "/shorts/" in link, "views": int(st.get("views", 0)) if st is not None else 0})
    return out


def amazon(cfg, p):
    if p.get("asin"):
        return f"https://{cfg['amazon_domain']}/dp/{p['asin']}?tag={cfg['amazon_tag']}"
    return f"https://{cfg['amazon_domain']}/s?k={quote_plus(p['search'])}&tag={cfg['amazon_tag']}"


def short_num(n):
    for d, s in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if n >= d:
            return f"{n / d:.1f}".rstrip("0").rstrip(".") + s
    return str(n)


def age(iso, t):
    try:
        d = (datetime.now(timezone.utc) - datetime.fromisoformat(iso.replace("Z", "+00:00"))).days
    except ValueError:
        return ""
    return t["today"] if d < 1 else t["ago"].format(n=d)


CSS = """*{box-sizing:border-box;margin:0}html{-webkit-text-size-adjust:100%}
body{font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:var(--bg);color:#f4f1ea;min-height:100vh;
background-image:radial-gradient(120% 60% at 50% -10%,color-mix(in srgb,var(--a) 22%,transparent),transparent 70%)}
a{color:inherit}main{max-width:720px;margin:0 auto;padding:28px 16px 40px}
.hero{text-align:center;margin-bottom:28px}.av{width:96px;height:96px;border-radius:50%;border:3px solid var(--a);box-shadow:0 0 0 6px color-mix(in srgb,var(--a) 18%,transparent)}
h1{font-size:clamp(1.6rem,6vw,2.2rem);line-height:1.15;margin:14px 0 6px;letter-spacing:-.02em}.tag{opacity:.85;max-width:34em;margin:0 auto}
.btns{display:grid;gap:10px;margin:20px auto 0;max-width:420px}
.btn{display:flex;align-items:center;justify-content:center;gap:10px;padding:14px 18px;border-radius:14px;font-weight:700;text-decoration:none;
transition:transform .15s,background .15s;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.14)}
.btn:hover{transform:translateY(-2px);background:rgba(255,255,255,.14)}.btn.p{background:var(--a);color:#111;border-color:transparent}
.btn svg{width:20px;height:20px;flex:none}
h2{font-size:1.15rem;margin:34px 0 12px;display:flex;align-items:center;gap:8px}h2:before{content:"";width:6px;height:1.1em;border-radius:3px;background:var(--a)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}
.v{position:relative;border-radius:14px;overflow:hidden;background:#000;aspect-ratio:9/16}.v.w{grid-column:1/-1;aspect-ratio:16/9}
.v a{display:block;height:100%;text-decoration:none}.v img{width:100%;height:100%;object-fit:cover;display:block;transition:transform .3s}
.v a:hover img{transform:scale(1.04)}.v iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
.v .cap{position:absolute;left:0;right:0;bottom:0;padding:28px 10px 9px;font-size:.82rem;line-height:1.3;font-weight:600;
background:linear-gradient(transparent,rgba(0,0,0,.85))}.v .meta{display:block;font-weight:400;opacity:.75;font-size:.74rem;margin-top:3px}
.v .pl{position:absolute;top:50%;left:50%;width:52px;height:52px;margin:-26px 0 0 -26px;border-radius:50%;background:rgba(0,0,0,.55);
display:grid;place-items:center;backdrop-filter:blur(4px)}.v .pl:after{content:"";border-left:16px solid #fff;border-top:10px solid transparent;border-bottom:10px solid transparent;margin-left:4px}
.cards{display:grid;gap:10px}.card{display:flex;gap:14px;align-items:center;padding:14px 16px;border-radius:14px;text-decoration:none;
background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.1);transition:background .15s,transform .15s}
a.card:hover{background:rgba(255,255,255,.11);transform:translateY(-1px)}.card b{display:block}.card small{display:block;opacity:.75;font-size:.85rem}
.card .go{margin-left:auto;flex:none;font-size:.8rem;font-weight:700;padding:6px 10px;border-radius:999px;background:var(--a);color:#111;white-space:nowrap}
.card.off{opacity:.6}.card.off .go{background:rgba(255,255,255,.15);color:inherit}.card img{width:52px;height:52px;border-radius:50%;flex:none}
.note{font-size:.8rem;opacity:.7;margin-top:10px}.empty{padding:22px;border-radius:14px;text-align:center;background:rgba(255,255,255,.05);opacity:.85}
footer{max-width:720px;margin:0 auto;padding:24px 16px 40px;font-size:.8rem;opacity:.7;text-align:center}footer nav{display:flex;flex-wrap:wrap;gap:6px 14px;justify-content:center;margin-bottom:10px}
.prose h2{margin-top:26px}.prose p,.prose li{opacity:.9;margin:8px 0}.prose ul{padding-left:20px}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}"""

JS = ("document.addEventListener('click',function(e){var a=e.target.closest('a[data-v]');if(!a||e.metaKey||e.ctrlKey||e.shiftKey)return;"
      "e.preventDefault();var f=document.createElement('iframe');f.src='https://www.youtube-nocookie.com/embed/'+a.dataset.v+'?autoplay=1&playsinline=1&rel=0';"
      "f.allow='autoplay; encrypted-media; picture-in-picture; fullscreen';f.allowFullscreen=true;f.title=a.dataset.t;a.parentNode.replaceChild(f,a)});")

YT = '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M23.5 6.2a3 3 0 0 0-2.1-2.1C19.5 3.6 12 3.6 12 3.6s-7.5 0-9.4.5A3 3 0 0 0 .5 6.2 31 31 0 0 0 0 12a31 31 0 0 0 .5 5.8 3 3 0 0 0 2.1 2.1c1.9.5 9.4.5 9.4.5s7.5 0 9.4-.5a3 3 0 0 0 2.1-2.1A31 31 0 0 0 24 12a31 31 0 0 0-.5-5.8zM9.6 15.6V8.4l6.3 3.6z"/></svg>'
TT = '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M19.6 6.7a4.8 4.8 0 0 1-3.8-4.2V2h-3.4v13.7a2.9 2.9 0 1 1-2-2.7V9.5a6.3 6.3 0 1 0 5.4 6.2V8.8a8.2 8.2 0 0 0 4.8 1.5V6.9z"/></svg>'


def page(cfg, *, lang, title, desc, accent, bg, body, path, image="", js=False):
    url = cfg["base_url"] + path
    img = f'<meta property="og:image" content="{E(cfg["base_url"] + image)}">' if image else ""
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title>
<meta name="description" content="{E(desc)}"><link rel="canonical" href="{E(url)}"><meta name="theme-color" content="{bg}">
<meta property="og:type" content="website"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{E(url)}">{img}<meta name="twitter:card" content="summary">
<link rel="preconnect" href="https://i.ytimg.com"><link rel="icon" href="{'../' * path.count('/')}img/{image.split('/')[-1] if image else 'quiz.webp'}">
<style>:root{{--a:{accent};--bg:{bg}}}{CSS}</style></head><body>{body}{f'<script>{JS}</script>' if js else ''}</body></html>"""


def footer(cfg, ch, up, t):
    links = [f'<a href="{up}">{E(t["all"])}</a>'] + [f'<a href="{up}{c["slug"]}/">{E(c["name"])}</a>' for c in cfg["channels"] if c is not ch]
    links.append(f'<a href="{up}privacy/">{E(t["privacy"])}</a>')
    return f'<footer><nav>{"".join(links)}</nav><p>{E(t["disclosure"])}</p><p>© {datetime.now().year} {E(cfg["site_name"])}</p></footer>'


def channel_page(cfg, ch, videos):
    t, up, n = T[ch["lang"]], "../", cfg["videos_per_page"]
    yt = f'https://www.youtube.com/channel/{ch["channel_id"]}' if ch["channel_id"] else ""
    btns = []
    if yt:
        btns.append(f'<a class="btn p" href="{E(yt)}?sub_confirmation=1" rel="noopener">{YT}{E(t["sub"])}</a>')
    if ch.get("tiktok"):
        btns.append(f'<a class="btn" href="{E(ch["tiktok"])}" rel="noopener">{TT}{E(t["tiktok"])}</a>')
    vids = []
    for v in videos[:n]:
        meta = " · ".join(x for x in (t["views"].format(v=short_num(v["views"])) if v["views"] else "", age(v["published"], t)) if x)
        vids.append(f'<div class="v{"" if v["short"] else " w"}"><a href="https://www.youtube.com/{"shorts/" + v["id"] if v["short"] else "watch?v=" + v["id"]}" '
                    f'data-v="{E(v["id"])}" data-t="{E(v["title"])}" aria-label="{E(t["play"])}: {E(v["title"])}">'
                    f'<img src="https://i.ytimg.com/vi/{E(v["id"])}/hqdefault.jpg" alt="" loading="lazy" decoding="async" width="480" height="360">'
                    f'<span class="pl"></span><span class="cap">{E(v["title"])}<span class="meta">{E(meta)}</span></span></a></div>')
    vid_html = f'<div class="grid">{"".join(vids)}</div>' if vids else f'<p class="empty">{E(t["none"])}</p>'
    if vids and yt:
        vid_html += f'<div class="btns"><a class="btn" href="{E(yt)}/shorts" rel="noopener">{E(t["more"])}</a></div>'
    prods = []
    for p in ch.get("products", []):
        if p.get("url"):
            prods.append(f'<a class="card" href="{E(p["url"])}" rel="noopener"><span><b>{E(p["title"])}</b><small>{E(p["desc"])}</small></span>'
                         f'<span class="go">{E(p.get("price") or t["get"])}</span></a>')
        else:
            prods.append(f'<div class="card off"><span><b>{E(p["title"])}</b><small>{E(p["desc"])}</small></span><span class="go">{E(t["soon"])}</span></div>')
    picks = "".join(f'<a class="card" href="{E(amazon(cfg, p))}" rel="sponsored noopener"><span><b>{E(p["title"])}</b><small>{E(p["desc"])}</small></span>'
                    f'<span class="go">Amazon</span></a>' for p in ch.get("picks", []))
    body = (f'<main><header class="hero"><img class="av" src="{up}img/{E(ch["avatar"])}" alt="" width="96" height="96">'
            f'<h1>{E(ch["name"])}</h1><p class="tag">{E(ch["tagline"])}</p><p class="tag note">{E(ch["about"])}</p>'
            f'<div class="btns">{"".join(btns)}</div></header>'
            f'<section><h2>{E(t["latest"])}</h2>{vid_html}</section>'
            + (f'<section><h2>{E(t["shop"])}</h2><div class="cards">{"".join(prods)}</div></section>' if prods else "")
            + (f'<section><h2>{E(t["picks"])}</h2><p class="note" style="margin:0 0 10px">{E(t["disclosure"])} {E(t["picks_note"])}</p><div class="cards">{picks}</div></section>' if picks else "")
            + f'</main>{footer(cfg, ch, up, t)}')
    return page(cfg, lang=ch["lang"], title=f'{ch["name"]}: {ch["tagline"]}', desc=ch["about"], accent=ch["accent"], bg=ch["bg"],
                body=body, path=f'{ch["slug"]}/', image=f'img/{ch["avatar"]}', js=bool(vids))


def hub_page(cfg, feeds):
    t = T["en"]
    cards = "".join(f'<a class="card" href="{c["slug"]}/" style="--a:{c["accent"]}"><img src="img/{E(c["avatar"])}" alt="" width="52" height="52" loading="lazy">'
                    f'<span><b>{E(c["name"])}</b><small>{E(c["tagline"])}</small></span><span class="go">{"Watch" if feeds.get(c["slug"]) else "New"}</span></a>' for c in cfg["channels"])
    tt = f'<div class="btns"><a class="btn" href="{E(cfg["tiktok"])}" rel="noopener">{TT}{E(t["tiktok"])}</a></div>' if cfg.get("tiktok") else ""
    body = (f'<main><header class="hero"><img class="av" src="img/quiz.webp" alt="" width="96" height="96"><h1>{E(cfg["site_name"])}</h1>'
            f'<p class="tag">Trivia, facts and Stoic wisdom in under a minute. Pick a channel.</p>{tt}</header>'
            f'<section><h2>Channels</h2><div class="cards">{cards}</div></section></main>'
            f'<footer><nav><a href="privacy/">{E(t["privacy"])}</a></nav><p>{E(t["disclosure"])}</p><p>© {datetime.now().year} {E(cfg["site_name"])}</p></footer>')
    return page(cfg, lang="en", title=cfg["site_name"], desc="Daily trivia, facts and Stoic Shorts. Latest videos, picks and downloads.",
                accent="#FFC83D", bg="#16112a", body=body, path="", image="img/quiz.webp")


def privacy_page(cfg):
    names = ", ".join(c["name"] for c in cfg["channels"])
    body = f"""<main class="prose"><header class="hero"><h1>Privacy policy</h1><p class="tag">Last updated: {datetime.now(timezone.utc):%d %B %Y}</p></header>
<p>This website is the link page for the channels {E(names)}. It is a static site with no accounts, no forms, no newsletter and no email collection.</p>
<h2>What we collect</h2><p>Nothing. We use no analytics, no tracking pixels and no cookies of our own.</p>
<h2>Hosting</h2><p>The site is hosted on GitHub Pages. GitHub may log technical data such as your IP address for security, as described in the <a href="https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement">GitHub Privacy Statement</a>.</p>
<h2>YouTube videos</h2><p>Video thumbnails load from YouTube's image servers (i.ytimg.com). A video player only loads when you press play, and it uses YouTube's privacy-enhanced mode (youtube-nocookie.com). Once it plays, <a href="https://policies.google.com/privacy">Google's Privacy Policy</a> applies.</p>
<h2>Amazon affiliate links</h2><p>{E(T["en"]["disclosure"])} When you click an Amazon link, Amazon may set cookies to know the visit came from us. That costs you nothing. See the <a href="https://www.amazon.com/gp/help/customer/display.html?nodeId=GX7NJQ4ZB8MHFRNJ">Amazon Privacy Notice</a>.</p>
<h2>Digital products</h2><p>Downloads are sold through third-party stores such as Gumroad or Payhip. They handle payment and delivery under their own privacy policies. We never see your card details.</p>
<h2>Children</h2><p>The site does not knowingly collect any data from anyone, including children under 13.</p>
<h2>Contact</h2><p>Message any of our channels on YouTube or TikTok.</p>
<h2>Español</h2><p>Este sitio no usa cookies propias, analíticas ni formularios y no recoge ningún dato personal. Los vídeos usan el modo de privacidad mejorada de YouTube y solo se cargan al pulsar reproducir. Los enlaces de Amazon son de afiliado.</p></main>
<footer><nav><a href="../">All channels</a></nav></footer>"""
    return page(cfg, lang="en", title=f'Privacy policy | {cfg["site_name"]}', desc="Privacy policy: no cookies, no tracking, no email collection.",
                accent="#FFC83D", bg="#16112a", body=body, path="privacy/")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="_site")
    ap.add_argument("--offline", action="store_true", help="skip network, use cached feeds only")
    a = ap.parse_args()
    cfg = json.loads((HERE / "config.json").read_text(encoding="utf8"))
    out = Path(a.out)
    shutil.rmtree(out, ignore_errors=True)
    (out / "img").mkdir(parents=True)
    old = {}
    if not a.offline:
        prev = fetch(cfg["base_url"] + "feeds.json")
        try:
            old = json.loads(prev) if prev else {}
        except ValueError:
            old = {}
    feeds = {}
    for ch in cfg["channels"]:
        if not ch["channel_id"] and ch.get("handle") and not a.offline:
            ch["channel_id"] = resolve_id(ch["handle"])
        got = read_feed(ch["channel_id"]) if ch["channel_id"] and not a.offline else None
        feeds[ch["slug"]] = got if got is not None else old.get(ch["slug"], [])
        print(f'{ch["slug"]}: id={ch["channel_id"] or "-"} videos={len(feeds[ch["slug"]])}{" (cached)" if got is None and ch["channel_id"] else ""}')
        (out / ch["slug"]).mkdir()
        (out / ch["slug"] / "index.html").write_text(channel_page(cfg, ch, feeds[ch["slug"]]), encoding="utf8")
    (out / "index.html").write_text(hub_page(cfg, feeds), encoding="utf8")
    (out / "privacy").mkdir()
    (out / "privacy" / "index.html").write_text(privacy_page(cfg), encoding="utf8")
    (out / "404.html").write_text(hub_page(cfg, feeds).replace('href="', f'href="{cfg["base_url"]}').replace('src="img/', f'src="{cfg["base_url"]}img/')
                                  .replace(f'href="{cfg["base_url"]}https://', 'href="https://'), encoding="utf8")
    for f in (HERE / "img").iterdir():
        shutil.copy(f, out / "img" / f.name)
    (out / "feeds.json").write_text(json.dumps(feeds, ensure_ascii=False), encoding="utf8")
    (out / ".nojekyll").write_text("")
    (out / "robots.txt").write_text(f'User-agent: *\nAllow: /\nSitemap: {cfg["base_url"]}sitemap.xml\n')
    urls = [""] + [c["slug"] + "/" for c in cfg["channels"]] + ["privacy/"]
    (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                     + "".join(f'<url><loc>{cfg["base_url"]}{u}</loc></url>' for u in urls) + "</urlset>")
    print(f"built {out.resolve()}")


if __name__ == "__main__":
    main()
