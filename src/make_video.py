"""Make one quiz video + metadata. Usage: python src/make_video.py [--out out] [--seed N]"""
import argparse, datetime as dt, json, random, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import questions as Q
import render
import learn

ROOT = Path(__file__).resolve().parent.parent
VOICES = ["am_michael", "af_heart", "am_adam", "af_bella", "bm_george", "af_nicole", "am_eric"]
# {n} = number of questions, {k} = position of the hardest question. Filled per video so the hook
# never promises something the video doesn't have (no made-up stats, no "question 6" in a 5-question quiz).
HOOKS = ["Can you get {n} out of {n}?", "Can you beat this quiz?", "Question {k} is the hard one",
         "Are you smarter than average?", "Prove you're a genius", "Bet you miss question {k}",
         "Only geniuses get all {n}", "How smart are you really?"]
FLAG_HOOKS = ["Can you find the wrong flag?", "Can you find all 6?", "Find the fake flag!",
              "Your eyes will hate round 6.", "Spot the odd flag out!"]
COUNTS = ["5", "5", "6"]  # learnable arm, listed twice to bias toward 5 (~40 s, better retention than 8)
PLANS = {5: [("easy", 2), ("medium", 2), ("hard", 1)], 6: [("easy", 2), ("medium", 2), ("hard", 2)]}
EMOJI = ["🧠", "🤔", "🔥", "🎯", "✅"]
TAGS = {"General Knowledge": "generalknowledge", "Science": "science", "Geography": "geography",
        "History": "history", "Animals": "animals", "Movies": "movies", "Music": "music",
        "Sports": "sports", "Tech": "technology", "Mythology": "mythology", "Books": "books",
        "Art": "art", "Video Games": "gaming"}
EXTRA_TAGS = {"General Knowledge": ["general knowledge", "pub quiz"], "Science": ["science", "physics", "chemistry", "biology"],
              "Geography": ["geography", "countries", "capitals", "world map"], "History": ["history", "world history", "history facts"],
              "Animals": ["animals", "wildlife", "nature"], "Movies": ["movies", "film", "movie trivia"],
              "Music": ["music", "songs", "music trivia"], "Sports": ["sports", "football", "sports trivia"]}


def quiz_tags(name):
    n = name.lower()
    return [f"{n} quiz", f"{n} trivia", *EXTRA_TAGS.get(name, [n]), "quiz", "trivia", "brain teaser", "shorts"]


def tts_factory(speed=1.15):
    from kokoro_onnx import Kokoro
    k = Kokoro(str(ROOT / "models/kokoro.onnx"), str(ROOT / "models/voices.bin"))
    def tts(text, voice):
        s, sr = k.create(text, voice=voice, speed=speed, lang={"b": "en-gb", "e": "es"}.get(voice[0], "en-us"))
        return np.asarray(s, np.float32) * 0.95
    return tts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out"); ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--category", type=int, default=None)
    ap.add_argument("--format", choices=["trivia", "flags"], default=None)
    ap.add_argument("--channel", default="quiz")
    a = ap.parse_args()
    seed = a.seed if a.seed is not None else random.SystemRandom().randrange(1 << 30)
    rng = random.Random(seed)
    if a.channel in ("facts", "motivation", "facts_es"):
        return make_facts(a, seed, rng)
    if a.channel == "quiz_es":
        return make_quiz_es(a, seed, rng)
    made_p = learn.sp("made")
    made = json.loads(made_p.read_text()) if made_p.exists() else []
    ep = len(made) + 1
    fmt = a.format or learn.choose({"format": ["trivia", "flags"]}, rng)["format"]
    out = ROOT / a.out; out.mkdir(exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M")
    mp4 = out / f"quiz-{stamp}.mp4"
    common = {"voice": VOICES, "theme": [str(i) for i in range(len(render.THEMES))]}
    if fmt == "flags":
        import flags
        arms = learn.choose({"hook": FLAG_HOOKS, **common}, rng)
        hook, voice, theme = arms["hook"], arms["voice"], int(arms["theme"])
        dur, rounds = flags.build(hook, voice, mp4, tts_factory(), seed, theme)
        title = f"{hook} Find the odd flag 🚩"[:100]
        desc = ("Find the odd flag out in every round. Each round gets harder. Comment your score!\n\n"
                "#flags #geography #shorts")
        cap = f"{hook} How many did you find? 👇 #flags #geography #fyp"
        tags = ["flags", "flag quiz", "geography", "spot the difference", "puzzle", "brain teaser", "shorts"]
        extra = {"rounds": [f"{r['name']} ({r['kind']})" for r in rounds]}
    else:
        names = {v: k for k, v in Q.CATEGORIES.items()}
        arms = learn.choose({"category": list(names), "hook": HOOKS, "count": COUNTS, **common}, rng)
        name = Q.CATEGORIES[a.category] if a.category else arms["category"]
        arms["category"] = name
        n = int(arms["count"])
        qs = Q.pick(names[name], n, rng, PLANS[n])
        k = max(i for i, q in enumerate(qs, 1) if q["difficulty"] == max((x["difficulty"] for x in qs), key=["easy", "medium", "hard"].index))
        hook, voice, theme = arms["hook"].format(n=n, k=k), arms["voice"], int(arms["theme"])
        dur = render.build(qs, name, hook, voice, mp4, tts_factory(), seed, theme)
        tag = TAGS[name]
        title = f"{name} Quiz: {hook} {rng.choice(EMOJI)}"[:100]
        desc = (f"{name} trivia quiz: {n} questions from easy to hard. Comment your score!\n\n"
                f"#quiz #{tag} #shorts\n\n"
                "Questions from the Open Trivia Database (opentdb.com) / OpenTriviaQA, licensed CC BY-SA 4.0.")
        cap = f"{hook} Comment your score 👇 #quiz #{tag} #fyp"
        tags = quiz_tags(name)
        extra = {"questions": [q["q"] for q in qs]}
    arms["format"] = fmt
    meta = {"file": mp4.name, "title": title, "description": desc, "category": arms.get("category", "Flags"),
            "seed": seed, "arms": arms, "duration": round(dur, 1), "tiktok_caption": cap, "tags": tags, **extra}
    (out / f"quiz-{stamp}.json").write_text(json.dumps(meta, indent=2))
    made.append({"ep": ep, "title": title, "arms": arms, "created": dt.datetime.now(dt.timezone.utc).isoformat()})
    made_p.write_text(json.dumps(made, indent=1))
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "title": title}))


