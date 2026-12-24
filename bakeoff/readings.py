"""The six readings of the bake-off. python bakeoff/readings.py writes bakeoff/<name>.json"""
import json
from pathlib import Path
T = ["My grandmother found the receipt for gravity!", "So she returned it.", "The shop gave her four fifty.", "It flew away!", "Walking the dog got harder.", "At lunch, the soup left.", "Grandpa went after it!", "Our football match has no result."]
PIC = [(0, 0, 1), (1, 0, 1), (2, 0, .55), (2, .55, 1), (3, 0, 1), (4, 0, 1), (5, 0, 1), (6, 0, 1)]
HOW = ["Gasping with disbelief, he cannot believe it, the pitch jumps up very high on the last word.", "Suddenly flat and dry, a tiny pause, then heavy stress on the word returned.", "Fast and gossipy, amused.", "Shouting in outrage, very high and loud.",
       "Out of breath, straining as if a rope pulls him up into the air, voice cracking.", "Whispering a scary secret very close to the microphone, slow.", "Speaking faster and faster, louder and louder, ending in a shriek of excitement.", "Screaming like a sports commentator who has lost his mind."]
def n(i, say=None, how=None, who="N", pic=None, text=None, **k): return {"who": who, "text": text or T[i], "say": say or T[i], "how": how or HOW[i], "pic": pic or PIC[i], **k}
SAY = ["My grandmother found the receipt... for GRAVITY?!", "So she... RETURNED it.", "The shop gave her four fifty.", "It flew AWAY!!", "Walking the dog... got HARDER!", "At lunch... the soup... left.", "Grandpa went AFTER it!!", "Our football match has NO RESULT!!"]
def story(**per): return [n(i, SAY[i], **{k: v[i] for k, v in per.items()}) for i in range(8)]
CASTLINES = [n(0, SAY[0]), n(1, "So she returned it.", pic=(1, 0, .42)), n(1, "I want my money BACK!", "Furious, banging on the counter, demanding.", "G", (1, .42, .70), "I want my money back!"), n(1, "For... WHAT?!", "Utterly confused, voice cracks upward into panic.", "C", (1, .70, 1), "For what?"),
             n(2, "She got four fifty.", pic=PIC[2], text="She got four fifty."), n(3, "Hey! Come BACK here!", "Yelling after something that is flying away, outraged.", "G", PIC[3], "Hey! Come back here!"), n(4, SAY[4]), n(5, SAY[5]), n(6, "Come here, soup!", "Hungry, cheerful and determined, chasing his lunch, shouting.", "P", PIC[6], "Come here, soup!"),
             {"who": "W", "text": "I weigh nothing!", "say": "I weigh NOTHING!", "how": "Overjoyed, singing the last word very long and loud.", "pic": (8, .3, .9)}, {"who": "K", "text": "Hi! I bought gravity!", "say": "Hiii! I bought GRAVITY!", "how": "Extremely proud and clueless, cheerful.", "pic": (14, .15, 1)}]
KID = "A hyperactive twelve year old American boy with a bright, high, squeaky voice, telling the craziest story of his life. Extremely expressive, exaggerated cartoon acting, huge jumps in pitch, very fast."
CAST = {"N": {"voice": KID}, "G": {"voice": "A tiny, furious ninety year old British grandmother with a high, croaky, scratchy cartoon voice."}, "C": {"voice": "A nervous young shop assistant, thin nasal male voice, always close to panic."}, "P": {"voice": "A jolly very old grandfather with a deep, rumbling, wheezy voice."},
        "W": {"voice": "A talking cartoon cow: a very deep, slow, booming woman's voice with a long moo in the vowels."}, "K": {"voice": "A cheerful, dim, very friendly teenage boy with a goofy, nasal, drawling voice."}}
sample = lambda blend, text, **k: {"prompt": {"blend": blend, "text": text, **k}}
LONG = "Oh my goodness, you will never believe what just happened! I was standing right there, and then, whoosh, everything went up! Stop laughing, this is serious! What are we going to do now?"
R = [
 {"name": "1-crazy-kid", "engine": "qwen-design", "cast": CAST, "lines": story()},
 {"name": "2-full-cast", "engine": "qwen-design", "cast": CAST, "lines": CASTLINES},
 {"name": "3-drama-queen", "engine": "chatterbox", "cast": {"N": sample({"af_bella": .6, "af_nova": .4}, LONG, speed=1.1, semis=1, expand=1.5)}, "lines": story(exaggeration=[1.1, .5, .8, 1.5, 1.2, .35, 1.4, 1.5], cfg=[.3, .5, .4, .3, .3, .5, .3, .3], gain=[0, -2, 0, 1, 0, -5, 1, 1])},
 {"name": "4-losing-it", "engine": "qwen-custom", "cast": {"N": {"speaker": "Ryan"}}, "lines": story(how=[HOW[0], "Deadly serious news presenter, pause, heavy stress on returned.", "Calm and serious, slightly annoyed.", HOW[3], "Trying to stay calm, but the voice breaks into panic at the end.", HOW[5], HOW[6], HOW[7]])},
 {"name": "5-turbo-kokoro", "engine": "kokoro", "cast": {"N": {"blend": {"am_puck": .55, "am_fenrir": .45}, "expand": 1.7, "semis": 2}}, "lines": story(speed=[1.2, .9, 1.35, 1.25, 1.2, .85, 1.45, 1.35], semis=[2, 0, 2, 5, 3, 0, 4, 5], gain=[0, -2, 0, 1, 0, -5, 1, 1])},
 {"name": "6-cartoon-cast", "engine": "chatterbox", "cast": {"N": sample({"am_puck": 1}, LONG, speed=1.15, semis=2, expand=1.6), "G": sample({"bf_emma": .5, "bf_isabella": .5}, LONG, speed=1.05, semis=4, expand=1.6), "C": sample({"am_liam": 1}, LONG, speed=1.2, semis=3, expand=1.4), "P": sample({"am_santa": .6, "bm_george": .4}, LONG, speed=1, semis=-2, expand=1.4),
    "W": sample({"af_heart": 1}, LONG, speed=.8, semis=-7, expand=1.4), "K": sample({"am_echo": 1}, LONG, speed=1.1, semis=5, expand=1.3)}, "lines": [{**l, "exaggeration": .4 if "Whisper" in l["how"] else 1.3 if l["who"] != "N" else 1.0, "cfg": .3, "gain": -4 if "Whisper" in l["how"] else 0} for l in CASTLINES]}]
for r in R: (Path(__file__).parent / f"{r['name']}.json").write_text(json.dumps(r, indent=1))
print(json.dumps([r["name"] for r in R]))
