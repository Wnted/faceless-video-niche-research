"""Museum of True Oddities: deduction mysteries as video (data/mysteries.json, proven by products/mystery_gen.py).

Long-form (1920x1080, 10-14.8 min, under the 15 min limit): 6 cases. Story, clues read aloud, 20 to 30 s to think with two graded hints, then the case board
fills in step by step (exactly the solver's steps), the culprit, and the true fact behind the exhibit.
Short (1080x1920, 50-75 s): one easy case, solved and explained in the same video. The answer is never held back.
Test format, manual dispatch only (.github/workflows/mystery.yml): no schedule, no bandit arm.

  python src/mystery_video.py --kind long --out out            python src/mystery_video.py --kind short --id owney --out out
  --sheet x.jpg: contact sheet of the rendered file             --plan: no voice model, estimated timing, prints durations only
  --stills DIR: key frames as PNG without rendering
  --fresh: used before an upload. Refuses a bad time slot and leaves out cases that are already on the channel.
State: none of its own. upload_youtube.py records every upload with arms.case, and uploaded() reads that back.
"""
import argparse, datetime as dt, json, math, random, re, subprocess, sys, tempfile, time
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "products"))
import anim as A
import mystery_gen as G
import render as R
import say_map
import sfx as SFX

FPS, SR = 24, R.SR
VOICE = "bm_george"
VIDEOS = {"short": ROOT / "state" / "videos.json", "long": ROOT / "state" / "videos_quiz_long.json"}
LONG_IDS = ["coffee", "wombat", "leech", "pitch", "ducks", "turk"]  # easy -> hard; no overlap with the Shorts
SHORT_IDS = ["owney", "moth", "bulb"]
FORMATS = {"short": "mystery", "long": "mystery_long"}  # arms.format in the upload records
THINK = {"easy": 20.0, "medium": 25.0, "hard": 30.0, "short": 5.0}  # four people in four rooms need longer than three in three
HINT_AT = (0.4, 0.7)  # long only: hint 1 and 2 appear at this share of the clock
WALL_T, WALL_B = (30, 52, 58), (13, 24, 29)
CARD, INK, BRASS, GREEN = (245, 236, 215), (33, 30, 28), (222, 172, 74), (46, 146, 92)
ROOM_C, OFF, OFF_T, RED = (200, 224, 230), (44, 62, 68), (122, 142, 147), (206, 74, 58)
SAY_WORDS = 2.75  # words per second, only for --plan

RULES = {  # spoken before the clues: everything the clues rely on. tests/test_mysteries.py checks each line against the case data
    "coffee": "Everyone was in a different room, with a different thing.",
    "wombat": "One person per room, one thing each. The three rooms are in a row, left to right.",
    "leech": "Four people, one per room. The four rooms are in corridor order, left to right.",
    "pitch": "The rooms are in corridor order, left to right. The scarf and the apron are made of cloth.",
    "ducks": "Four people, four rooms. The Fountain Court and the Laundry have running water. The other two are dry.",
    "turk": "This one has a twist. Exactly one of the four witnesses is mistaken, and that need not be the culprit.",
    "owney": "Three people, three rooms, three things. Only the Stamp Room is upstairs.",
    "moth": "Three people, three rooms, three things. The tweezers and the flashlight are metal.",
    "bulb": "Three people, three rooms, three things. The pliers and the bucket are metal.",
    "voynich": "The Reading Room and the Bindery are upstairs. The other two rooms are downstairs. The magnifier and the inkwell are glass.",
    "bell": "The Belfry and the Crypt have a stone floor. The other two rooms have carpet. The paintbrush and the soup spoon are wooden.",
    "island": "One person per room, one thing each. The four rooms are in corridor order, left to right.",
    "dodeca": "The four rooms are in corridor order, left to right. The wool and the sponge are soft.",
    "gears": "The Planet Room and the Gear Room are upstairs. The other two are downstairs. Exactly one of the four witnesses is mistaken, and that need not be the culprit.",
    "molasses": "The rooms are in corridor order, left to right. Exactly one of the four witnesses is mistaken, and that need not be the culprit."}
# said after "Who ...?" by position, so every line must fit any case; a case with statements always gets WITNESS_SAY
THINK_SAY = ["Twenty seconds. Pause if you want longer.", "Your turn. Two hints are coming.", "The clock is running.", "Over to you.", "Pause here if you need to.", "Last one."]
WITNESS_SAY = "Find the mistaken witness first."
SOLVE_SAY = ["Here is how it falls into place.", "Time. Let us work it out.", "Right, pencils down.", "Let us see how you did.", "Time is up.", "And here is the way through."]
INTRO = ["Six small crimes in one museum. Can you name the culprit before I do?", "Every clue you need will be on the screen, and it gets harder each time.",
         "The staff are invented. The exhibits are inspired by real things."]
HOOK = {  # first spoken line of a Short: the challenge, with the three suspects on screen
    "owney": "Which of these three climbed up to our postal dog last night?",
    "moth": "Who pranked our guest book? One of these three did.",
    "bulb": "One of these three switched off a lamp that must never go out."}
OUTRO = ["That was the last case. Which one fooled you?", "Tell me in the comments, and count your culprits out of six."]


def hand(size): return _hand(int(size))


@lru_cache(None)
def _hand(size):
    f = ImageFont.truetype(str(R.FONTS / "Caveat-Variable.ttf"), size)
    try: f.set_variation_by_axes([700])
    except Exception: pass
    return f


def think_time(case, long): return THINK[case["difficulty"] if long else "short"]


def who(case):
    """The short spoken question: 'Who emptied the pot?' from the full printed question."""
    return re.split(r"[,?]", case["question"])[0] + "?"


def credit(case): return "; ".join(x["title"] for x in (case["source"], *case["source"].get("also", [])))


def links(case): return " ; ".join(f"{x['title']} {x['url']}" for x in (case["source"], *case["source"].get("also", [])))


def sentences(t): return [s for s in re.split(r"(?<=[.!?])\s+", t.strip()) if s]


# ---------------- drawings ----------------
STAFF = {  # skin, hair, hair style, coat, accessory
    "nora": ((238, 200, 170), (92, 58, 40), "bun", (150, 84, 96), "glasses"),
    "felix": ((226, 180, 146), (196, 128, 62), "short", (92, 116, 140), "pencil"),
    "greta": ((244, 212, 186), (222, 196, 120), "braids", (92, 138, 84), "hat"),
    "hugo": ((190, 140, 106), (44, 36, 34), "short", (52, 66, 98), "cap"),
    "iris": ((150, 104, 76), (34, 28, 30), "curls", (128, 92, 150), "monocle"),
    "omar": ((172, 122, 86), (30, 26, 26), "beard", (236, 236, 232), "toque"),
    "tess": ((246, 214, 194), (196, 78, 52), "bob", (222, 160, 60), "badge"),
    "victor": ((232, 190, 160), (150, 150, 152), "moustache", (120, 60, 52), "tie"),
}


