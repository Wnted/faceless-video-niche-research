"""Weekly 16:9 long-form facts video for the Facts channel (8:30-12:00, chapters, thumbnail).

Cuts facts scripts as widescreen chapters with fresh landscape footage: EN takes never-posted parked scripts first
(grouped by topic, title names the topic), then newest queued, then already-posted ones. No new writing needed. State: state/longform_facts.json (script ids used). Picks scripts by real TTS length in candidates() order; exits quietly (no video) if they cannot fill 8:30.
Writes out/longfacts-<stamp>.mp4/.jpg/.json for upload_youtube.py.  --test: short smoke render. --dry: full length, may use queued scripts, no state change.
--channel facts_es/facts_fr/facts_pt/facts_de/facts_psych: same video in Spanish from scripts/facts_es (state/longform_facts_es.json, out/longfacts_es-*).
"""
import argparse, datetime as dt, json, random, re, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
import facts, thumbs, titles, render as R
from make_video import tts_factory

ROOT = Path(__file__).resolve().parent.parent
MIN_SEC, MAX_SEC = 510, 720  # 8:30+ unlocks mid-roll ads with margin; 12:00 cap keeps retention up
# Per-channel text. Add a language by adding an entry (scripts live in scripts/<channel>/done|queue).
LANG = {
    "facts": dict(
        hooks=["Everyday Mysteries Finally Explained", "Curious Questions With Surprising Answers",
               "Strange Questions About Everyday Things", "Curious Questions to Fall Asleep To"],
        voices=["am_michael", "bf_emma", "am_adam"], badge="FACT", speed=1.0,
        intro="{hook}. Here are {k} chapters of facts, and every one of them is true. "
              "Grab a drink, get comfortable, and see how many you already knew.",
        last="Stay to the end, because the last chapters are the strangest.",
        tease="{t} We'll get to that one later.",
        next="Next up.", end="Subscribe for a new long fact video every week.",
        title="{hook} | Compilation #{ep}", chapters="Chapters:", intro_ch="Intro",
        desc_top="{k} chapters of facts. Which one surprised you most? Tell us in the comments.",
        desc_end="New long fact videos every week, plus daily Shorts. Subscribe so you don't miss it.",
        hashtags="#facts #funfacts #didyouknow #mindblowing #learn", topic_tag="{t} facts",
        tags=["facts", "fun facts", "did you know", "mind blowing facts", "interesting facts", "facts compilation",
              "random facts"], caption="{hook} #facts #didyouknow"),
    "facts_es": dict(
        hooks=["Datos Que Parecen Falsos Pero Son Reales", "Datos Curiosos Que No Sabías",
               "Datos Que Cambiarán Cómo Ves el Mundo", "Datos Increíbles Para Dormir"],
        voices=["ef_dora", "em_alex", "em_santa"], badge="DATO", speed=1.0,
        intro="{hook}. Aquí tienes {k} capítulos de datos, y todos son reales. "
              "Ponte cómodo y cuenta cuántos ya conocías.",
        last="Quédate hasta el final, porque los últimos capítulos son los más extraños.",
        tease="{t} Llegaremos a eso más adelante.",
        next="Sigamos.", end="Suscríbete para un video largo de datos curiosos cada semana.",
        title="{hook} | Recopilación #{ep}", chapters="Capítulos:", intro_ch="Introducción",
        desc_top="{k} capítulos de datos curiosos. ¿Cuál te sorprendió más? Cuéntanos en los comentarios.",
        desc_end="Videos largos de datos curiosos cada semana, y Shorts todos los días. Suscríbete para no perderte ninguno.",
        hashtags="#datoscuriosos #sabiasque #curiosidades #datos #aprender", topic_tag="datos de {t}",
        tags=["datos curiosos", "sabías que", "curiosidades", "datos increíbles", "datos interesantes",
              "recopilación de datos curiosos", "cosas que no sabías"], caption="{hook} #datoscuriosos #sabiasque"),
    "facts_fr": dict(
        hooks=["Des Faits Qui Semblent Faux Mais Sont Vrais", "Des Anecdotes Que Tu Ne Connaissais Pas",
               "Des Faits Qui Vont Changer Ta Vision du Monde", "Des Faits Incroyables Pour S'endormir"],
        voices=["ff_siwis"], badge="FAIT", speed=1.05,
        credit=[("Video clips:", "Vidéos :"), (" and ", " et ")],
        intro="{hook}. Voici {k} chapitres de faits, et chacun est vrai. "
              "Installe-toi et compte combien tu en connaissais déjà.",
        last="Reste jusqu'à la fin, car les derniers chapitres sont les plus étranges.",
        tease="{t} On y reviendra plus tard.",
        next="On continue.", end="Abonne-toi pour une nouvelle vidéo longue chaque semaine.",
        title="{hook} | Compilation #{ep}", chapters="Chapitres :", intro_ch="Introduction",
        desc_top="{k} chapitres de faits. Lequel t'a le plus surpris ? Dis-le-nous en commentaire.",
        desc_end="De nouvelles vidéos longues chaque semaine, et des Shorts tous les jours. Abonne-toi pour ne rien rater.",
        hashtags="#lesaviezvous #anecdotes #culturegenerale #faitsincroyables #apprendre", topic_tag="faits {t}",
        tags=["le saviez-vous", "anecdotes", "culture générale", "faits incroyables", "faits intéressants",
              "compilation de faits", "choses que tu ne savais pas"], caption="{hook} #lesaviezvous #culturegenerale"),
    "facts_pt": dict(
        hooks=["Fatos Que Parecem Mentira Mas São Verdade", "Curiosidades Que Você Não Sabia",
               "Fatos Que Vão Mudar Como Você Vê o Mundo", "Curiosidades Incríveis Para Dormir"],
        voices=["pf_dora", "pm_alex", "pm_santa"], badge="FATO", speed=1.05,
        credit=[("Video clips:", "Clipes de vídeo:"), (" and ", " e ")],
        intro="{hook}. Aqui estão {k} capítulos de fatos, e todos são verdadeiros. "
              "Fique à vontade e conte quantos você já conhecia.",
        last="Fique até o final, porque os últimos capítulos são os mais estranhos.",
        tease="{t} Vamos chegar nisso mais tarde.",
        next="Vamos em frente.", end="Inscreva-se para receber um vídeo longo de curiosidades toda semana.",
        title="{hook} | Compilação #{ep}", chapters="Capítulos:", intro_ch="Introdução",
        desc_top="{k} capítulos de curiosidades. Qual surpreendeu você mais? Conte nos comentários.",
        desc_end="Vídeos longos de curiosidades toda semana, e Shorts todo dia. Inscreva-se para não perder nenhum.",
        hashtags="#curiosidades #vocesabia #fatoscuriosos #incrivel #aprender", topic_tag="curiosidades de {t}",
        tags=["curiosidades", "você sabia", "fatos curiosos", "fatos incríveis", "fatos interessantes",
              "compilação de curiosidades", "coisas que você não sabia"], caption="{hook} #curiosidades #vocesabia"),
    "facts_de": dict(
        hooks=["Fakten, Die Erfunden Klingen, Aber Wahr Sind", "Verblüffende Fakten, Die Du Noch Nicht Kanntest",
               "Fakten, Die Deinen Blick Auf Die Welt Verändern", "Krasse Fakten Zum Einschlafen"],
        voices=["de_DE-thorsten-high"], badge="FAKT", speed=1.08, tts="piper",
        credit=[("Video clips:", "Videoclips:"), (" and ", " und ")], credit_extra="\nStimme: Thorsten-Voice (CC0)",
        intro="{hook}. Hier sind {k} Kapitel voller Fakten, und jeder einzelne stimmt. "
              "Mach es dir bequem und zähl mit, wie viele du schon kanntest.",
        last="Bleib bis zum Ende, denn die letzten Kapitel sind die seltsamsten.",
        tease="{t} Dazu kommen wir später.",
        next="Weiter geht's.", end="Abonniere für ein neues langes Faktenvideo jede Woche.",
        title="{hook} | Zusammenstellung #{ep}", chapters="Kapitel:", intro_ch="Einleitung",
        desc_top="{k} Kapitel voller Fakten. Welcher hat dich am meisten überrascht? Schreib es in die Kommentare.",
        desc_end="Jede Woche neue lange Faktenvideos und jeden Tag Shorts. Abonniere, damit du keins verpasst.",
        hashtags="#fakten #wusstestdu #wissen #interessantefakten #lernen", topic_tag="Fakten {t}",
        tags=["fakten", "wusstest du", "wissen", "interessante fakten", "krasse fakten", "fakten zusammenstellung",
              "dinge die du nicht wusstest"], caption="{hook} #fakten #wusstestdu"),
    "facts_psych": dict(
        hooks=["Psychology Facts That Explain Why You Act This Way", "Mind-Blowing Psychology Facts About Human Behavior",
               "Psychology Questions Answered by Real Research", "Psychology Facts to Fall Asleep To"],
        voices=["af_heart", "af_bella", "am_fenrir"], badge="PSYCH", speed=1.0,
        build_kw=dict(grade="eq=brightness=-0.09:saturation=0.85:contrast=1.08", styles="STYLES_PSYCH"),
        intro="{hook}. Here are {k} chapters of psychology facts, and every one is based on published research. "
              "Get comfortable and see how many you already recognize in yourself.",
        last="Stay to the end, because the last chapters are the most unsettling.",
        tease="{t} We'll get to that one later.",
        next="Next up.", end="Subscribe for a new long psychology video every week.",
        title="{hook} | Compilation #{ep}", chapters="Chapters:", intro_ch="Intro",
        desc_top="{k} chapters of psychology facts, all based on published research. Which one felt most like you? Tell us in the comments.",
        desc_end="New long psychology videos every week, plus daily Shorts. Subscribe so you don't miss it.",
        hashtags="#psychology #psychologyfacts #humanbehavior #didyouknow #mindblowing", topic_tag="{t} psychology",
        tags=["psychology", "psychology facts", "human behavior", "did you know", "psychology compilation",
              "mind blowing facts", "how the mind works"], caption="{hook} #psychology #psychologyfacts"),
}


