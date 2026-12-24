# TEMP: the glow cache is keyed by id(im); keep the pictures so that an id is never used twice
p = "src/render.py"; s = open(p).read(); a = '    return cached(("glow", id(im)'
assert s.count(a) == 1
open(p, "w").write(s.replace(a, "    KEEP.append(im)\n" + a).replace("_img_cache = {}\n", "_img_cache = {}\nKEEP = []\n", 1))
p = "src/anim.py"; s = open(p).read(); a = "        self.key = key if key is not None else id(img)\n"
assert s.count(a) == 1
open(p, "w").write("_KEEP = {}\n" .join(["", ""]) and s.replace(a, a + "        _KEEP.setdefault(id(img), img)\n").replace("class Sprite:", "_KEEP = {}\n\n\nclass Sprite:", 1))
p = "src/quiz_formats.py"; s = open(p).read(); a = '    return R.cached(("flag", name, id(img)'
assert s.count(a) == 1
open(p, "w").write(s.replace(a, "    R.KEEP.append(img)\n" + a))