@lru_cache(None)
def avatar(sid, size):
    s = 400; skin, hair, style, coat, acc = STAFF[sid]
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((4, 4, s - 4, s - 4), fill=(150, 188, 178) if sid == "omar" else R.lighten(coat, 0.62))
    if style == "braids": [d.ellipse((x - 26, 170 + k * 40, x + 26, 226 + k * 40), fill=hair) for x in (108, 292) for k in range(3)]
    if style in ("bob", "curls"):
        if style == "bob": d.rounded_rectangle((106, 96, 294, 268), 70, fill=hair)
        else: [d.ellipse((200 + 88 * math.cos(a) - 40, 160 + 84 * math.sin(a) - 40, 200 + 88 * math.cos(a) + 40, 160 + 84 * math.sin(a) + 40), fill=hair) for a in np.arange(math.pi * 0.85, math.pi * 2.2, 0.36)]
    if style == "bun": d.ellipse((160, 36, 240, 112), fill=hair)
    d.rounded_rectangle((86, 288, 314, 460), 80, fill=coat); d.rectangle((172, 250, 228, 312), fill=R.darken(skin, 0.1))
    d.ellipse((122, 96, 278, 282), fill=skin)
    if style in ("short", "moustache", "beard"): d.pieslice((118, 80, 282, 236), 180, 360, fill=hair)
    if style in ("bun", "bob", "braids"): d.pieslice((116, 82, 284, 250), 184, 356, fill=hair)
    if style == "curls": [d.ellipse((x - 26, 92, x + 26, 144), fill=hair) for x in (150, 190, 230, 256)]
    if style == "beard": d.pieslice((126, 150, 274, 298), 10, 170, fill=hair); d.ellipse((168, 220, 232, 250), fill=skin)
    for x in (168, 232): d.ellipse((x - 9, 178, x + 9, 200), fill=INK)
    if style == "moustache": d.pieslice((152, 214, 204, 252), 180, 360, fill=hair); d.pieslice((196, 214, 248, 252), 180, 360, fill=hair)
    d.arc((170, 206, 230, 250), 20, 160, fill=R.darken(skin, 0.45), width=6)
    if acc == "glasses": [d.ellipse((x - 27, 162, x + 27, 216), outline=(60, 44, 44), width=7) for x in (168, 232)]; d.line((195, 188, 205, 188), fill=(60, 44, 44), width=7)
    if acc == "monocle": d.ellipse((204, 160, 262, 218), outline=BRASS, width=8); d.line((260, 200, 290, 300), fill=BRASS, width=5)
    if acc == "pencil": d.polygon([(268, 120), (330, 96), (334, 110), (274, 136)], fill=(240, 196, 70)); d.polygon([(330, 96), (350, 96), (334, 110)], fill=(240, 214, 180))
    if acc == "hat": d.ellipse((84, 92, 316, 146), fill=(214, 184, 118)); d.pieslice((132, 42, 268, 176), 180, 360, fill=(224, 196, 132)); d.rectangle((132, 100, 268, 114), fill=(92, 138, 84))
    if acc == "cap": d.pieslice((116, 60, 284, 200), 180, 360, fill=(40, 52, 84)); d.rounded_rectangle((110, 122, 300, 142), 9, fill=(24, 32, 54)); d.ellipse((188, 82, 212, 106), fill=BRASS)
    if acc == "toque": d.rounded_rectangle((136, 66, 264, 128), 8, fill=(250, 250, 248)); [d.ellipse((x - 40, 20, x + 40, 98), fill=(250, 250, 248)) for x in (160, 200, 240)]
    if acc == "badge": d.rounded_rectangle((222, 326, 282, 366), 6, fill=(255, 255, 255)); d.rectangle((230, 334, 274, 342), fill=RED)
    if acc == "tie": d.polygon([(200, 306), (150, 284), (150, 332)], fill=BRASS); d.polygon([(200, 306), (250, 284), (250, 332)], fill=BRASS)
    m = Image.new("L", (s, s), 0); ImageDraw.Draw(m).ellipse((4, 4, s - 4, s - 4), fill=255)
    out = Image.new("RGBA", (s, s), (0, 0, 0, 0)); out.paste(im, (0, 0), Image.composite(im.getchannel("A"), Image.new("L", (s, s), 0), m))
    ImageDraw.Draw(out).ellipse((6, 6, s - 6, s - 6), outline=BRASS, width=10)
    return out.resize((size, size), Image.LANCZOS)


def _poly(cx, cy, r, n, rot=0.0): return [(cx + r * math.cos(rot + 2 * math.pi * k / n), cy + r * math.sin(rot + 2 * math.pi * k / n)) for k in range(n)]


def _gear(d, cx, cy, r, n, col, hole):
    for k in range(n):
        a = 2 * math.pi * k / n
        d.polygon([(cx + rr * math.cos(a + o), cy + rr * math.sin(a + o)) for rr, o in ((r * 0.86, -0.13), (r * 1.1, -0.07), (r * 1.1, 0.07), (r * 0.86, 0.13))], fill=col)
    d.ellipse((cx - r * 0.92, cy - r * 0.92, cx + r * 0.92, cy + r * 0.92), fill=col); d.ellipse((cx - hole, cy - hole, cx + hole, cy + hole), fill=(56, 70, 72))
    d.ellipse((cx - r * 0.7, cy - r * 0.7, cx + r * 0.7, cy + r * 0.7), outline=R.darken(col, 0.25), width=6)