def thumbnail(path, headline, rng):
    """Fallback gradient thumbnail: the topic headline only (no fake fact count)."""
    im = R.gradient((15, 15, 35), (70, 20, 90), rng).resize((1280, 720)).convert("RGB"); d = ImageDraw.Draw(im)
    f, lines = R.wrap(d, headline.upper(), "Black", 130, 1180, 3)
    R.center_text(d, lines, f, 640, 360 - len(lines) * f.size * 0.55, (255, 230, 0), stroke=10, stroke_fill=(0, 0, 0)); im.save(path, quality=92)


def thumb_headline(picked, hook):
    """Topic headline for the thumbnail: the first chapter's short on-screen hook (2-5 words, from its Short),
    else its title when short, else the generic series hook. Replaces the old "{n} FACTS" badge, where n was
    the number of script lines, not a real fact count."""
    for sc in picked:
        for k, most in (("hook_text", 5), ("title", 6)):
            t = " ".join(str(sc.get(k) or "").replace("?", "").split())
            if 2 <= len(t.split()) <= most: return t
    return hook


def ts(sec):
    sec = int(sec); return f"{sec // 60}:{sec % 60:02d}"


def cached(tts):
    """Memoize TTS so planning the length and rendering speak each line only once."""
    memo = {}
    def f(text, voice):
        if (text, voice) not in memo: memo[(text, voice)] = tts(text, voice)
        return memo[(text, voice)]
    return f