# Spanish trivia (quiz_es): questions from the verified local bank data/questions_es.json, Spanish voice + UI
ES_CATS = {"Geografía": ["geografia", "paises", "capitales"], "Historia": ["historia", "historiauniversal"],
           "Ciencia": ["ciencia", "fisica", "quimica", "biologia"], "Animales": ["animales", "naturaleza"],
           "Cultura general": ["culturageneral", "preguntas"]}
ES_HOOKS = ["¿Puedes acertar {n} de {n}?", "¿Puedes ganarle a este quiz?", "La pregunta {k} es la difícil",
            "¿Eres más listo que el promedio?", "Demuestra que eres un genio", "Apuesto a que fallas la {k}",
            "Solo los genios aciertan las {n}", "¿Qué tan listo eres en realidad?"]


def make_quiz_es(a, seed, rng):
    ch = "quiz_es"
    made_p = learn.sp("made", ch)
    made = json.loads(made_p.read_text()) if made_p.exists() else []
    ep = len(made) + 1
    out = ROOT / a.out; out.mkdir(exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M"); mp4 = out / f"{ch}-{stamp}.mp4"
    arms = learn.choose({"category": list(ES_CATS), "hook": ES_HOOKS, "count": COUNTS,
                         "voice": ["ef_dora", "em_alex", "em_santa"], "theme": [str(i) for i in range(len(render.THEMES))]}, rng, ch)
    name, n = arms["category"], int(arms["count"])
    qs = Q.pick_file("es", name, n, rng, PLANS[n])
    k = max(i for i, q in enumerate(qs, 1) if q["difficulty"] == max((x["difficulty"] for x in qs), key=["easy", "medium", "hard"].index))
    hook = arms["hook"].format(n=n, k=k)
    dur = render.build(qs, name, hook, arms["voice"], mp4, tts_factory(1.05), seed, int(arms["theme"]), lang="es")
    tag = ES_CATS[name][0]
    title = f"Quiz de {name.lower()}: {hook} {rng.choice(EMOJI)}"[:100]
    desc = (f"Quiz de {name.lower()}: {n} preguntas de fácil a difícil. ¡Comenta cuántas acertaste!\n\n"
            f"Síguenos para un quiz nuevo cada día.\n\n#quiz #trivia #{tag} #preguntasyrespuestas #shorts")
    cap = f"{hook} ¡Comenta cuántas acertaste! 👇 #quiz #trivia #{tag}"
    tags = [f"quiz de {name.lower()}", "quiz", "trivia", "preguntas y respuestas", "cultura general", *ES_CATS[name], "shorts"]
    arms["format"] = "trivia"
    meta = {"file": mp4.name, "title": title, "description": desc, "category": name, "seed": seed, "arms": arms,
            "duration": round(dur, 1), "tiktok_caption": cap, "tags": tags, "questions": [q["q"] for q in qs]}
    (out / f"{ch}-{stamp}.json").write_text(json.dumps(meta, indent=2))
    made.append({"ep": ep, "title": title, "arms": arms, "created": dt.datetime.now(dt.timezone.utc).isoformat()})
    made_p.write_text(json.dumps(made, indent=1))
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "title": title}))