def draw_exhibit(cid):
    """The exhibit, own simple drawing, 600x600 RGBA."""
    im = Image.new("RGBA", (600, 600), (0, 0, 0, 0)); d = ImageDraw.Draw(im); br, dk = (150, 104, 66), (92, 60, 40)
    if cid == "owney":
        d.rounded_rectangle((150, 300, 420, 450), 60, fill=br); [d.rounded_rectangle((x, 420, x + 42, 560), 14, fill=dk) for x in (165, 225, 325, 380)]
        d.line((158, 330, 90, 240), fill=br, width=28); d.ellipse((350, 150, 530, 330), fill=br); d.rounded_rectangle((470, 232, 580, 306), 34, fill=R.lighten(br, 0.3)); d.ellipse((556, 236, 586, 264), fill=INK)
        d.polygon([(370, 180), (350, 60), (440, 150)], fill=dk); d.ellipse((456, 204, 476, 226), fill=INK)
        d.rounded_rectangle((196, 296, 392, 372), 16, fill=(120, 40, 40))
        for i in range(12): x, y = 206 + (i % 6) * 32, 322 + (i // 6) * 44; d.ellipse((x - 13, y, x + 15, y + 28), fill=BRASS, outline=dk, width=3)
    elif cid == "moth":
        d.polygon([(60, 130), (300, 170), (300, 500), (60, 450)], fill=(250, 246, 232)); d.polygon([(540, 130), (300, 170), (300, 500), (540, 450)], fill=(238, 232, 214))
        for k in range(6): d.line((90, 190 + k * 42, 275, 214 + k * 42), fill=(160, 170, 190), width=4)
        d.polygon([(420, 300), (340, 220), (330, 330)], fill=(170, 146, 116)); d.polygon([(420, 300), (510, 215), (512, 325)], fill=(170, 146, 116)); d.polygon([(420, 305), (360, 390), (420, 380)], fill=(140, 116, 90)); d.polygon([(420, 305), (482, 385), (420, 380)], fill=(140, 116, 90))
        d.ellipse((408, 262, 432, 392), fill=dk); d.line((414, 268, 392, 232), fill=dk, width=5); d.line((426, 268, 450, 232), fill=dk, width=5); d.rectangle((340, 330, 500, 356), fill=(230, 214, 150, 150))
    elif cid == "coffee":
        d.rounded_rectangle((130, 90, 470, 150), 20, fill=(70, 74, 80)); d.rounded_rectangle((130, 90, 210, 540), 20, fill=(70, 74, 80)); d.rounded_rectangle((130, 490, 500, 550), 20, fill=(50, 54, 60))
        d.polygon([(260, 240), (440, 240), (480, 480), (220, 480)], fill=(206, 226, 232)); d.polygon([(228, 440), (472, 440), (480, 480), (220, 480)], fill=(88, 52, 34)); d.arc((430, 270, 540, 420), 270, 90, fill=(50, 54, 60), width=24); d.rounded_rectangle((250, 212, 450, 246), 10, fill=(50, 54, 60)); d.ellipse((152, 180, 186, 214), fill=RED)
    elif cid == "wombat":
        for x, y in ((90, 380), (240, 380), (390, 380), (165, 238), (315, 238), (240, 96)):
            d.polygon([(x, y + 34), (x + 34, y), (x + 150, y), (x + 116, y + 34)], fill=(172, 126, 84)); d.polygon([(x + 116, y + 34), (x + 150, y), (x + 150, y + 108), (x + 116, y + 142)], fill=(104, 70, 46)); d.rectangle((x, y + 34, x + 116, y + 142), fill=(138, 96, 62))
    elif cid == "bulb":
        for r, a in ((290, 26), (230, 44), (180, 70)): d.ellipse((300 - r, 290 - r, 300 + r, 290 + r), fill=(255, 196, 90, a))
        d.rounded_rectangle((250, 40, 350, 150), 16, fill=(150, 116, 60)); [d.line((250, y, 350, y), fill=dk, width=6) for y in (70, 96, 122)]
        d.ellipse((180, 130, 420, 430), fill=(255, 224, 150)); d.polygon([(286, 424), (314, 424), (300, 462)], fill=(255, 224, 150)); d.line([(270, 150), (250, 300), (280, 350), (300, 280), (320, 350), (350, 300), (330, 150)], fill=(226, 104, 30), width=8, joint="curve")
    elif cid == "leech":
        d.ellipse((20, 420, 580, 560), fill=(116, 82, 50))  # twelve bottles, as the fact text says: six behind, six in front
        for n in range(12):
            back = n < 6; x = 95 + n * 82 if back else 65 + (n - 6) * 94; y0, y1, w = (266, 400, 27) if back else (330, 505, 33); up = (n * 37) % 70
            d.line((x, y0, 300 + (x - 300) * 0.4, 180), fill=BRASS, width=5)
            d.rounded_rectangle((x - w, y0, x + w, y1), 12, fill=(170, 202, 206) if back else (196, 224, 226), outline=(120, 160, 164), width=5)
            b = y1 - 14 - up; d.line([(x - 9, b), (x + 9, b - 20), (x - 7, b - 42)], fill=(70, 50, 44), width=13, joint="curve")
        d.pieslice((200, 60, 400, 290), 180, 360, fill=BRASS); d.rectangle((190, 170, 410, 194), fill=R.darken(BRASS, 0.2)); d.ellipse((282, 186, 318, 222), fill=dk)
    elif cid == "voynich":
        d.polygon([(50, 150), (300, 190), (300, 510), (50, 460)], fill=(232, 212, 166)); d.polygon([(550, 150), (300, 190), (300, 510), (550, 460)], fill=(220, 198, 150))
        for k in range(7): d.line([(80 + j * 14, 200 + k * 36 + j * 2.3 + (7 if j % 2 else -7)) for j in range(14)], fill=(110, 74, 44), width=4)
        d.line((430, 250, 430, 440), fill=(84, 122, 70), width=9)
        for a in np.arange(0, 6.2, 0.78): d.ellipse((430 + 44 * math.cos(a) - 24, 250 + 44 * math.sin(a) - 24, 430 + 44 * math.cos(a) + 24, 250 + 44 * math.sin(a) + 24), fill=(92, 118, 168))
        d.ellipse((406, 226, 454, 274), fill=(206, 90, 60)); d.ellipse((436, 350, 500, 380), fill=(84, 122, 70)); d.ellipse((360, 380, 424, 410), fill=(84, 122, 70))
    elif cid == "pitch":
        d.polygon([(170, 100), (430, 100), (330, 270), (270, 270)], fill=(196, 224, 226, 210)); d.polygon([(192, 130), (408, 130), (324, 262), (276, 262)], fill=(22, 20, 22)); d.rectangle((290, 262, 310, 360), fill=(22, 20, 22)); d.ellipse((268, 340, 332, 420), fill=(22, 20, 22))
        d.rounded_rectangle((210, 440, 390, 550), 12, fill=(196, 224, 226, 210), outline=(140, 170, 176), width=5); d.pieslice((224, 480, 376, 600), 180, 360, fill=(22, 20, 22)); d.line((130, 560, 130, 100), fill=(110, 110, 114), width=16); d.line((130, 140, 200, 140), fill=(110, 110, 114), width=16)
    elif cid == "bell":
        for x in (190, 410): d.rounded_rectangle((x - 44, 60, x + 44, 330), 18, fill=(222, 186, 92), outline=dk, width=5); d.pieslice((x - 84, 330, x + 84, 520), 180, 360, fill=BRASS); d.rectangle((x - 92, 420, x + 92, 440), fill=R.darken(BRASS, 0.2))
        d.line((300, 60, 300, 440), fill=(200, 200, 204), width=5); d.ellipse((276, 424, 324, 472), fill=(150, 154, 160)); d.rounded_rectangle((90, 520, 510, 560), 12, fill=dk)
    elif cid == "island":
        d.rounded_rectangle((50, 110, 550, 500), 14, fill=(126, 178, 196)); [d.line((x, 110, x, 500), fill=(152, 198, 212), width=3) for x in range(130, 550, 84)]; [d.line((50, y, 550, y), fill=(152, 198, 212), width=3) for y in range(190, 500, 78)]
        d.polygon([(50, 110), (180, 110), (150, 230), (80, 300), (50, 280)], fill=(226, 204, 142)); d.polygon([(550, 330), (470, 380), (450, 500), (550, 500)], fill=(226, 204, 142))
        d.ellipse((250, 250, 400, 350), fill=(86, 146, 78)); d.ellipse((300, 232, 390, 320), fill=(86, 146, 78)); d.text((325, 296), "?", font=R.font("Black", 80), fill=(255, 255, 255), anchor="mm")
    elif cid == "ducks":
        d.ellipse((30, 420, 570, 560), fill=(110, 176, 200))
        for x, y, k in ((160, 330, 0.75), (440, 330, 0.75), (300, 380, 1.1)):
            d.ellipse((x - 110 * k, y - 20 * k, x + 100 * k, y + 110 * k), fill=(250, 206, 50)); d.ellipse((x + 10 * k, y - 120 * k, x + 120 * k, y - 10 * k), fill=(250, 206, 50)); d.polygon([(x + 112 * k, y - 80 * k), (x + 164 * k, y - 60 * k), (x + 110 * k, y - 42 * k)], fill=(236, 122, 40)); d.ellipse((x + 72 * k, y - 90 * k, x + 88 * k, y - 72 * k), fill=INK); d.pieslice((x - 80 * k, y + 4 * k, x + 40 * k, y + 80 * k), 0, 180, fill=(232, 180, 30))
    elif cid == "turk":
        d.rounded_rectangle((70, 330, 530, 560), 12, fill=dk); [d.rounded_rectangle((x, 356, x + 130, 540), 8, fill=br) for x in (90, 236, 382)]; [d.ellipse((x, 440, x + 14, 454), fill=BRASS) for x in (200, 346, 390)]
        for i in range(8):
            for j in range(2): d.polygon([(110 + i * 48 + j * 0, 330 - j * 26), (158 + i * 48, 330 - j * 26), (158 + i * 46, 304 - j * 26), (112 + i * 46, 304 - j * 26)], fill=CARD if (i + j) % 2 else INK)
        d.rounded_rectangle((250, 130, 370, 280), 40, fill=(140, 50, 50)); d.ellipse((264, 50, 356, 150), fill=(214, 168, 130)); d.ellipse((242, 14, 378, 86), fill=CARD); [d.arc((242 + 14 * j, 14 - 6 * j, 378 + 14 * j, 110 - 6 * j), 110, 250, fill=(206, 188, 148), width=5) for j in range(4)]; d.polygon([(300, 46), (322, 46), (330, -4), (311, -20), (292, -4)], fill=(86, 146, 120)); d.ellipse((297, 34, 325, 62), fill=BRASS); d.ellipse((282, 92, 296, 106), fill=INK); d.ellipse((324, 92, 338, 106), fill=INK); d.line((360, 180, 440, 250), fill=(140, 50, 50), width=30); d.polygon([(430, 214), (454, 214), (462, 284), (422, 284)], fill=CARD); d.ellipse((426, 186, 458, 218), fill=CARD)
    elif cid == "dodeca":
        o = _poly(300, 310, 220, 10, -math.pi / 2); i = _poly(300, 310, 130, 5, -math.pi / 2); d.polygon(o, fill=(108, 128, 96)); d.polygon(i, fill=(140, 158, 120))
        for k in range(5): d.line([i[k], o[k * 2]], fill=(70, 86, 62), width=8); d.line([i[k], i[(k + 1) % 5]], fill=(70, 86, 62), width=8)
        d.ellipse((246, 256, 354, 364), fill=(44, 52, 46))
        for k in range(5): x, y = 300 + 160 * math.cos(-math.pi / 2 + math.pi / 5 + k * 2 * math.pi / 5), 310 + 160 * math.sin(-math.pi / 2 + math.pi / 5 + k * 2 * math.pi / 5); d.ellipse((x - 24, y - 24, x + 24, y + 24), fill=(44, 52, 46))
        [d.ellipse((x - 20, y - 20, x + 20, y + 20), fill=(172, 184, 140)) for x, y in o + i]
    elif cid == "gears":
        _gear(d, 250, 330, 190, 22, (112, 142, 122), 34); _gear(d, 444, 190, 92, 12, (146, 170, 138), 18); _gear(d, 440, 440, 74, 10, (170, 150, 96), 14); d.line((444, 190, 548, 120), fill=(170, 150, 96), width=16); d.ellipse((530, 96, 572, 138), fill=dk)
    elif cid == "molasses":
        d.rounded_rectangle((170, 90, 430, 400), 24, fill=(150, 156, 160)); [d.line((170, y, 430, y), fill=(110, 116, 120), width=8) for y in (170, 250, 330)]; d.pieslice((170, 50, 430, 140), 180, 360, fill=(126, 132, 136))
        d.ellipse((40, 420, 560, 560), fill=(74, 36, 20)); d.polygon([(280, 300), (360, 300), (400, 470), (230, 470)], fill=(74, 36, 20)); d.ellipse((120, 452, 300, 490), fill=(120, 66, 38))
    return im


@lru_cache(None)
def exhibit(cid, size): return draw_exhibit(cid).resize((size, size), Image.LANCZOS)


@lru_cache(None)
def wall(w, h):
    im = R.vgrad(w, h, WALL_T, WALL_B).convert("RGB"); d = ImageDraw.Draw(im)
    for x in range(0, w, 120): d.line((x, 0, x, h), fill=(26, 44, 50), width=2)
    sh = Image.new("L", (w, h), 0); ImageDraw.Draw(sh).ellipse((-w * 0.1, -h * 0.55, w * 1.1, h * 0.55), fill=46)
    return Image.composite(Image.new("RGB", (w, h), (255, 226, 170)), im, sh.filter(ImageFilter.GaussianBlur(120)))


@lru_cache(None)
def flashlight(size):
    """Soft round light spot (paste mask)."""
    m = Image.new("L", (size, size), 0); q = size // 5; ImageDraw.Draw(m).ellipse((q, q, size - q, size - q), fill=62)
    return m.filter(ImageFilter.GaussianBlur(size // 14))


@lru_cache(None)
def vitrine(size, label):
    """Glass display case with a handwritten placard (exhibit is pasted separately so it can sway)."""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im); s = size
    d.rounded_rectangle((s * .06, s * .02, s * .94, s * .8), s * .03, fill=(56, 80, 86, 255), outline=BRASS, width=max(4, s // 90))
    d.polygon([(s * .1, s * .05), (s * .34, s * .05), (s * .12, s * .6), (s * .1, s * .6)], fill=(255, 255, 255, 22))
    d.rounded_rectangle((s * .02, s * .79, s * .98, s * .85), 8, fill=(112, 76, 46)); d.polygon([(s * .08, s * .85), (s * .92, s * .85), (s * .88, s), (s * .12, s)], fill=(84, 56, 36))
    f = hand(s * .072)
    while f.getlength(label) > s * .66: f = hand(f.size - 2)
    d.rounded_rectangle((s * .14, s * .865, s * .86, s * .975), 8, fill=CARD); d.text((s * .5, s * .92), label, font=f, fill=INK, anchor="mm")
    return im


# ---------------- layouts ----------------
class Look:
    def __init__(self, kind):
        self.kind = kind; self.long = kind == "long"
        self.W, self.H = (1920, 1080) if self.long else (1080, 1920)
        if self.long:
            self.board = (50, 122, 1190, 800); self.name_w = 210; self.answer = (50, 812, 1190, 882); self.links = (50, 894, 1190, 946)
            self.clues = (1225, 122, 1872, 946); self.cap = (50, 956, 1872, 1064); self.cap_f, self.clue_f, self.chip_f, self.tag_f = 42, 40, 36, 24
        else:  # clues and captions end at 960: the like and comment buttons cover the right edge
            self.board = (50, 306, 1030, 894); self.name_w = 180; self.answer = (50, 906, 1030, 984); self.links = None
            self.clues = (50, 996, 960, 1374); self.cap = (50, 1386, 960, 1592); self.cap_f, self.clue_f, self.chip_f, self.tag_f = 54, 40, 38, 34


def text_box(d, box, text, weight, size, fill, max_lines, center=True, min_size=28, gap=1.2):
    x0, y0, x1, y1 = box; f, lines = R.wrap(d, text, weight, size, x1 - x0, max_lines, min_size=min_size)
    while len(lines) * f.size * gap > y1 - y0 and f.size > min_size: f, lines = R.wrap(d, text, weight, f.size - 2, x1 - x0, max_lines, min_size=min_size)
    y = (y0 + y1) / 2 - (len(lines) - 1) * f.size * gap / 2
    for k, l in enumerate(lines): d.text(((x0 + x1) / 2 if center else x0, y + k * f.size * gap), l, font=f, fill=fill, anchor="mm" if center else "lm")
    return f.size


class Board:
    """Draws the case board: one row per person, a chip per room and per thing. Chips are open, struck out or confirmed."""
    def __init__(self, case, look):
        self.c, self.k = case, look
        self.by = {x["id"]: x for g in ("suspects", "rooms", "objects") for x in case[g]}
        x0, y0, x1, y1 = look.board; n = len(case["suspects"]); self.rh = (y1 - y0) / n
        self.n = n; self.chip_w = (x1 - x0 - look.name_w - 12 * n) / n; self.chip_h = min(74 if look.long else 84, (self.rh - (34 if look.long else 26)) / 2)

    def chip_box(self, s, x):
        """Pixel box of the chip for suspect s and room/thing x."""
        c, k = self.c, self.k; i = [q["id"] for q in c["suspects"]].index(s); isr = x in [r["id"] for r in c["rooms"]]
        j = [q["id"] for q in c["rooms" if isr else "objects"]].index(x)
        px = k.board[0] + k.name_w + 6 + j * (self.chip_w + 12); mid = k.board[1] + self.rh * (i + 0.5)
        py = mid - self.chip_h - 4 if isr else mid + 4
        return tuple(int(v) for v in (px, py, px + self.chip_w, py + self.chip_h))

    def status(self, yes, no, s, x):
        if (s, x) in yes: return "yes"
        if (s, x) in no: return "no"
        g = "rooms" if x in [r["id"] for r in self.c["rooms"]] else "objects"
        if any((s, o["id"]) in yes for o in self.c[g]) or any((p["id"], x) in yes for p in self.c["suspects"]): return "no"
        return "open"

    def label(self, x, w, size):
        """Full name if it fits at a readable size, else the short name."""
        for t in (self.by[x]["name"], self.by[x].get("short") or self.by[x]["name"]):
            t = t[0].upper() + t[1:]; f = R.font("Bold", size)
            while f.getlength(t) > w and f.size > 28: f = R.font("Bold", f.size - 1)
            if f.getlength(t) <= w: return t, f
        while f.getlength(t) > w: f = R.font("Bold", f.size - 1)
        return t, f

    def draw_chip(self, d, box, x, st):
        isr = x in [r["id"] for r in self.c["rooms"]]
        fill = GREEN if st == "yes" else OFF if st == "no" else ROOM_C if isr else CARD
        d.rounded_rectangle(box, 14, fill=fill, outline=(255, 255, 255) if st == "yes" else None, width=4)
        t, f = self.label(x, box[2] - box[0] - 12, self.k.chip_f)
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        tag = " / ".join(self.c["tags"][g]["label"] for g in self.by[x]["tags"])
        if tag:  # printed facts a clue relies on (upstairs, metal, cloth ...)
            d.text((cx, box[3] - self.k.tag_f * 0.66), tag, font=R.font("SemiBold", self.k.tag_f), fill=(235, 250, 240) if st == "yes" else OFF_T if st == "no" else (92, 78, 52), anchor="mm"); cy -= self.k.tag_f * 0.5
        d.text((cx, cy), t, font=f, fill=(255, 255, 255) if st == "yes" else OFF_T if st == "no" else INK, anchor="mm")
        if st == "no": w = f.getlength(t) / 2 + 8; d.line((cx - w, cy + 2, cx + w, cy + 2), fill=(158, 104, 96), width=5)

    def draw(self, im, yes, no):
        d = ImageDraw.Draw(im); k, c = self.k, self.c; x0, y0, x1, y1 = k.board
        who = next((s["id"] for s in c["suspects"] if ("culprit", s["id"]) in yes), None)
        for i, s in enumerate(c["suspects"]):
            t = y0 + i * self.rh
            d.rounded_rectangle((x0 - 8, t + 5, x1 + 4, t + self.rh - 5), 20, fill=(24, 41, 47), outline=RED if s["id"] == who else (52, 74, 80), width=7 if s["id"] == who else 3)
            a = avatar(s["id"], int(min(112, self.rh - 58))); im.paste(a, (int(x0 + k.name_w / 2 - a.width / 2 - 4), int(t + 12)), a)
            d.text((x0 + k.name_w / 2 - 4, t + 12 + a.height + 18), s["name"], font=R.font("Bold", 34), fill=(255, 255, 255), anchor="mm")
            for g in ("rooms", "objects"):
                for x in c[g]: self.draw_chip(d, self.chip_box(s["id"], x["id"]), x["id"], self.status(yes, no, s["id"], x["id"]))
        if not k.links:  # Shorts have no pair row: a matched room and thing with no owner yet get the same coloured frame
            L = [(r["id"], o["id"]) for r in c["rooms"] for o in c["objects"] if (r["id"], o["id"]) in yes and not any((s["id"], r["id"]) in yes for s in c["suspects"])]
            cols = dict(zip([r["id"] for r in c["rooms"]], (BRASS, (86, 150, 220), (178, 110, 206), (226, 120, 90))))  # colour follows the room
            for r, o in L:
                col = cols[r]
                for s in c["suspects"]:
                    if "no" in (self.status(yes, no, s["id"], r), self.status(yes, no, s["id"], o)): continue
                    for x in (r, o): d.rounded_rectangle(self.chip_box(s["id"], x), 14, outline=col, width=8)
        # culprit line: who / where / with what
        ax0, ay0, ax1, ay1 = k.answer; d.rounded_rectangle((ax0 - 8, ay0, ax1 + 4, ay1), 16, fill=(70, 34, 32))
        d.text((ax0 + 14, (ay0 + ay1) / 2), "CULPRIT", font=R.font("Black", 34), fill=(255, 214, 204), anchor="lm"); w = (ax1 - ax0 - 200) / 3
        for j, (g, q) in enumerate((("suspects", "who?"), ("rooms", "where?"), ("objects", "with what?"))):
            v = next((x for x in c[g] if ("culprit", x["id"]) in yes), None); b = (ax0 + 194 + j * w, ay0 + 9, ax0 + 194 + (j + 1) * w - 10, ay1 - 9)
            d.rounded_rectangle(b, 12, fill=RED if v else (48, 26, 26)); t, f = self.label(v["id"], w - 30, 36) if v else (q, R.font("Bold", 36))
            d.text(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), t, font=f, fill=(255, 255, 255) if v else (190, 140, 132), anchor="mm")
        if k.links:  # rooms and things matched before the person is known
            L = [(r, o) for r in c["rooms"] for o in c["objects"] if (r["id"], o["id"]) in yes and not any((s["id"], r["id"]) in yes for s in c["suspects"])]
            x = k.links[0]
            for r, o in L:
                t = f"{r['short']} + {o['short']}"; f = R.font("Bold", 30)
                w = (k.links[2] - k.links[0]) / 4 - 10
                while f.getlength(t) > w - 20: f = R.font("Bold", f.size - 1)
                d.rounded_rectangle((x, k.links[1], x + w, k.links[3]), 12, fill=(40, 84, 70)); d.text((x + w / 2, (k.links[1] + k.links[3]) / 2), t, font=f, fill=(226, 246, 234), anchor="mm"); x += w + 10


def draw_clues(im, case, k, shown, active, spoken=None):
    """Clue list; `shown` = how many are visible, `active` = clue numbers to highlight."""
    d = ImageDraw.Draw(im); x0, y0, x1, y1 = k.clues; n = len(case["clues"]); size = k.clue_f
    while True:  # one size for all clues
        L = [R.wrap(d, c["text"], "SemiBold", size, x1 - x0 - 78, 4, min_size=size) for c in case["clues"]]
        gap = 14 if k.long else 10; hs = [len(l) * size * 1.18 + 20 for _, l in L]
        if sum(hs) + gap * (n - 1) <= y1 - y0 or size <= 26: break
        size -= 1
    extra = min(26, (y1 - y0 - sum(hs) - gap * (n - 1)) / n); y = y0
    for i, (f, lines) in enumerate(L):
        h = hs[i] + extra; on = i + 1 in active
        if i < shown:
            d.rounded_rectangle((x0, y, x1, y + h), 14, fill=BRASS if on else (38, 58, 64)); col = INK if on else (232, 238, 236)
            d.text((x0 + 32, y + h / 2), str(i + 1), font=R.font("Black", size + 4), fill=INK if on else BRASS, anchor="mm")
            for j, l in enumerate(lines): d.text((x0 + 64, y + h / 2 + (j - (len(lines) - 1) / 2) * size * 1.18), l, font=f, fill=col, anchor="lm")
        y += h + gap
    return size


# ---------------- timeline ----------------
def plan_case(case, k, say, idx, total):
    """Segments of one case. say(text) -> seconds (queues the voice clip at the current time)."""
    segs = []; steps = case["steps"]; texts = [s["text"] for s in steps] if k.long else case["short_steps"]
    names = G.words_for(case)

    def seg(kind, dur, **kw): segs.append(dict(kind=kind, dur=dur, case=case, idx=idx, **kw)); say.t += dur
    def talk(kind, text, tail=0.25, **kw): d = say(text); seg(kind, d + tail, text=text, **kw)
    def fx(name, at=0.0): say.fx.append((say.t + at, name))

    story = sentences(case["short_story"])
    if not k.long: talk("hook", HOOK[case["id"]], 0.2)
    if k.long: fx("whoosh"); talk("title", f"Case {idx + 1}. {case['title']}.", 0.5)
    for i, s in enumerate(story): talk("story", s, 0.18 if i < len(story) - 1 else 0.35, i=i)
    fx("whoosh"); [talk("rule", x, 0.2) for x in sentences(RULES[case["id"]])]
    for i, c in enumerate(case["clues"]):
        fx("pop1"); talk("clue", c["text"].replace(' says: "', ' says, "'), 0.4 if k.long else 0.15, i=i)
    q = f"{who(case)} {WITNESS_SAY if case['statements'] else THINK_SAY[idx]}" if k.long else "Who did it? Pause now, or take five seconds."
    d = say(q); T = think_time(case, k.long)
    for s in range(int(T) - 5, int(T)): say.fx.append((say.t + d + s, "tick" if s < T - 1 else "tick_hi"))
    if k.long: [say.fx.append((say.t + d + h * T, "pop3")) for h in HINT_AT]
    seg("think", d + T, text=q, lead=d, T=T)
    if k.long: talk("solve", SOLVE_SAY[idx], 0.3)
    for i, tx in enumerate(texts):
        ss = sentences(tx); when = {}  # each new match appears during the sentence that states it
        for p in steps[i]["gives"]:
            j = next((j for j, s in enumerate(ss) if all(G.mentions(s, names[r]) for r in p)), len(ss) - 1); when.setdefault(j, []).append(tuple(p))
        for j, s in enumerate(ss):
            d = say(s); seg("step", d + (0.12 if j < len(ss) - 1 else 0.45 if k.long else 0.18), text=s, i=i, j=j, new=when.get(j, []), last=j == len(ss) - 1, at=d * 0.6)
            if when.get(j): say.fx.append((say.t - segs[-1]["dur"] + d * 0.6, "correct" if any(p == ("culprit", case["solution"]["culprit"][0]) for p in when[j]) else "pop4"))
    fx("stamp"); rs = sentences(case["reveal"]) if k.long else [sentences(case["reveal"])[0]]
    for i, s in enumerate(rs): talk("reveal", s, 0.2 if i < len(rs) - 1 else 0.5, i=i)
    fs = sentences(case["fact"] if k.long else case["short_fact"]); fx("whoosh")
    for i, s in enumerate(fs): talk("fact", s, 0.18 if i < len(fs) - 1 else 0.9 if k.long else 0.6, i=i)
    return segs


class Say:
    """Queues voice clips and sound effects while the plan is built."""
    def __init__(self, tts): self.tts, self.t, self.clips, self.fx = tts, 0.0, [], []

    def __call__(self, text):
        if self.tts is None: return 0.25 + len(text.split()) / SAY_WORDS
        text = re.sub(r"\b[A-Z]{3,}\b", lambda m: m[0].capitalize(), text)  # GOOD BOY was spelled out: "B O Y"
        text = re.sub(r"\bof (1[5-9]\d\d)\b", lambda m: "of " + say_map.year(m[1]), text)  # "the Exhibition of 1851": say_map reads it as a count
        a = self.tts(re.sub(r"\bA\.M\.|[\"]", "", text), VOICE); r = R._rms_db(a) if len(a) else -99
        if r > -60: a = a * 10 ** ((R.VOICE_RMS_DB - r) / 20)
        self.clips.append((self.t + 0.08, a)); return len(a) / SR + 0.08


def plan(cases, k, tts):
    say = Say(tts); segs = []; marks = []
    if k.long:
        for i, s in enumerate(INTRO): d = say(s); segs.append(dict(kind="intro", dur=d + 0.3, text=s, i=i, cases=cases)); say.t += d + 0.3  # the first chapter must start at 0:00 and last 10 s: the short intro belongs to case 1
    for i, c in enumerate(cases):
        marks.append((say.t if i else 0.0, f"Case {i + 1}: {c['title']} ({c['difficulty']})")); segs += plan_case(c, k, say, i, len(cases))
    if k.long:
        for i, s in enumerate(OUTRO): d = say(s); segs.append(dict(kind="outro", dur=d + (0.3 if i < len(OUTRO) - 1 else 3.5), text=s, i=i, cases=cases)); say.t += segs[-1]["dur"]
    t = 0.0
    for s in segs: s["start"] = t; t += s["dur"]
    return segs, marks, say, t


# ---------------- frames ----------------
class Painter:
    def __init__(self, k, total_cases): self.k, self.N, self.cache, self.boards = k, total_cases, {}, {}

    def head(self, im, seg):
        k, c = self.k, seg["case"]; d = ImageDraw.Draw(im); col = R.DIFF_COL[c["difficulty"]]
        if k.long:
            if seg["kind"] == "think": text_box(d, (50, 24, 1190, 104), who(c), "Black", 58, BRASS, 1, center=False, min_size=36); return
            d.text((50, 62), f"CASE {seg['idx'] + 1}", font=R.font("Black", 46), fill=BRASS, anchor="lm"); x = 50 + R.font("Black", 46).getlength(f"CASE {seg['idx'] + 1}") + 24
            d.text((x, 62), c["title"], font=R.font("Bold", 46), fill=(255, 255, 255), anchor="lm"); w = x + R.font("Bold", 46).getlength(c["title"]) + 26
            d.rounded_rectangle((w, 40, w + 170, 86), 23, fill=col); d.text((w + 85, 63), c["difficulty"].upper(), font=R.font("Black", 28), fill=INK, anchor="mm")
            for i in range(self.N): d.ellipse((1872 - (self.N - i) * 36, 52, 1872 - (self.N - i) * 36 + 22, 74), fill=BRASS if i <= seg["idx"] else (52, 74, 80))
        else:
            t = "WHO DID IT?" if seg["kind"] == "think" else who(c).upper(); size = next((q for q in range(76, 55, -2) if R.font("Black", q).getlength(t) <= 960), 76)  # one line if it fits
            text_box(d, (60, 150, 870 if seg["kind"] == "think" else 1020, 296), t, "Black", size, BRASS, 2, min_size=50, gap=1.06)

    def caption(self, im, text, color=(255, 255, 255), box=None):
        k = self.k; b = box or k.cap; d = ImageDraw.Draw(im); d.rounded_rectangle((b[0] - 8, b[1], b[2] + 4, b[3]), 18, fill=(10, 18, 22))
        text_box(d, (b[0] + 20, b[1] + 6, b[2] - 20, b[3] - 6), text, "Bold", k.cap_f, color, 2 if k.long else 4, min_size=30)

    def bd(self, seg):
        c = seg["case"]
        if c["id"] not in self.boards: self.boards[c["id"]] = Board(c, self.k)
        return self.boards[c["id"]]

    def marks(self, seg, after):
        """(yes, no) on the board; `after` = this sentence's matches included."""
        c = seg["case"]; yes, no = set(), set()
        i = seg["i"] if seg["kind"] == "step" else 0
        ex = [s for s in G.Case(c).steps()] if c["id"] not in self.cache else self.cache[c["id"]]; self.cache[c["id"]] = ex
        for s in ex[:i]: yes |= {tuple(p) for p in s["gives"]}; no |= {tuple(p) for p in s["rules_out"]}
        if seg["kind"] == "step":
            for p in seg["before"]: yes.add(p)
            if after: yes |= set(seg["new"])
            if after and seg["last"]: no |= {tuple(p) for p in ex[i]["rules_out"]}
        return yes, no

    def case_frame(self, seg, shown, active, after=False, cap=None, capcol=(255, 255, 255)):
        im = wall(self.k.W, self.k.H).copy(); self.head(im, seg); yes, no = self.marks(seg, after)
        self.bd(seg).draw(im, yes, no); draw_clues(im, seg["case"], self.k, shown, active); self.caption(im, cap if cap is not None else seg["text"], capcol)
        return im

    def people(self, im, seg, y, lit):
        c, k = seg["case"], self.k; n = len(c["suspects"]); size = 150 if k.long else 170; x0, x1 = (900, 1860) if k.long else (40, 1040)
        d = ImageDraw.Draw(im)
        for i, s in enumerate(c["suspects"]):
            cx = int(x0 + (x1 - x0) * (i + 0.5) / n); a = avatar(s["id"], size); im.paste(a, (cx - size // 2, y), a)
            d.text((cx, y + size + 26), s["name"], font=R.font("Black", 40), fill=BRASS if s["id"] in lit else (255, 255, 255), anchor="mm")
            d.text((cx, y + size + 66), s["job"], font=R.font("SemiBold", 28), fill=(196, 208, 208), anchor="mm")

    def scene(self, seg):
        """Story / fact scene without the exhibit (it sways, so frame() pastes it)."""
        k, c = self.k, seg["case"]; im = wall(k.W, k.H).copy(); d = ImageDraw.Draw(im)
        x, y, s = self.case_pos(); v = vitrine(s, c["exhibit"]); im.paste(v, (x, y), v)
        fact = seg["kind"] == "fact"
        if k.long:
            if seg["kind"] == "title":
                d.text((1370, 330), f"CASE {seg['idx'] + 1}", font=R.font("Black", 80), fill=BRASS, anchor="mm"); text_box(d, (890, 390, 1860, 700), c["title"], "Black", 104, (255, 255, 255), 3, min_size=60, gap=1.1)
                d.rounded_rectangle((1270, 740, 1470, 800), 30, fill=R.DIFF_COL[c["difficulty"]]); d.text((1370, 771), c["difficulty"].upper(), font=R.font("Black", 34), fill=INK, anchor="mm")
            elif fact:
                d.rounded_rectangle((1130, 150, 1610, 236), 43, fill=GREEN); d.text((1370, 194), "THE TRUE PART", font=R.font("Black", 46), fill=(255, 255, 255), anchor="mm")
                text_box(d, (900, 280, 1850, 850), seg["text"], "Bold", 66, (255, 255, 255), 7, min_size=44); text_box(d, (900, 890, 1850, 980), "Source: " + credit(c), "SemiBold", 30, (176, 192, 192), 2, min_size=24)
            else:
                self.head(im, seg); text_box(d, (900, 150, 1850, 640), seg["text"], "Bold", 70, (255, 255, 255), 6, min_size=46); self.people(im, seg, 700, ())
        else:
            if fact:
                d.rounded_rectangle((250, 160, 830, 262), 50, fill=GREEN); d.text((540, 212), "THE TRUE PART", font=R.font("Black", 56), fill=(255, 255, 255), anchor="mm")
                text_box(d, (60, 1000, 1020, 1480), seg["text"], "Bold", 66, (255, 255, 255), 7, min_size=44); text_box(d, (60, 1500, 1020, 1590), "Source: " + credit(c), "SemiBold", 34, (176, 192, 192), 2, min_size=24)
            else:
                self.head(im, seg); text_box(d, (60, 985, 1020, 1310), seg["text"], "Bold", 66, (255, 255, 255), 4, min_size=46); self.people(im, seg, 1322, ())
        return im

    def case_pos(self): return (90, 150, 760) if self.k.long else (210, 310, 660)

    def reveal(self, seg):
        k, c = self.k, seg["case"]; im = wall(k.W, k.H).copy(); d = ImageDraw.Draw(im); s, r, o = c["solution"]["culprit"]; by = {x["id"]: x for g in ("suspects", "rooms", "objects") for x in c[g]}
        cx = 480 if k.long else 540; a = avatar(s, 520); ty = 200 if k.long else 250; im.paste(a, (cx - 260, ty), a)
        d.rounded_rectangle((cx - 210, ty + 470, cx + 210, ty + 570), 22, fill=RED); d.text((cx, ty + 520), "CULPRIT", font=R.font("Black", 60), fill=(255, 255, 255), anchor="mm")
        d.text((cx, ty + 640), by[s]["name"], font=R.font("Black", 100), fill=(255, 255, 255), anchor="mm")
        for j, (x, col) in enumerate(((r, ROOM_C), (o, CARD))):
            b = (900 + j * 485, 210, 1365 + j * 485, 320) if k.long else (70 + j * 480, 980, 530 + j * 480, 1090)
            d.rounded_rectangle(b, 22, fill=col); text_box(d, (b[0] + 16, b[1], b[2] - 16, b[3]), by[x]["name"][0].upper() + by[x]["name"][1:], "Black", 52, INK, 1, min_size=30)
        text_box(d, (900, 380, 1850, 880) if k.long else (60, 1130, 1020, 1580), seg["text"], "Bold", 70 if k.long else 66, (255, 255, 255), 6, min_size=44)
        return im

    def hall(self, seg):
        k = self.k; im = wall(k.W, k.H).copy(); d = ImageDraw.Draw(im)
        d.text((960, 110), "THE MUSEUM OF TRUE ODDITIES", font=R.font("Black", 78), fill=BRASS, anchor="mm")
        for i, c in enumerate(seg["cases"]):
            x, y = 330 + (i % 3) * 430, 180 + (i // 3) * 385; v = vitrine(370, c["exhibit"]); im.paste(v, (x, y), v); e = exhibit(c["id"], 250); im.paste(e, (x + 60, y + 34), e)
        self.caption(im, seg["text"])
        return im

    def base(self, seg, state):
        key = (seg["start"], state)
        if key in self.cache: return self.cache[key]
        for q in [q for q in self.cache if isinstance(q, tuple) and q[0] < seg["start"] - 30]: del self.cache[q]
        kd = seg["kind"]
        if kd in ("intro", "outro"): im = self.hall(seg)
        elif kd in ("hook", "title", "story", "fact"): im = self.scene(seg)
        elif kd == "reveal": im = self.reveal(seg)
        elif kd == "rule": im = self.case_frame(seg, 0, ())
        elif kd == "clue": im = self.case_frame(seg, seg["i"] + 1, (seg["i"] + 1,))
        elif kd == "solve": im = self.case_frame(seg, 99, ())
        elif kd == "think":
            c = seg["case"]; cap = f"HINT {state}: {c['hints'][state - 1]}" if state else c["question"] if self.k.long else seg["text"]  # Shorts: the words that are spoken
            im = self.case_frame(seg, 99, (), cap=cap, capcol=(255, 255, 255) if state == 0 else (255, 220, 140))
        else: im = self.case_frame(seg, 99, seg["uses"], after=bool(state))
        self.cache[key] = im
        return im

    def frame(self, seg, lt, T, total, prev):
        """One frame. prev = last frame of the previous segment (short cross-fade)."""
        k, kd = self.k, seg["kind"]; state = 0
        if kd == "think" and k.long: state = sum(lt - seg["lead"] >= h * seg["T"] for h in HINT_AT)
        if kd == "step": state = int(lt >= seg["at"] and (bool(seg["new"]) or seg["last"]))
        im = self.base(seg, state)
        if kd == "step" and state and lt < seg["at"] + 0.25: im = Image.blend(self.base(seg, 0), im, A.prog(lt, seg["at"], 0.25))
        elif prev is not None and lt < 0.22: im = Image.blend(prev, im, A.prog(lt, 0, 0.22))
        im = im.copy()
        if kd == "hook":  # from the first frame: a flashlight sweeps over the case, a red ring jumps from suspect to suspect and the lit one pops up
            im.paste((255, 236, 180), (int(540 + 330 * math.sin(lt * 1.9 - 0.9)) - 480, 150), flashlight(960))
            S = seg["case"]["suspects"]; n = len(S); q = int(lt / 0.5) % n; cx = int(40 + 1000 * (q + 0.5) / n); z = int(170 + 26 * A.ease_out_back(A.prog(lt % 0.5, 0, 0.2))) // 2 * 2
            a = avatar(S[q]["id"], z); im.paste(a, (cx - z // 2, 1492 - z), a); ImageDraw.Draw(im).ellipse((cx - z // 2 - 12, 1480 - z, cx + z // 2 + 12, 1504), outline=RED, width=14)
        if kd in ("intro", "outro"):  # the light moves over the six exhibits
            i = int(T / 0.6) % len(seg["cases"]); x, y = 330 + (i % 3) * 430, 180 + (i // 3) * 385; ImageDraw.Draw(im).rounded_rectangle((x + 14, y, x + 356, y + 304), 16, outline=RED, width=10)
        if kd in ("hook", "title", "story", "fact"):
            x, y, s = self.case_pos(); e = exhibit(seg["case"]["id"], (z := int(s * (0.68 + (0.05 * A.prog(lt, 0, seg["dur"]) if kd == "hook" else 0.05 * (1 - A.prog(lt, 0, 0.5)) if prev is not None and not k.long and kd == "story" and seg["i"] == 0 else 0))))); im.paste(e, (int(x + (s - z) / 2), int(y + s * 0.075 + 9 * math.sin(T * 1.7) - (0 if k.long else 50 * (1 - A.ease_out_back(A.prog(T, 0, 0.6)))))), e)
        if kd == "step" and state and lt < seg["at"] + 0.7:  # new matches pulse once
            d = ImageDraw.Draw(im); g = int(26 * (1 - A.prog(lt, seg["at"], 0.7)))
            for s, x in seg["new"]:
                if s in [q["id"] for q in seg["case"]["suspects"]]: b = self.bd(seg).chip_box(s, x); d.rounded_rectangle((b[0] - g, b[1] - g, b[2] + g, b[3] + g), 18, outline=(255, 255, 255), width=5)
        d = ImageDraw.Draw(im)
        if kd == "think" and lt > seg["lead"]:
            left = max(0.0, seg["T"] - (lt - seg["lead"])); cx, cy, r = (1846, 62, 0) if k.long else (965, 222, 62)
            if k.long:
                b = (1225, 24, 1872, 104); d.rounded_rectangle(b, 24, fill=(10, 18, 22)); w = (b[2] - b[0] - 130) * left / seg["T"]
                d.rounded_rectangle((b[0] + 16, 46, b[0] + 16 + max(24, w), 82), 16, fill=RED if left < 5 else BRASS); d.text((b[2] - 56, 64), str(math.ceil(left)), font=R.font("Black", 58), fill=(255, 255, 255), anchor="mm")
            else:
                d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(10, 18, 22), outline=(60, 80, 86), width=10); d.arc((cx - r, cy - r, cx + r, cy + r), -90, -90 + 360 * left / seg["T"], fill=RED if left < 2 else BRASS, width=12)
                d.text((cx, cy), str(math.ceil(left)), font=R.font("Black", 62), fill=(255, 255, 255), anchor="mm")
        if k.long: d.rectangle((0, k.H - 8, int(k.W * T / total), k.H), fill=BRASS)
        else: d.rectangle((0, 0, int(k.W * T / total), 10), fill=BRASS)
        return im


def prepare(segs):
    """Fill in what a step sentence needs: clues used and the matches already shown earlier in the same step."""
    seen = {}
    for s in segs:
        if s["kind"] != "step": continue
        key = (s["idx"], s["i"]); s["uses"] = tuple(s["case"]["steps"][s["i"]]["uses"]); s["before"] = list(seen.get(key, [])); seen.setdefault(key, []).extend(s["new"])
    return segs


def audio(say, total, wav, tmp, seed):
    v = np.zeros(int(SR * (total + 0.5)), np.float32); fx = np.zeros(int(SFX.SR * (total + 0.5)), np.float32)
    for at, a in say.clips: i = int(at * SR); v[i:i + len(a)] += a[: len(v) - i]
    for at, n in say.fx:
        a = SFX.load(n) * 10 ** ((R.SFX_DB[n] + 1) / 20); i = int(at * SFX.SR)
        if i < len(fx): fx[i:i + len(a)] += a[: len(fx) - i]
    m = SFX.music("focus", total + 0.4, seed); m = m * 10 ** ((R.MUSIC_RMS_DB - 5 - R._rms_db(m[: SFX.SR * 20])) / 20)
    m = np.pad(m, (0, max(0, len(fx) - len(m))))[: len(fx)]; f = min(len(m), int(1.5 * SFX.SR)); m[-f:] *= np.linspace(1, 0, f)
    R.master_audio(v, fx, m, wav, tmp)


def render(cases, kind, path, tts, seed=0):
    t0 = time.time(); k = Look(kind); segs, marks, say, total = plan(cases, k, tts); prepare(segs); tmp = Path(tempfile.mkdtemp())
    audio(say, total, tmp / "final.wav", tmp, seed); P = Painter(k, len(cases))
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{k.W}x{k.H}", "-r", str(FPS), "-i", "-", "-i", str(tmp / "final.wav"),
                          "-c:v", "libx264", "-preset", "veryfast", "-tune", "animation", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(path)], stdin=subprocess.PIPE)
    si, prev, last = 0, None, None
    for fi in range(int(round(total * FPS))):
        T = fi / FPS
        while si + 1 < len(segs) and T >= segs[si + 1]["start"]: si += 1; prev = last
        last = P.frame(segs[si], T - segs[si]["start"], T, total, prev); p.stdin.write(last.tobytes())
    p.stdin.close(); p.wait()
    for f in tmp.glob("*"): f.unlink()
    tmp.rmdir()
    if p.returncode: raise RuntimeError("ffmpeg failed")
    print(f"{kind}: {total:.1f} s video in {time.time() - t0:.0f} s")
    return total, marks


def thumbnail(cases, path):
    im = wall(1280, 720).copy(); d = ImageDraw.Draw(im); c = cases[-1]; v = vitrine(560, c["exhibit"]); im.paste(v, (690, 80), v); e = exhibit(c["id"], 380); im.paste(e, (780, 122), e)
    d.text((60, 150), "WHO", font=R.font("Black", 170), fill=(255, 255, 255), anchor="lm", stroke_width=8, stroke_fill=INK); d.text((60, 320), "DID IT?", font=R.font("Black", 170), fill=BRASS, anchor="lm", stroke_width=8, stroke_fill=INK)
    for i, s in enumerate(c["suspects"]): a = avatar(s["id"], 158); im.paste(a, (44 + i * 162, 490), a)
    im.save(path, quality=92)


def ts(s): return f"{int(s) // 60}:{int(s) % 60:02d}"


def meta(cases, kind, mp4, total, marks, jpg=None):
    base = {"file": mp4.name, "category": "Logic puzzle", "duration": round(total, 1), "seed": 0,
            "arms": {"voice": VOICE, "format": FORMATS[kind], "case": "+".join(c["id"] for c in cases)}}
    src = "\n".join(f"{c['title']}: {links(c)}" for c in cases)
    if kind == "long":
        return {**base, "thumbnail": jpg.name, "title": "Can You Solve These 6 Museum Mysteries? (Easy to Hard Logic Puzzles)", "alt_title": "6 Logic Mysteries: Find the Culprit Before the Clock Runs Out",
                "description": "Six short deduction puzzles with fair clues, 20 to 30 seconds to think, two hints each and a full explanation. The museum and its staff are made up. The fact at the end of each case is true.\n\nChapters:\n"
                + "\n".join(f"{ts(t)} {n}" for t, n in marks) + "\n\nSources:\n" + src + "\n\n#logicpuzzle #mystery #brainteaser",
                "chapters": [[round(t, 1), n] for t, n in marks], "tags": ["logic puzzle", "mystery", "deduction", "brain teaser", "riddles", "whodunit", "detective puzzle", "quiz"]}
    c = cases[0]
    return {**base, "title": f"{who(c)} 4 clues, 1 culprit #shorts", "description": f"{c['question']} Four clues, five seconds, and the full solution in the video.\n\nThe true part: {c['short_fact']}\nSource: {links(c)}\n\n#logicpuzzle #mystery #shorts",
            "tags": ["logic puzzle", "mystery", "brain teaser", "riddle", "whodunit", "shorts"], "tiktok_caption": f"{c['title']}: who did it? #logicpuzzle #riddle"}


def sheet(mp4, out, every, cols=6, w=480):
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)], capture_output=True, text=True).stdout)
    rows = max(1, math.ceil(math.ceil(dur / every) / cols))
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp4), "-vf", f"fps=1/{every},scale={w}:-2,tile={cols}x{rows}", "-frames:v", "1", "-q:v", "4", str(out)])
    if r.returncode: raise RuntimeError("contact sheet failed")