def seg_dur(sc, tts, voice):
    """Exact length facts.build() will give this script (same segment timing, no rendering)."""
    texts = [sc["hook"]] + [l["text"] for l in sc["lines"]] + ([sc["cta"]] if sc.get("cta") else [])
    return sum(len(tts(t, voice)) / R.SR + 0.25 for t in texts) + 0.4


# Parked facts scripts (scripts/facts/parked, never posted) are grouped by topic so one long-form stays on one theme.
# The script's own "topic" field decides; this keyword map folds the many small topic names into a few groups.
TOPIC_GROUPS = [  # (group key, title label, keywords matched against the topic field, then title + hook)
    ("body", "Human Body", ("body", "brain", "health", "medicine", "sleep")),
    ("animals", "Animal and Ocean", ("animal", "ocean", "sea", "shark", "bird", "insect", "octopus", "wildlife")),
    ("space", "Space and Nature", ("space", "earth", "nature", "planet", "geography", "volcano", "weather", "science")),
    ("history", "History", ("history", "forbidden", "ancient", "war", "empire")),
]
GROUP_LABEL = {k: lbl for k, lbl, _ in TOPIC_GROUPS}
SHORTS_ONLY = ("title/hook uses avoided pattern", "pattern ")  # check_scripts rules about Shorts titles/formats


