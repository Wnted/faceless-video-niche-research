"""Worksheet long-form: picture sheets (flags / emoji) at sheets 2, 5, 8 and picture rows fit left of the tick."""
import random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import worksheet as WS
import worksheet_long as WL


def test_picture_slots_and_count():
    sh = WL.pick_sheets(random.Random(5), 10)
    assert len(sh) == 10 and len({t for t, _ in sh}) == 10
    pic = [i for i, (_, qs) in enumerate(sh) if any(q.get("img") for q in qs)]
    assert pic and set(pic) <= {1, 4, 7}


def test_no_pictures_when_off():
    sh = WL.pick_sheets(random.Random(5), 10, pictures=False)
    assert not any(q.get("img") for _, qs in sh for q in qs)


def test_picture_rows_fit_left_of_tick():
    for p in WS.load_packs():
        if not WS.is_picture_pack(p) or not WS._renderable(p): continue
        for j, q in enumerate(p["questions"][:10]):
            pic = WL.row_pic(q)
            assert pic.width <= WL.IMG_MAXW and pic.height <= WL.IMG_MAXH
            assert WL.pic_left(j % 10, q) + pic.width < WL.tick_xy(j % 10)[0] - 30
            assert WL.ans_maxw(j % 10, q) > 150