def stills(cases, kind, d):
    """Key frames without voice, for a quick look."""
    d = Path(d); d.mkdir(parents=True, exist_ok=True); k = Look(kind); segs, _, _, total = plan(cases, k, None); prepare(segs); P = Painter(k, len(cases)); n = 0
    want = {}
    for s in segs: want[(s.get("idx", -1), s["kind"])] = s  # last segment of each kind per case
    for s in sorted(want.values(), key=lambda s: s["start"]):
        P.frame(s, s["dur"] - 0.05 if s["kind"] != "think" else s["lead"] + (0.75 * s["T"] if s["T"] > 9 else 0) + 1, s["start"], total, None).save(d / f"{kind}-{n:02}-{s['kind']}.png"); n += 1


def uploaded(kind):
    """Case ids already on the channel in this format, from the records upload_youtube.py writes after each single upload."""
    p, fmt = VIDEOS[kind], FORMATS[kind]; out = set()
    for v in json.loads(p.read_text()) if p.exists() else []:
        a = v.get("arms") or {}
        if a.get("format") == fmt: out |= set(a.get("case", "").split("+"))
    return out


# hours before and after a quiz cron time in which a mystery upload would make the real quiz video skip itself:
# late crons, the 2 h double-post check (produce.yml) and catchup.py's 24 h look-back (long-form) all count any upload
QUIET = {"short": ("produce.yml", 2.5, 5), "long": ("longform-quiz.yml", 2, 24)}


