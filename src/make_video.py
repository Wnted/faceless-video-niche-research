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
HOOKS = ["Only 1% get 8 out of 8", "Can you beat this quiz?", "Most people fail question 6",
         "Are you smarter than average?", "Prove you're a genius", "90% fail this quiz",
         "Only geniuses get all 8", "How smart are you really?"]
TAGS = {"General Knowledge": "generalknowledge", "Science": "science", "Geography": "geography",
        "History": "history", "Animals": "animals", "Movies": "movies", "Music": "music",
        "Sports": "sports", "Tech": "technology", "Mythology": "mythology", "Books": "books",
        "Art": "art", "Video Games": "gaming"}


def tts_factory():
    from kokoro_onnx import Kokoro
    k = Kokoro(str(ROOT / "models/kokoro.onnx"), str(ROOT / "models/voices.bin"))
    def tts(text, voice):
        s, sr = k.create(text, voice=voice, speed=1.15, lang="en-gb" if voice.startswith("b") else "en-us")
        return np.asarray(s, np.float32) * 0.95
    return tts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out"); ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--category", type=int, default=None)
    a = ap.parse_args()
    seed = a.seed if a.seed is not None else random.SystemRandom().randrange(1 << 30)
    rng = random.Random(seed)
    # rotate categories, weighted toward broad-appeal ones
    names = {v: k for k, v in Q.CATEGORIES.items()}
    arms = learn.choose({"category": list(names), "hook": HOOKS, "voice": VOICES,
                         "theme": [str(i) for i in range(len(render.THEMES))]}, rng)
    name = Q.CATEGORIES[a.category] if a.category else arms["category"]
    cat = names[name]
    qs = Q.pick(cat, 8, rng)
    hook, voice, theme = arms["hook"], arms["voice"], int(arms["theme"])
    out = ROOT / a.out; out.mkdir(exist_ok=True)
    stamp = dt.datetime.utcnow().strftime("%Y%m%d-%H%M")
    mp4 = out / f"quiz-{stamp}.mp4"
    dur = render.build(qs, name, hook, voice, mp4, tts_factory(), seed, theme)
    tag = TAGS[name]
    title = f"{hook} | {name} Quiz 🧠 #{tag}quiz #shorts"[:100]
    desc = (f"{name} trivia quiz: 8 questions from easy to hard. Comment your score!\n\n"
            f"#quiz #trivia #{tag} #{tag}quiz #brainteaser #generalknowledge #shorts\n\n"
            "Questions from the Open Trivia Database (opentdb.com) / OpenTriviaQA, licensed CC BY-SA 4.0.")
    meta = {"file": mp4.name, "title": title, "description": desc, "category": name, "seed": seed, "arms": {"category": name, "hook": hook, "voice": voice, "theme": str(theme)},
            "duration": round(dur, 1), "tiktok_caption": f"{hook} Comment your score 👇 #quiz #trivia #{tag} #fyp",
            "questions": [q["q"] for q in qs]}
    (out / f"quiz-{stamp}.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "title": title}))


if __name__ == "__main__":
    main()
