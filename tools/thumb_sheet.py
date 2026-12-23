"""One sheet with every subject / quiz_grid thumbnail, without titles, to judge them the way a phone shows them (160 px).

python tools/thumb_sheet.py <out dir> [--width 160]    writes thumbs/<id>.jpg, sheet.jpg (numbered) and key.json (number: what it is)
Covers scripts with thumb_subject (explained queue, sleep, sleep/held), the quiz grids and thumb_backfill.ROUND2.
"""
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
import longform_sleep as LS, thumb_backfill as TB, thumbs as T
from PIL import Image, ImageDraw


def items():
    for p in sorted((ROOT / "scripts/longform_explained/queue").glob("*.json")):
        s = json.loads(p.read_text(encoding="utf-8"))
        if s.get("thumb_subject"): yield f"explained-{s['id']}", "subject", s["thumb_subject"], s["thumb_text"], s["title"]
    for d in ("", "held/"):
        for p in sorted((ROOT / "scripts/sleep").glob(d + "0*.md")):
            e = LS.load_episode(p); yield f"sleep-{e['id'][:3]}", "subject", e["thumb_subject"], e["thumb_text"], e["title"]
    for g in T.GRIDS: yield f"quiz-{g}", "quiz_grid", T.GRIDS[g], T.grid_line(g, int(g[5:] or 1) - 1 if g.startswith("mixed") else 0), ""
    for v, (st, sub, w) in TB.ROUND2.items(): yield f"live-{v}", st, sub, w, ""


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--width", type=int, default=160); ap.add_argument("--cols", type=int, default=6); a = ap.parse_args()
    out = Path(a.out); (out / "thumbs").mkdir(parents=True, exist_ok=True); its = list(items()); w, h = a.width, a.width * 9 // 16; key = {}
    sheet = Image.new("RGB", (a.cols * (w + 14) + 14, -(-len(its) // a.cols) * (h + 28) + 14), (245, 245, 245)); d = ImageDraw.Draw(sheet)
    for i, (name, style, sub, words, title) in enumerate(its):
        p = out / "thumbs" / f"{name}.jpg"; T.try_subject(p, sub, words, out, style, strict=True)
        x, y = 14 + i % a.cols * (w + 14), 14 + i // a.cols * (h + 28); sheet.paste(Image.open(p).resize((w, h), Image.LANCZOS), (x, y))
        d.text((x, y + h + 3), str(i + 1), fill=(60, 60, 60)); key[i + 1] = {"id": name, "subject": sub, "words": words, "title": title}
    sheet.save(out / "sheet.jpg", quality=95); (out / "key.json").write_text(json.dumps(key, indent=1)); print(len(its), "thumbnails", sheet.size)


if __name__ == "__main__": main()