def slot_clash(kind, now):
    """The quiz slot a mystery upload would knock out now, or None."""
    import catchup
    wf, before, after = QUIET[kind]; h = lambda x: dt.timedelta(hours=x)
    ts = [catchup.cron_next(c, now - h(after)) for c in catchup.crons_of(wf)]
    return min((t for t in ts if t and t <= now + h(before)), default=None)


def short_wait(now, vids):
    """Why a mystery Short has to wait (or None). The quiz crons fire 2 to 11 h late, and a late one skips itself when any Short went
    out under 5 h before: so the newest quiz slot must have its video first, and two Shorts keep catchup.GAP_H between them."""
    import catchup
    old = [t for c in catchup.crons_of("produce.yml") if (t := catchup.cron_next(c, now - dt.timedelta(hours=24))) and t <= now]
    pub = [(catchup._ts(v["published"]), (v.get("arms") or {}).get("format")) for v in vids if v.get("published")]
    if old and not any(p > max(old) and f != FORMATS["short"] for p, f in pub): return f"the quiz Short of the {max(old):%a %H:%M} UTC slot is not out yet"
    if pub and (now - max(pub)[0]) < dt.timedelta(hours=catchup.GAP_H): return f"the last Short is under {catchup.GAP_H} h old ({max(pub)[0]:%H:%M} UTC)"


