# TEMP: the glow cache is keyed by id(im); keep the pictures so that an id is never used twice
p = "src/render.py"; s = open(p).read(); a = '    return cached(("glow", id(im)'
assert s.count(a) == 1
open(p, "w").write(s.replace(a, "    KEEP.append(im)\n" + a).replace("_img_cache = {}\n", "_img_cache = {}\nKEEP = []\n", 1))