def make_facts(a, seed, rng):
    import facts
    ch = a.channel
    made_p = learn.sp("made", ch)
    made = json.loads(made_p.read_text()) if made_p.exists() else []
    ep = len(made) + 1
    path, sc = facts.next_script(ch)
    voices = {"motivation": ["am_adam", "bm_george", "am_michael"], "facts_es": ["ef_dora", "em_alex", "em_santa"]}.get(
        ch, ["am_michael", "bf_emma", "am_adam"])
    arms = learn.choose({"voice": voices, "style": ["0", "1", "2"]}, rng, ch)
    arms["topic"] = sc.get("topic", "general")
    out = ROOT / a.out; out.mkdir(exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M"); mp4 = out / f"{ch}-{stamp}.mp4"
    t = sc["topic"].replace(" ", "")
    if ch == "motivation":  # dark cinematic grade, slower deep voice, no numbered badge
        dur = facts.build(sc, arms["voice"], int(arms["style"]), mp4, tts_factory(0.95), seed, badge=None,
                          grade="eq=brightness=-0.12:saturation=0.75:contrast=1.1")
        title = f"{sc['title']} #{t} #motivation #stoicism #shorts"[:100]
        desc = (f"{sc['title']}\n\nFollow for daily stoic wisdom and discipline.\n\n"
                f"#motivation #{t} #stoicism #discipline #mindset #selfimprovement #shorts\n{facts.credit()}")
        cap = f"{sc['title']} #motivation #stoicism #mindset #fyp"
        tags = ["motivation", "stoicism", sc["topic"], "discipline", "mindset", "self improvement", "shorts"]
    elif ch == "facts_es":  # Spanish facts Shorts (visual search terms stay English for Pexels/Pixabay)
        dur = facts.build(sc, arms["voice"], int(arms["style"]), mp4, tts_factory(1.05), seed, badge=None, cta=False)
        title = f"{sc['title']} #datoscuriosos #shorts"[:100]
        cr = facts.credit().replace("Video clips:", "Clips de video:").replace(" and ", " y ")
        desc = (f"{sc['title']}\n\nSíguenos para un dato curioso nuevo cada día.\n\n"
                f"#datoscuriosos #sabiasque #curiosidades #{t} #shorts\n{cr}")
        cap = f"{sc['title']} 🤯 #datoscuriosos #sabiasque #curiosidades"
        tags = ["datos curiosos", "sabías que", "curiosidades", sc["topic"], "datos", "shorts"]
    else:
        # Shorts: no spoken CTA, no "FACT n/N" pill (long-form keeps both via longform_facts.py)
        dur = facts.build(sc, arms["voice"], int(arms["style"]), mp4, tts_factory(1.05), seed, badge=None, cta=False)
        title = f"{sc['title']} #{t}facts #shorts"[:100]
        desc = f"{sc['title']}\n\nFollow for a new fact video every day.\n\n#facts #{t}facts #shorts\n{facts.credit()}"
        cap = f"{sc['title']} 🤯 #facts #{t}facts #didyouknow"
        tags = ["facts", sc["topic"], "did you know", "shorts"]
    meta = {"file": mp4.name, "title": title, "description": desc, "category": sc["topic"], "seed": seed, "arms": arms,
            "duration": round(dur, 1), "tiktok_caption": cap, "tags": tags, "script": sc["id"]}
    (out / f"{ch}-{stamp}.json").write_text(json.dumps(meta, indent=2))
    made.append({"ep": ep, "title": title, "arms": arms, "created": dt.datetime.now(dt.timezone.utc).isoformat()})
    made_p.write_text(json.dumps(made, indent=1)); facts.mark_done(path)
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "title": title}))


if __name__ == "__main__":
    main()