def topic_group(sc):
    """Group key for a script: from its topic field first, else a keyword match on title + hook, else 'other'."""
    for text in (str(sc.get("topic", "")), f"{sc.get('title', '')} {sc.get('hook', '')}"):
        t = text.lower()
        for key, _, kws in TOPIC_GROUPS:
            if any(k in t for k in kws): return key
    return "other"


def _structural(sc):
    """Fallback checks when check_scripts cannot be used: hook, title, 3-8 lines with text + visual, 60-220 words."""
    lines = sc.get("lines") or []
    n = len((str(sc.get("hook", "")) + " " + " ".join(str(l.get("text", "")) for l in lines)).split())
    ok = (sc.get("id") and sc.get("title") and sc.get("hook") and 3 <= len(lines) <= 8 and 60 <= n <= 220
          and all(l.get("text") and l.get("visual") for l in lines))
    return [] if ok else ["structural check failed"]


def parked_ok(path, sc):
    """Same validation src/check_scripts.py applies to kind facts (hook, hook_text, lines with text + visual,
    line/word counts, labels, question). Rules meant only for Shorts titles (avoided title patterns, the
    winning-pattern key) are ignored: a long-form chapter is not a Short. If the checker cannot be imported
    (or was loaded for another channel), the structural checks in _structural() apply instead."""
    try:
        if "check_scripts" not in sys.modules:
            argv = sys.argv; sys.argv = [argv[0]]  # check_scripts reads --channel/--kind from argv at import
            try: import check_scripts  # noqa: F401
            finally: sys.argv = argv
        cs = sys.modules["check_scripts"]
        if cs.CH != "facts": return not _structural(sc)
        return not [e for e in cs.check(path) if not e.startswith(SHORTS_ONLY)]
    except Exception as e:
        print("parked check fallback:", e); return not _structural(sc)


def parked(ch, skip=()):
    """Valid never-posted parked scripts (facts only) minus ids in skip, largest remaining topic group first
    (so the next video fills from one topic), id order inside a group, ties by group name."""
    if ch != "facts": return []
    groups = {}
    for p in sorted((ROOT / f"scripts/{ch}/parked").glob("*.json")):
        try: sc = json.loads(p.read_text(encoding="utf-8"))
        except Exception: continue
        if sc.get("id") and sc["id"] not in skip and parked_ok(p, sc): groups.setdefault(topic_group(sc), []).append(sc)
    order = sorted(groups, key=lambda k: (k == "other", -len(groups[k]), k))
    return [sc for k in order for sc in groups[k]]


# Space-first episodes (EN facts): the only facts Short over 1k views is space (1,926 views, 82% viewed, report
# 2026-12-20) vs ~300 for everyday objects. Every other episode leads with the "space" topic group and gets a space
# hook ("sound fake" stays out: titles.AVOID). Fail soft: too few space chapters = today's hook and order.
SPACE_HOOKS = ["Space and Earth Mysteries Finally Explained", "Strange Questions About Space and Our Planet",
               "The Strangest Places in Space and on Earth"]