def pick(kind, ids, allc):
    """The cases to render, or SystemExit when the set does not fit the script."""
    if bad := [i for i in ids if i not in allc]: sys.exit(f"unknown case id: {bad}; known: {sorted(allc)}")
    if len(set(ids)) != len(ids): sys.exit("a case id is listed twice")
    cases = [allc[i] for i in ids]
    if kind == "short":
        if any("short_steps" not in c or c["id"] not in HOOK for c in cases): sys.exit("a Short needs an easy case with short_steps and a line in HOOK")
        return cases
    cases.sort(key=lambda c: ["easy", "medium", "hard"].index(c["difficulty"]))  # stable: the given order inside a level
    if len(cases) != 6 or cases[0]["difficulty"] != "easy" or cases[-1]["difficulty"] != "hard":
        sys.exit("the long-form says 'six mysteries, from easy to hard': give exactly 6 ids with at least one easy and one hard case")
    return cases


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--kind", choices=["long", "short"], default="short"); ap.add_argument("--id", default="", help="comma list of case ids")
    ap.add_argument("--out", default="out"); ap.add_argument("--sheet", action="store_true"); ap.add_argument("--plan", action="store_true"); ap.add_argument("--stills")
    ap.add_argument("--fresh", action="store_true", help="before an upload: check the time slot, leave out cases already uploaded")
    a = ap.parse_args(); allc = {c["id"]: c for c in G.load()["cases"]}
    ids = [x.strip() for x in a.id.split(",") if x.strip()] or (LONG_IDS if a.kind == "long" else SHORT_IDS); cases = pick(a.kind, ids, allc)
    if a.fresh:
        if t := slot_clash(a.kind, dt.datetime.now(dt.timezone.utc)): sys.exit(f"not now: the {t:%a %H:%M} UTC quiz slot ({QUIET[a.kind][0]}) would skip itself after this upload. Try again later.")
        if a.kind == "short" and (w := short_wait(dt.datetime.now(dt.timezone.utc), json.loads(VIDEOS["short"].read_text()))): sys.exit(f"not now: {w}. Try again later.")
        done = uploaded(a.kind) & set(ids); print("already uploaded:", sorted(done) or "none")
        if done and a.kind == "long": sys.exit("a case of this long-form is already on the channel")
        cases = [c for c in cases if c["id"] not in done]
        if not cases: sys.exit("nothing left to upload")
        if a.kind == "short": cases = cases[:1]  # one Short per run, the next one on another day: close pairs split the views
    bad = {c["id"]: p for c in cases if (p := G.check_case(c))}
    if bad: sys.exit(f"unproven case: {bad}")
    jobs = [cases] if a.kind == "long" else [[c] for c in cases]
    if a.stills: [stills(j, a.kind, Path(a.stills) / (j[0]["id"] if a.kind == "short" else "long")) for j in jobs]; return
    if a.plan:
        for j in jobs: _, m, _, t = plan(j, Look(a.kind), None); print(a.kind, "+".join(c["id"] for c in j), f"about {t:.0f} s", [round(x) for x, _ in m])
        return
    from make_video import tts_factory
    tts = tts_factory(1.08 if a.kind == "long" else 1.15); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    for j in jobs:
        name = "mystery-long" if a.kind == "long" else f"mystery-short-{j[0]['id']}"; mp4 = out / f"{name}.mp4"; jpg = None
        total, marks = render(j, a.kind, mp4, tts)
        if a.kind == "long": jpg = out / f"{name}.jpg"; thumbnail(j, jpg)
        lo, hi = (600, 890) if a.kind == "long" else (50, 75)
        if not lo <= total <= hi: print(f"::warning::{name} is {total:.0f} s, wanted {lo}-{hi}")
        (out / f"{name}.json").write_text(json.dumps(meta(j, a.kind, mp4, total, marks, jpg), indent=2))
        if a.sheet: sheet(mp4, out / f"{name}-sheet.jpg", 12 if a.kind == "long" else 3)


if __name__ == "__main__":
    main()