SPACE_SHARE = 0.7  # at least this share of chapters from the space group, else the episode keeps a normal hook


def space_turn(ch, used):
    """True when this EN facts episode should be space-first: alternates with the last made episode."""
    if ch != "facts": return False
    made = used.get("made") or []
    return not (made and made[-1].get("space"))


SPACE_WORDS = ("space", "planet", "moon", "sun", "mars", "venus", "jupiter", "saturn", "black hole", "star", "galax",
               "earth", "volcano", "asteroid", "comet", "orbit", "astronaut")


def is_space(sc):
    """Space / extreme-Earth chapter: a space word in its topic or title (the broad "space" group also holds
    geography and science, which a space title would oversell)."""
    t = f"{sc.get('topic', '')} {sc.get('title', '')}".lower()
    return any(re.search(r"\b" + w + (r"s?\b" if w == "star" else ""), t) for w in SPACE_WORDS)


def space_first(scripts):
    """Stable sort: topic "space..." first, then other space chapters (title words), then the rest; inside a tier the
    candidates() order (parked before queued) stays."""
    tier = lambda s: 0 if "space" in str(s.get("topic", "")).lower() else 1 if is_space(s) else 2
    return sorted(scripts, key=tier)


def candidates(ch, used, everything=False):
    """Scripts for this video. facts: parked never-posted scripts first (original material, grouped by topic, largest
    group first), then queued ones newest first, then posted ones (done) last. Other languages (no parked dir):
    posted ones oldest first, then queued newest first.
    Shorts post the oldest queue script first, so long-form takes from the other end; hit follow-ups stay for Shorts.
    Without this the EN video starves: Shorts and the compilation drain the queue faster than it is written."""
    load = lambda ps: [json.loads(p.read_text(encoding="utf-8")) for p in ps]
    done = load(sorted((ROOT / f"scripts/{ch}/done").glob("*.json")))
    queue = load(sorted((ROOT / f"scripts/{ch}/queue").glob("*.json")))
    if everything: return parked(ch) + done + queue
    park = parked(ch, set(used["used"]))
    queue = [s for s in reversed(queue) if not str(s.get("follows", "")).strip()]
    order = park + queue + done if ch == "facts" else done + queue
    seen, out = set(used["used"]), []
    for s in order:
        if s["id"] not in seen: seen.add(s["id"]); out.append(s)
    return out


def topical_hook(hook, picked, ch):
    """'Mind-Blowing Facts ...' -> 'Mind-Blowing Human Body Facts ...' when every chapter shares one topic group
    (facts only). Anything else keeps today's hook."""
    if ch != "facts" or not picked: return hook
    g = {topic_group(s) for s in picked}
    lbl = GROUP_LABEL.get(next(iter(g))) if len(g) == 1 else None
    return hook.replace("Facts", f"{lbl} Facts", 1) if lbl and "Facts" in hook else hook


def cold_open(picked, intro_text, hook, L):
    """Intro that opens on the strangest claim from the LAST chapter (open loop: the payoff is at the end),
    with that claim on screen + its clip from frame 0 (sound-off), then the usual intro. Plain intro if anything is off."""
    plain = {"hook": intro_text, "hook_text": hook.upper(),
             "lines": [{"text": L["last"], "visual": picked[0]["lines"][0]["visual"]}]}
    try:
        tsc = picked[-1]; claim = str(tsc.get("hook", "")).strip()
        if claim and claim[-1] not in ".!?": claim += "."
        if len(picked) < 2 or not claim or "tease" not in L: return plain
        return {"hook": L["tease"].format(t=claim), "hook_text": (tsc.get("hook_text") or hook).upper(),
                "hook_visual": facts.hook_visual(tsc),
                "lines": [{"text": intro_text, "visual": picked[0]["lines"][0]["visual"]},
                          {"text": L["last"], "visual": picked[0]["lines"][-1]["visual"]}]}
    except Exception as e:
        print("cold open skipped:", e); return plain


def chapterize(sc, i, last, L=LANG["facts"]):
    return {**sc, "hook": sc["title"] + ".", "hook_text": sc["title"].upper(), "cta": L["end"] if last else L["next"]}


def facts_title(picked, hook, ep, secs, rng):
    """(lt_title arm, title) for EN facts: lead with a chapter's question title when one exists (docs/winners.md)."""
    qs = [str(s.get("title", "")).strip() for s in picked]
    lead = lambda q: titles.FACTS["lead"].format(q=q, more=len(picked) - 1, ep=ep)
    qs = [q for q in qs if q.endswith("?") and titles.avoid_free(q) and len(lead(q)) <= 100]  # never cut "| #ep" off
    tpl = dict(titles.FACTS) if qs else {k: v for k, v in titles.FACTS.items() if "{q}" not in v}
    return titles.pick(tpl, rng, "facts_long", q=qs[0] if qs else "", more=len(picked) - 1, k=len(picked),
                       hook=hook, ep=ep, mins=int(secs // 60))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="out"); ap.add_argument("--test", action="store_true")
    ap.add_argument("--dry", action="store_true", help="full-length render that may also use queued scripts; no state change")
    ap.add_argument("--min-sec", type=float, default=MIN_SEC); ap.add_argument("--max-sec", type=float, default=MAX_SEC)
    ap.add_argument("--channel", default="facts", choices=sorted(LANG))
    a = ap.parse_args()
    ch, L = a.channel, LANG[a.channel]
    STATE = ROOT / ("state/longform_facts.json" if ch == "facts" else f"state/longform_{ch}.json")
    pre = "longfacts" if ch == "facts" else f"longfacts_{ch.split('_', 1)[1]}"
    used = json.loads(STATE.read_text()) if STATE.exists() else {"used": [], "made": []}
    scripts = candidates(ch, used, a.test or a.dry)
    space = space_turn(ch, used)
    if space: scripts = space_first(scripts)
    lo, hi = (20, 150) if a.test else (a.min_sec, a.max_sec)
    seed = random.randrange(10**9); rng = random.Random(seed)
    voice, hook = rng.choice(L["voices"]), rng.choice(L["hooks"])
    plain_hook = hook
    if space: hook = rng.choice(SPACE_HOOKS)
    if L.get("tts") == "piper":  # kokoro has no German
        import piper_tts; tts = cached(piper_tts.factory(L["speed"]))
    else: tts = cached(tts_factory(L["speed"]))
    bkw = {k: (getattr(facts, v) if k == "styles" else v) for k, v in L.get("build_kw", {}).items()}
    # plan: intro + whole scripts (oldest first) until the video is >= lo, never past hi
    picked, t = [], 0.0
    intro_line = lambda n, k: L["intro"].format(hook=hook, n=n, k=k)
    LAST = L["last"]
    TEASE_SEC = 5.0  # allowance for the cold-open teaser (one hook sentence), spoken before the intro
    t_intro = sum(len(tts(x, voice)) / R.SR + 0.25 for x in (intro_line(40, 10), LAST)) + 0.4 + TEASE_SEC  # +-1 s vs the real counts
    for sc in scripts:
        d = seg_dur(chapterize(sc, len(picked), False, L), tts, voice)
        if t_intro + t + d > hi: continue
        picked.append(sc); t += d
        if t_intro + t >= lo + 15 and (not a.test or len(picked) >= 2): break  # small margin for the last chapter's longer CTA
    if t_intro + t < lo or len(picked) < (2 if a.test else 3):
        print(f"only {t_intro + t:.0f} s from {len(picked)} unused facts scripts incl. queue ({len(scripts)} available), "
              f"need {lo:.0f} s ({ch}) - skipping this run"); return
    if space and sum(map(is_space, picked)) < SPACE_SHARE * len(picked):
        print("space-first: too few space chapters, normal hook"); space, hook = False, plain_hook
    elif space: print("space-first episode:", hook)
    if space:  # Blender 3D space shots (landscape), 1 per chapter, <= 10 min of Blender per episode; fail soft to stock
        bkw["visual_3d"] = "on"; facts.B3D_LAND_LEFT = 600
    park_ids = {sc["id"] for sc in parked(ch)}
    print(f"plan: {ts(t_intro + t)} ({t_intro + t:.0f} s) from {len(picked)} scripts: "
          + ", ".join(f"{sc['id']}{'(parked)' if sc['id'] in park_ids else ''}" for sc in picked))
    out = ROOT / a.out; out.mkdir(exist_ok=True); tmp = Path(tempfile.mkdtemp())
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M")
    n = sum(len(s["lines"]) for s in picked)
    intro = cold_open(picked, intro_line(n, len(picked)), hook, L)
    parts, chapters, t = [tmp / "intro.mp4"], [(0.0, L["intro_ch"])], 0.0
    t += facts.build(intro, voice, 0, parts[0], tts, seed, badge=None, size=(1920, 1080), cta=False, **bkw)
    clean = getattr(facts, "LAST_FRAME", None)  # caption-free still of the intro's first clip, for the thumbnail
    for i, sc in enumerate(picked):
        sc = chapterize(sc, i, i == len(picked) - 1, L)
        p = tmp / f"p{i}.mp4"
        d = facts.build(sc, voice, i, p, tts, seed + i, badge=L["badge"], size=(1920, 1080), **bkw)
        chapters.append((t, sc["title"])); parts.append(p); t += d
    lst = tmp / "list.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts))
    mp4, jpg = out / f"{pre}-{stamp}.mp4", out / f"{pre}-{stamp}.jpg"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    "-movflags", "+faststart", str(mp4)], check=True)
    thumb_style = thumbs.pick_style(rng, ch)  # arm: CTR decides the style over time
    headline = thumb_headline(picked, hook)  # topic, not a fake "{n} FACTS" count
    if not thumbs.safe_make(jpg, headline, thumb_style, mp4, None, seed, tmp, thumb_text=headline, frame=clean):
        thumbnail(jpg, headline, np.random.default_rng(seed))  # old gradient thumbnail as fallback
    ep = len(used["made"]) + 1
    lt = None
    if ch == "facts": lt, title = facts_title(picked, topical_hook(hook, picked, ch), ep, t, rng)
    else: title = L["title"].format(hook=hook, ep=ep)[:100]  # no {n}: script lines are not a fact count
    cr = facts.credit()
    if ch == "facts_es": cr = cr.replace("Video clips:", "Clips de video:").replace(" and ", " y ")
    for old, new in L.get("credit", []): cr = cr.replace(old, new)
    if cr: cr += L.get("credit_extra", "")
    desc = (L["desc_top"].format(n=n, k=len(picked)) + "\n\n" + L["chapters"] + "\n"
            + "\n".join(f"{ts(s)} {lbl}" for s, lbl in chapters) + "\n\n" + L["desc_end"] + "\n\n"
            + (cr + "\n\n" if cr else "") + L["hashtags"])
    arms = {"hook": hook, "voice": voice, "format": "longform_" + ch, "thumb_style": thumb_style, "lf_len": "std",
            "lf_topic": "space" if space else "mixed"}
    if lt: arms["lt_title"] = lt
    meta = {"file": mp4.name, "thumbnail": jpg.name, "title": title, "description": desc, "category": "Facts",
            "seed": seed, "arms": arms, "duration": round(t, 1), "chapters": [[round(s, 1), l] for s, l in chapters],
            "tags": L["tags"] + sorted({L["topic_tag"].format(t=s.get("topic", "general")) for s in picked}),
            "tiktok_caption": L["caption"].format(hook=hook)}
    (out / f"{pre}-{stamp}.json").write_text(json.dumps(meta, indent=2))
    if not (a.test or a.dry):
        used["used"] += [s["id"] for s in picked]
        used["made"].append({"ep": ep, "title": title, "space": space, "created": dt.datetime.now(dt.timezone.utc).isoformat()})
        STATE.write_text(json.dumps(used, indent=1))
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "chapters": len(chapters), "title": title}))


if __name__ == "__main__":
    main()
