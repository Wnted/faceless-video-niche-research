"""The scenes that are built from a shot list (kit: src/sim_fast.py, shots: the scripts in scripts/facts_sim/queue)."""
from sim_fast import *  # noqa: F401,F403


# ---------------------------------------------------------------- balloons and a cow
def scene_cow():
    V, S = P["values"], Stage(); rb = V["wide"] / 2; W = Sky(DAY[0], DAY[1], strength=.75, horizon=.42); lamp = sun((.75, -.35, .5), 4.0, reach=45)
    sky = lambda k=DAY, **kw: W.set(*k, **kw)
    field = meadow(S, trees=10); red = star_cow(); C1 = S.add(red); farmer = S.add(actor("blue", (.12, .20, .42), hair=(.55, .55, .55), straw=True, beard=(.90, .90, .88))); pet = S.add(dog()); home = S.add(farmhouse()); air = S.add(plane())
    pilot = S.add(actor("wood", "navy", hair=(.30, .16, .06), skin=(.62, .36, .20))); bird = S.add(gull()); bl = S.add(bell()); B = Balloons(S, int(V["balloons"]), rb); ST = Strings(S, 16); bits = S.many(join([box((1, 1, 1), mat((.12, .36, .05), .9), bevel=.1)]), True)
    mud, wood_ = mat((.13, .070, .025), .85), mat("wood", .8); brown = S.many(join([ball(1, mud, seg=10)]), True); wind = S.many(join([box((1, 1, 1), mat((1, 1, 1), .9, emit=.6))]), True); chips = S.many(join([box((1, .35, .3), wood_)]), True)
    pat = S.add(empty()); ball(.17, mud, pat, (0, 0, .04), scale=(1, 1, .42), seg=20); ball(.115, mud, pat, (0, 0, .12), scale=(1, 1, .5), seg=16); ball(.055, mud, pat, (0, 0, .19), scale=(1, 1, .8), seg=12)
    sky_clouds = S.add(empty()); rng = random.Random(4)
    for k in range(16): c = cloud((rng.uniform(-34, 34), rng.uniform(16, 60), rng.uniform(3, 46)), rng.uniform(1.6, 3.6), k); c.parent = sky_clouds
    below = S.add(empty())
    for k in range(26): c = cloud((rng.uniform(-44, 44), rng.uniform(-6, 70), rng.uniform(-13, -9)), rng.uniform(2.4, 4.8), 50 + k); c.parent = below
    posts = []
    for k in range(11):
        e = S.add(empty()); box((.18, .18, 1.7), wood_, e, (0, 0, .5), .025); box((.17, .17, .30), mat((.20, .11, .05), .95), e, (0, 0, -.40), .03)
        for z in (.45, .95): box((1.75, .07, .16), wood_, e, (.85, -.10, z), .025)
        posts.append(e)
    # the living room: open towards the camera, true size
    room = S.add(empty()); wall, wood2 = mat((.93, .62, .40), .9), mat((.50, .28, .13), .7); box((5.2, 4.2, .1), wood2, room, (0, 0, -.05)); box((5.2, .1, 2.6), wall, room, (0, 2.05, 1.25)); box((.1, 4.2, 2.6), mat((.88, .54, .34), .9), room, (-2.55, 0, 1.25)); box((.1, 4.2, 2.6), mat((.88, .54, .34), .9), room, (2.55, 0, 1.25))
    box((2.2, .8, .45), mat("teal", .8), room, (-.9, 1.4, .30), .12); box((2.2, .25, .9), mat("teal", .8), room, (-.9, 1.80, .62), .10); box((.9, .06, .7), mat("white", .5), room, (1.5, 1.98, 1.55), .02); box((.74, .08, .54), mat("green", .5), room, (1.5, 1.96, 1.55)); cyl(.02, 1.3, mat("black", .4), room, (1.9, 1.5, .65)); cyl(.26, .30, mat("yellow", .6, emit=.7), room, (1.9, 1.5, 1.40), r2=.14)
    N_ROOM = int(V["room"]); cell = (50 / N_ROOM) ** (1 / 3); cells = []; g = random.Random(5)
    for z in range(int(2.4 / cell) + 1):
        for x in range(int(5 / cell) + 1):
            for y in range(int(4 / cell) + 1): cells.append((min(2.36, max(-2.36, -2.45 + (x + .5) * cell + g.uniform(-.06, .06))), min(1.9, -1.95 + (y + .5) * cell + g.uniform(-.06, .06)), max(.14, 2.36 - z * cell + g.uniform(-.05, .05))))
    cells = cells[:N_ROOM]
    dial = S.add(empty()); cyl(1.25, .16, mat("white", .5), dial, seg=48).rotation_euler = (math.pi / 2, 0, 0); mesh_ob(torus(1.25, .10), mat("red", .4), dial).rotation_euler = (math.pi / 2, 0, 0)
    for k in range(13): a = -2.3 + k * 4.6 / 12; o = box((.05, .04, .20), mat("black", .5), dial, (1.02 * math.sin(a), -.09, 1.02 * math.cos(a))); o.rotation_euler = (0, a, 0)
    needle = empty(dial, (0, -.13, 0)); box((.07, .04, .95), mat("red", .3), needle, (0, 0, .40), .01); ball(.10, mat("black", .3), needle, seg=16); plate_ = S.add(box((3.4, 1.7, .22), mat((.20, .24, .34), .5), None, (0, 0, .11), .06))

    def cowdo(t, loc=(0, 0, 0), rot=(0, 0, 0), kick=0.0, hz=1.7, spread=0.0, **f): S.show(C1, loc, rot); cow_legs(C1, t, kick, hz, spread); cow_face(C1, **f)
    def heap_over(loc, n, gap=2.2, sway=0.0, r=.012):
        q = B.size(n); c = V3(loc) + V3(-.12 + sway, 0, 1.02 + gap + q); ST.heap(V3(loc) + V3(-.12, 0, 1.44), c, q, .30, r); return n, c
    def bellbunch(at, t):
        """The stolen bell under its hundred balloons."""
        at = V3(at); q = B.size(100); c = at + V3(.06 * osc(t, .5), 0, .75 + q); S.show(bl, at, (.35 * osc(t, 1.1), .3 * osc(t, .9), 0)); return 100, c
    def farm(): S.show(field); S.show(home, (7.5, 17, 0), (0, 0, -.25)); S.show(sky_clouds, (0, 14, 6))

    def flight(t):
        """She gallops through the air after her bell. t = 0 is the first frame of the video, so the last shot ends on it."""
        farm(); sky(); x = -2.6 * t; p = V3(x, 0, 7.4 + .18 * osc(t, .55)); cowdo(t, p, (.05 * osc(t, .8), .10 + .05 * osc(t, 1.1), .12 * osc(t, .5)), .75, 1.9, look=(-.25, .1), wide=1.18, jaw=.55 + .3 * osc(t, 2.1), ears=(.35 + .25 * osc(t, 2), .5), head=(0, -.10 + .06 * osc(t, 1.9), .12 * osc(t, .9)))
        S.show(farmer, (x - 3.2 + .4 * t, 9.5, 0), (0, 0, -.5)); pose(farmer, L=(.2 * osc(t, 3), 2.6, 0), R=(.2 * osc(t, 3, .5), 2.6, 0), legs=(.5 * osc(t, 2), -.5 * osc(t, 2)), head=(-.5, 0, 0)); face(farmer, wide=1.2, brow=1, mouth=(1.1, .9))
        q = p + V3(-2.75 - .15 * osc(t, .4), -.25, .75 + .12 * osc(t, .7)); a, b = heap_over(p, V["balloons"], 2.0), bellbunch(q, t); B.put(a, b); set_tube(ST.t[15], q, b[1] - V3(0, 0, B.size(100)), .008)
        c = p + V3(-3.7 + .30 * t, -6.3 + .35 * t, -1.2 + .15 * t); return c, p + V3(-.70, 0, 1.55), 25., .05 * osc(t, .3)

    @S.view("fly")
    def _(s, u, d): return flight(s)

    @S.view("panic")
    def _(s, u, d):  # eye to eye, the bell swings through between her and us
        flight(s + 1.0); p = V3(-2.6 * (s + 1.0), 0, 7.4 + .18 * osc(s + 1.0, .55)); cowdo(s, p, (.05 * osc(s, .8), .10, .12 * osc(s, .5)), .75, 1.9, look=(-.1, -.15 + .3 * u), wide=1.32, small=.72, jaw=.6 + .35 * osc(s, 2.6), ears=(.5 * osc(s, 3), .5), head=(0, -.05, .20 * osc(s, 1.1)))
        return p + V3(-3.5 + .3 * u, -1.75 + .3 * u, 1.35), p + V3(-1.15, 0, 1.50), 30., -.10 + .16 * u

    @S.view("chase")
    def _(s, u, d):
        c, t, l, r = flight(s - d); q = 1 - smooth(u, 0, .92); p = V3(-2.6 * (s - d), 0, 7.4)   # from right behind her tail to the first frame
        return c.lerp(p + V3(3.6, -3.4, 2.4), q), t.lerp(p + V3(-1.8, -.2, 1.1), q), lerp(l, 23., q), r

    def tied(t): B.put(loose=[(-1.12 + .05 * osc(t, .6), .10, 2.95 + .04 * osc(t, .9))]); ST.draw([((-1.10, .12, 1.76), (-1.12 + .05 * osc(t, .6), .10, 2.95 - rb * 1.05 + .04 * osc(t, .9)))], .007)
    @S.view("one")
    def _(s, u, d):  # a balloon shoots up past the camera until its string is tight
        farm(); sky(); cowdo(s, chew=s * 11, look=(.3, -.2), blink=blinks(s, 1.0)); k = min(1, s / .55); y = 2.56 - 1.3 * (1 - pop(k)); z = V3(-1.12, .10, y); B.put(loose=[z]); ST.draw([((-1.10, .12, 1.76), z - V3(0, 0, rb * 1.05))], .007)
        return (-3.05 + .3 * u, -1.75 + .1 * u, 1.75 + .25 * u), (-1.05, .05, lerp(1.66, 1.93, smooth(u, 0, .6))), 32., .10 - .16 * u

    @S.view("chew")
    def _(s, u, d):
        farm(); sky(); tied(s); up = smooth(s, .25, .5) * (1 - smooth(s, .85, 1.0)); cowdo(s, chew=s * 15, look=(.15 * osc(s, .5), .95 * up), blink=max(pulse(s, .68, .09), pulse(s, .98, .08)), wide=1.0 + .1 * up, ears=(.5 * max(0, osc(s, 2.4)), .2), head=(0, .10 - .10 * up, .10 * osc(s, .8)), neck=(0, 0, .06 * osc(s, .7)))
        b = V3(-2.0 + 2.2 * u, -1.1 + .4 * osc(s, 1.6), 1.75 + .2 * osc(s, 2.3)); S.show(bird, (0, 0, -900)); return (-3.05 + .28 * u, -.62, 1.55 + .05 * u), (-1.10, 0, 1.50), 30., -.05 + .08 * u

    @S.view("bell")
    def _(s, u, d):  # a hundred balloons pull until the strap gives way
        farm(); sky(); off = max(0, s - .95); k = pop(min(1, s / .45)); q = B.size(100); at = V3(-1.02 - .5 * off, -.06 - 1.4 * off, .90 + 3.4 * off + 3.0 * off * off); strain = smooth(s, .3, .95) * (off == 0); c = V3(-1.12 - .5 * off, -.10 - 1.4 * off, 2.75 + .1 * strain + 3.4 * off + 3.0 * off * off - 2.2 * (1 - k))
        cowdo(s, look=(0, .95 if off else .3 + .5 * strain), wide=1.0 + .30 * smooth(s, .5, 1.05), small=1 - .25 * (off > 0), jaw=.75 * smooth(s, .9, 1.05), ears=(.9 * smooth(s, .6, 1.0), 0), neck=(0, .32 * strain - .12 * (off > 0) * math.exp(-5 * off), .06 * osc(s, 9) * strain), kick=.12 * strain, hz=5)
        S.show(bl, at, (.5 * osc(s, 5) * (off > 0) + .15 * osc(s, 9) * strain, 0, 0)); B.put((100, c)); w = [(at, (c.x + .35 * math.cos(a), c.y + .35 * math.sin(a), c.z - q * .75)) for a in (0, 1.3, 2.6, 3.9, 5.2)]; ST.draw(w, .008); S.put(bits, burst((-1.02, -.1, 1.0), off - .001 if off else -1, 10, 2.0, .04, 3))
        j = shake(s, .95, .07); return V3(-4.1 + .5 * u, -2.5, 1.55 + .25 * u) + j, V3(-1.0, 0, lerp(1.45, 2.35, smooth(s, .95, 1.35))) + j, 30.

    @S.view("room")
    def _(s, u, d):  # they rise, so the room fills from the ceiling down onto the farmer
        sky(((.9, .7, .5), (.98, .85, .7), 0, .9, .5)); S.show(room); n = int(N_ROOM * min(1, .12 + .95 * smooth(u, 0, .85))); full = smooth(u, .25, .8); z = cells[:n]; low = z[-1][2] if z else 2.4
        S.show(farmer, (.45, -1.55, 0), (0, 0, .15 * osc(s, 1.3)), 1.72); sq = max(0, 1.95 - low); pose(farmer, L=(-.2, 2.3 + .2 * osc(s, 4), 0), R=(-.2, 2.3 - .2 * osc(s, 4), 0), legs=(.1 * osc(s, 5), -.1 * osc(s, 5)), head=(.12 * full, 0, .18 * osc(s, 2.2))); face(farmer, look=(.4 * osc(s, 1), .8 * (1 - full)), wide=1 + .28 * full, brow=.4 + .8 * full, mouth=(1 + .1 * full, .2 + .9 * full))
        S.show(pet, (-.45, -1.45, 0), (0, 0, .9), 1.15); dog_do(pet, s, look=(0, .8), wide=1.15, legs=.25, ears=.4 * full, mouth=.9); keep = [p for p in z if (abs(p[0] - .45) > .40 or p[1] > -1.0 or p[2] > 1.80)]; keep = [p for p in keep if abs(p[0] + .45) > .45 or p[1] > -.8 or p[2] > 1.05]
        fly = [(lerp(-1.0, 1.2, k / 4), -2.5 - .35 * (k % 3), (k * .73 + s * 1.9) % 3.6 - .3) for k in range(5)]; B.put(loose=keep + fly); return (.22 - .15 * u, -4.85 + .55 * u, 1.42), (.16, 0, 1.36), 31., .03 - .06 * u

    @S.view("dog")
    def _(s, u, d):  # the whole lot leaves through the roof, with the dog
        farm(); sky(); h = 5.3 + 5.4 * s; hx = V3(6.2 - .8 * s, 13.0 - 2.6 * s, 0); q = B.size(V["room"]) * .72; p = V3(hx.x, hx.y, h); S.show(pet, p, (0, .25 + .2 * osc(s, 1.5), .9), 1.5); dog_do(pet, s, look=(0, -.6), wide=1.3, mouth=1.0, legs=.9, ears=1.2)
        c = p + V3(0, .3, 2.4 + q); B.put((V["room"] * .37, c)); ST.heap(p + V3(0, 0, .75), c, q, .12, .016, 10); S.show(farmer, (5.0, 12.2, .55 * abs(osc(s, 1.6))), (0, 0, .2), 1.72); pose(farmer, L=(0, 2.7, 0), R=(0, 2.7, 0), legs=(.4, -.4), head=(-.6, 0, 0)); face(farmer, look=(0, .9), wide=1.2, brow=1, mouth=(1.1, 1.0))
        S.put(chips, burst((6.6, 14.6, 4.9), s, 34, 6.5, .32, 2, 1.2)); j = shake(s, 0, .12); return V3(3.0, 3.8 + .6 * u, 3.2 + 1.5 * u) + j, V3(5.7, 13, 5.0 + 3.2 * u) + j, 33., -.06

    @S.view("fence")
    def _(s, u, d):  # post after post is torn out, over the camera, with the farmer on the end
        farm(); sky(); n = lerp(9000, V["twenty"], u); q = B.size(20000); L_ = []; big = V3(3.6, 5.2, 4.7 + q + 1.9 * u); B.put((n, big))
        for k, e in enumerate(posts):
            t0 = .42 + .15 * k; x = max(0, s - t0); up = min(4.6, 2.2 * x + 2.6 * x * x); jig = .04 * osc(s, 11, k * .3) * (0 < t0 - s < .35); base = V3(-3.4 + 1.72 * k, 1.6 + .22 * k, 0); S.show(e, base + V3(jig, -.5 * up * .5, .35 + up - .35), (.35 * math.sin(k * 2 + s * 3) * min(1, up), -.22 * min(1, up) + .10 * osc(s, 1.2, k * .2) * min(1, up), 0))
            L_.append((base + V3(0, -.25 * up, 1.35 + up), big + V3(math.cos(k) * q * .7, math.sin(k) * q * .7, -q * .66)))
        ST.draw(L_, .010); S.put(chips, [m for k in range(11) for m in burst((-3.4 + 1.72 * k, 1.3 + .2 * k, .1), s - .42 - .15 * k, 8, 3.2, .16, k, 1.3)]); x = max(0, s - 1.05); f = V3(1.35 + .15 * osc(s, 1.4), .55, min(3.2, 1.6 * x + 1.8 * x * x)); S.show(farmer, f, (0, .25 * osc(s, 1.5), .3), 1.72); hang = x > 0
        pose(farmer, L=(-.4 if not hang else -.15, 2.85, 0), R=(-.4 if not hang else -.15, 2.85, 0), legs=(.9 * osc(s, 2.6) * hang, -.9 * osc(s, 2.6) * hang), head=(-.15, 0, .2 * osc(s, 2))); face(farmer, look=(.2, -.7 if hang else .5), wide=1.25, brow=1, mouth=(1.15, 1.0))
        return (-1.6 + 1.4 * u, -4.2 + .3 * u, .7 + .5 * u), (.9, 1.4, 1.35 + 1.6 * smooth(u, .3, 1)), 26., -.07 + .05 * u

    @S.view("scale")
    def _(s, u, d):  # the needle hits the end and the dial gives up, the cow does not care
        farm(); sky(); S.show(plate_, (0, 0, .11)); drop = max(0, .45 - 4.2 * s * s) if s < .33 else 0; bounce = .10 * math.exp(-6 * max(0, s - .33)) * abs(osc(s, 2.6)); cowdo(s, (0, 0, .22 + drop + bounce), spread=.25 * math.exp(-5 * max(0, s - .33)) * (s > .33), chew=(s > .9) * s * 14, look=(-.5, .0), blink=.42 if s > .9 else 0, ears=(.5 * max(0, osc(s, 1.6)), .1), head=(0, .05, -.55 * smooth(s, .8, 1.1)), neck=(0, 0, -.35 * smooth(s, .8, 1.1)))
        a = -2.3 + 4.75 * min(1, max(0, s - .30) / .42) + (.10 * osc(s, 13) if s > .72 else 0); needle.rotation_euler = (0, a, 0); S.show(dial, (.55, 1.05, 3.05), (0, .05 * osc(s, 6) * (s > .72), -.35), 1.05); S.put(chips, burst((.55, .8, 3.05), s - .78, 16, 3.4, .10, 5)); j = shake(s, .33, .12)
        B.put((300, (-3.2 + .5 * u, 1.5, 4.0)), loose=[(-1.6 + .3 * s, -1.6, .5 + 1.6 * s), (2.6, -2.0, 1.6 * s - .6)]); return V3(-3.6 + .9 * u, -5.2 + .8 * u, 1.65) + j, V3(-.12, 0, 2.0) + j, 29., .05 - .06 * u

    @S.view("smug")
    def _(s, u, d):  # nose to the lens, chewing, one wink
        farm(); sky(); S.show(plate_, (0, 0, .11)); w = pulse(s, .72, .16); cowdo(s, (0, 0, .22), chew=s * 13, look=(-.05, -.12), blink=.38 + .1 * osc(s, .6), ears=(.5 * max(0, osc(s, 1.7)), .15), head=(0, .04, .16 * osc(s, .55)), neck=(0, 0, .05)); set_eye(C1["eyes"][0], (-.05, -.12), max(.38, w)); needle.rotation_euler = (0, 2.45 + .10 * osc(s, 13), 0); S.show(dial, (1.1, 1.9, 2.55), (0, .05 * osc(s, 6), -1.0), .9); B.put(loose=[(-2.0 + .3 * k, -1.3 + .8 * (k % 3), (k * .61 + s * 1.7) % 3.4 - .2) for k in range(5)])
        return (-3.0 + .42 * u, -.55 + .15 * u, 1.62), (-1.0, .02, 1.66), 25., -.08 + .10 * u

    @S.view("tying")
    def _(s, u, d):  # time lapse: he runs round her, the heap grows until it fills the sky
        farm(); sky(((lerp(.16, .10, u), lerp(.46, .28, u), lerp(.90, .60, u)), (lerp(.74, .55, u), lerp(.90, .70, u), 1.0), 0, .75, .42)); n = 20000 + 36000 * u ** 1.6; cowdo(s, chew=s * 20, look=(.6 * osc(s, 1.7), .3), ears=(.3, .1)); B.put(heap_over((0, 0, 0), n, 1.8)); a = s * 9.5
        S.show(farmer, (2.5 * math.cos(a) - .2, 1.9 * math.sin(a) - .3, .10 * abs(osc(s, 5))), (0, 0, a + math.pi), 1.72); pose(farmer, L=(-1.2, .5 * osc(s, 6), 0), R=(-1.2, .5 * osc(s, 6, .5), 0), legs=(.9 * osc(s, 5), -.9 * osc(s, 5))); face(farmer, wide=1.1, brow=-.5, mouth=(.9, .5))
        return (-3.4 - 2.6 * u, -7.0 - 9.5 * u, .9 + .3 * u), (0, 0, 2.4 + 4.0 * u), 25., .10 * u

    @S.view("hooves")
    def _(s, u, d):  # flat on the grass
        farm(); sky(); h = .55 * smooth(s, .55, 1.25) ** 1.4; pull = smooth(s, .1, .55); cowdo(s, (0, 0, h), (0, .06 * smooth(s, .5, .9), 0), kick=.55 * smooth(s, .6, .9), hz=2.6, look=(0, -.8), wide=1.25); B.put(heap_over((0, 0, h), V["balloons"], 1.8))
        S.put(bits, [m for k, x in enumerate((-.6, .5, -.45, .62)) for m in burst((x, (-.24, .24)[k % 2], .05), s - .58 - .05 * k, 16, 1.7, .06, k)]); S.put(brown, [Matrix.Translation((x - .02, y, .02)) @ Matrix.Diagonal((.16, .14, .02, 1)) for x in (-.5, .55) for y in (-.24, .24)]); return (-1.75 + .35 * u, -1.55, .12 + .10 * u), (-.15, 0, .34 + .26 * u), 26., -.05

    @S.view("whoa")
    def _(s, u, d):
        farm(); sky(); h = .7 + 1.1 * s; cowdo(s, (0, 0, h), (.12 * osc(s, 1.6), .05, .1 * osc(s, 1.2)), .95, 2.8, look=(.25 * osc(s, 3), -.35), wide=1.42, small=.62, jaw=.9, ears=(1.0 + .2 * osc(s, 6), 0), head=(0, .12, .14 * osc(s, 2.7))); B.put(heap_over((0, 0, h), V["balloons"], 1.8))
        S.put(wind, streaks((-2, 0, 2.5), s, 20, -14, .9, 3.4, 2)); return V3(-3.5 + .55 * u, -1.05, h + .95), V3(-.75, 0, h + 1.28), 25., .10 * osc(s, 1.3)

    H2 = 2.6
    @S.view("poop")
    def _(s, u, d):
        farm(); sky(); cowdo(s, (0, 0, H2), (0, -.06, 0), spread=.35, look=(.75, .1), blink=.75 * smooth(s, .1, .35), wide=1.0, ears=(-.35, .3), head=(0, 0, .95 * smooth(s, 0, .3)), neck=(0, 0, .65 * smooth(s, 0, .3))); C1["tail"].rotation_euler = (.2 * osc(s, 3), -1.9 * smooth(s, .05, .3), 0); B.put(heap_over((0, 0, H2), V["balloons"], 1.8)); f = s - .42
        S.show(pat, (1.10, 0, H2 + .95 - (4.9 * f * f if f > 0 else 0)), (.4 * f, 0, 0), 1.35 * min(1, max(.01, (s - .30) / .12))); return (3.5, -3.3 + .2 * u, H2 + .72 - .2 * u), (.10, 0, H2 + .95 - .45 * smooth(s, .5, 1)), 27., .05

    @S.view("splat")
    def _(s, u, d):  # down on the farmer, who looks up to see where she went
        farm(); sky(); hit = .42; S.show(farmer, (0, 0, 0), (0, 0, 0), (1.72, 1.72, 1.72 * (1 - .13 * math.exp(-9 * max(0, s - hit)) * (s > hit)))); a = s > hit; pose(farmer, L=(-.2, 1.2 * a, 0), R=(-.2, 1.2 * a, 0), head=(-.45 * (1 - a) + .10 * a, 0, 0)); face(farmer, look=(0, .9 if not a else -.1), wide=1.15 if not a else 1, blink=1 if a else 0, brow=1 if not a else -.8, mouth=(1, .5) if not a else (1.35, .10))
        S.show(pat, (0, -.02, 1.62 + max(0, hit - s) * 9.5) if not a else (0, -.02, 1.635), (0, 0, 1), 1.5 if not a else (2.0, 2.0, 1.1)); S.put(brown, burst((0, -.05, 1.75), s - hit, 26, 2.3, .05, 4, .8)); j = shake(s, hit, .05); return V3(-.55, -2.15 + .1 * u, 1.45) + j, V3(0, 0, 1.50) + j, 30.

    @S.view("strings")
    def _(s, u, d):  # from above her back: the strings go tight, the ground drops away
        farm(); sky(); h = H2 + .25 * smooth(u, .55, 1) ; cowdo(s, (0, 0, h), (.07 * osc(s, 5) * smooth(u, .3, 1), .03 * osc(s, 7), 0), .25 + .4 * u, 3, look=(-.2, .95), wide=1.05 + .3 * u, jaw=.3 * smooth(u, .5, 1), ears=(.7 * u, 0), head=(0, .40 * smooth(u, .1, .5), 0)); B.put(heap_over((0, 0, h), V["balloons"], 1.8, .08 * osc(s, 6) * u))
        S.show(farmer, (1.3, -1.2, 0), (0, 0, .3), 1.72); pose(farmer, L=(0, 1.3, 0), R=(0, 1.3, 0), head=(-.75, 0, 0)); face(farmer, look=(0, .9), brow=-.8, mouth=(1.2, .3)); S.show(pat, (1.3, -1.22, 1.62), (0, 0, 0), (2, 2, 1.1)); e = smooth(u, 0, 1); return (-3.3 + .9 * e, -2.3 + .3 * e, h + 3.0 - 1.9 * e), (-.62, 0, h + 1.0 + .60 * e), 24., .16 - .22 * u

    @S.view("up")
    def _(s, u, d):  # the camera hangs in the sky, she comes at it until her nose is at the lens; the strings run on past it
        farm(); sky(); h = 2.6 + 10.6 * u ** 1.7; cowdo(s, (0, 0, h), (.2 * osc(s, 2), .15, 0), 1.0, 3.2, look=(-.2, .9), wide=1.42, small=.62, jaw=1.0, ears=(-1.0, .8), head=(0, .5, .1 * osc(s, 5)), neck=(0, .55, 0)); B.put((V["balloons"], (0, 0, -900))); S.show(farmer, (1.0, -1.3, 0), (0, 0, .3), 1.72); pose(farmer, L=(0, 2.4, 0), R=(0, 2.4, 0), head=(-.8, 0, 0))
        ST.draw([((-.12 + .3 * math.cos(a), .3 * math.sin(a), h + 1.42), (-.12 + 9.0 * math.cos(a), 9.0 * math.sin(a), h + 30)) for a in (k * math.tau / 16 for k in range(16) if k not in (9, 10, 11))], .02); S.put(wind, streaks((0, 0, 9), s, 40, 46, 2.6, 5, 5)); return (-2.9, -2.6, 17.0), (-.6 * u, .1, lerp(h * .75, h + 1.1, u)), 25. + 9 * u, .5 * u

    @S.view("house")
    def _(s, u, d):  # past the chimney, where the dog ended up
        farm(); sky(); top = V3(9.0, 16.8, 6.1); h = 2.6 + 7.2 * u; p = V3(6.1, 14.2, h); S.show(pet, top + V3(.1, .2, .02), (0, 0, 1.15), 1.45); dog_do(pet, s, look=(.3, .5), wide=1.2, mouth=.4 + .6 * (osc(s, 3) > 0), ears=.4 * osc(s, 3), head=(0, -.35 * (u > .4), 0)); cowdo(s, p, (.12 * osc(s, 1.5), .1, .25), .9, 2.8, look=(.9, -.1), wide=1.3, jaw=.7, ears=(-.6, .3), head=(0, 0, .5), neck=(0, 0, .3)); B.put(heap_over(p, V["balloons"], 1.8))
        S.put(wind, streaks((6, 14, 6), s, 20, -30, 2.0, 6, 7)); return (4.0, 8.6, 7.0 + .5 * u), (7.35, 15.6, 6.2 + 1.3 * u), 25., -.10

    @S.view("bird")
    def _(s, u, d):  # it lands on her head, she looks up at it
        sky(); S.show(sky_clouds, (0, 6, -8 - 26 * u)); cowdo(s, (0, 0, 0), (0, .02, 0), .6, 2.2, look=(.05, .9 * smooth(u, .1, .35)), wide=1.3, small=.7, jaw=.5 * smooth(u, .3, .5), ears=(.8, 0), head=(0, -.05, .05 * osc(s, 3))); hd = C1["head"]; bpy.context.view_layer.update(); at = hd.matrix_world @ V3(-.02, 0, .34); S.show(bird, at + V3(.0, -.02, .15 + .5 * (1 - smooth(u, 0, .3))), (0, 0, 1.05 + .5 * osc(s, 1.2)), .85); flap(bird, s, 5, .55 * (1 - smooth(u, .2, .4)), fold=u > .35); B.put(heap_over((0, 0, 0), V["balloons"], 1.8))
        S.put(wind, streaks((-1, 1, 1.5), s, 16, -26, 1.2, 3.2, 9)); return (-3.0 + .2 * u, -1.35 + .1 * u, 1.72), (-1.22, 0, 1.92), 30., .06

    @S.view("plane")
    def _(s, u, d):  # it cuts past the lens, the pilot turns his head
        sky(HIGH_SKY); S.show(below); S.show(sky_clouds, (0, 14, -8)); x = 4.6 - 9.0 * u; p = V3(x, -1.0, .25); S.show(air, p, (.10 * osc(s, 1) - .06, 0, 0)); air_prop(air, s); S.show(pilot, p + V3(.62, 0, .12), (0, 0, -math.pi / 2 + 1.75 * smooth(u, .15, .5)), 1.15); pose(pilot, L=(0, .6, 0), R=(0, .6, 0), head=(0, 0, 0)); face(pilot, wide=1.35, brow=1, mouth=(1.1, 1.0))
        c = V3(-.9, 3.6, 1.2 + .9 * u); cowdo(s, c, (.1 * osc(s, 1.4), .05, .5), .8, 2.4, look=(.8, 0), wide=1.2, jaw=.35, ears=(.5 * osc(s, 3), 0), head=(0, 0, .75), neck=(0, 0, .5)); B.put(heap_over(c, V["balloons"], 1.8)); return (-.9, -6.0, 1.35), (-.1, 1.0, 1.25), 25., .07 - .12 * u

    def air_prop(a, s): a["prop"].rotation_euler = (s * 55, 0, 0)

    @S.view("spot")
    def _(s, u, d):  # her face when the bell sails by
        sky(HIGH_SKY); S.show(below); S.show(sky_clouds, (10, 20, -14)); see = smooth(s, .18, .36); q = V3(-3.6 - .9 * u, -.75, 1.40 + .06 * osc(s, 1)); cowdo(s, (0, 0, 0), (0, 0, 0), .5, 2.2, look=(-.75 * see, .05), wide=1.05 + .35 * see, small=1.1, ears=(1.0 * see, 0), jaw=.6 * see, head=(0, 0, .12 * see))
        B.put(heap_over((0, 0, 0), V["balloons"], 1.8), bellbunch(q, s)); set_tube(ST.t[15], q, q + V3(0, 0, .8), .008); return (-5.9, -1.9 + .2 * u, 1.45), (-1.3, -.25, 1.72), 27., .05

    return S.start()


# ---------------------------------------------------------------- stairs to the Moon
def scene_stairs():
    V, W = P["values"], Sky(DAY[0], DAY[1], strength=.75, horizon=.42); S = Stage(sun((.80, -.45, .4), 4.0, reach=45)); RISE, RUN = .17, .30
    NIGHT = ((.004, .006, .03), (.03, .05, .16), 1.0, .9, .45); ahead = lambda x=.45: setattr(S.lamp, "rotation_euler", (-.80, x, 0)); space = lambda amb=(.30, .33, .50), **k: W.set(*NIGHT, amb=amb, **k); at = lambda k: V3(0, k * RUN, (k + 1) * RISE)
    stone, edge = mat((.52, .45, .38), .85), mat((.95, .55, .03), .5, emit=.15); st = S.many(join([box((1.5, RUN * 1.02, .17), stone, None, (0, 0, -.085), .015), box((1.52, .05, .035), edge, None, (0, -RUN / 2 + .02, -.010))])); red = S.many(join([box((1.5, RUN, .15), mat("red", .4, emit=1.4, alpha=.55), None, (0, 0, -.085), .015)]))
    steps = lambda a, b: S.put(st, [tuple(at(k)) for k in range(a, b)]); field = meadow(S, trees=12, spread=30, n=500); home = S.add(farmhouse()); hero = S.add(actor("orange")); old = S.add(actor("orange", hair=(.80, .80, .80), beard=(.88, .88, .90))); climber = S.add(actor("red", (.10, .10, .12), hair=(.05, .04, .04), skin=(.62, .36, .20)))
    astro = S.add(actor("white", "white", hair=(.12, .06, .03), helmet=True, skin=(.80, .50, .32))); bird = S.add(gull())
    def lunch(parent, loc, k=1.0):
        e = empty(parent, loc); e.scale = (k,) * 3
        for z, c, q in ((-.030, (.80, .55, .28), .030), (0, "green", .012), (.016, "red", .014), (.040, (.80, .55, .28), .030)): box((.17, .16, q), mat(c, .8), e, (0, 0, z), .008 if q > .02 else 0)
        return e
    food = lunch(hero["armR"], (.012, -.045, -.235), 1.5); prey = lunch(bird["head"], (-.20, 0, -.05), 1.35); air_ = S.add(empty()); rng = random.Random(3)
    for k in range(14): c = cloud((rng.choice((-1, 1)) * rng.uniform(6, 30), rng.uniform(4, 50), rng.uniform(-3, 22)), rng.uniform(1.4, 3.0), k); c.parent = air_
    low = S.add(empty())
    for k in range(34): c = cloud((rng.uniform(-60, 60), rng.uniform(-10, 100), rng.uniform(-15, -9)), rng.uniform(3, 6), 40 + k); c.parent = low
    # the summit
    peak = S.add(empty()); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=70, y_segments=70, size=16); rock, snow = mat((.26, .27, .33), .95), mat((.94, .96, 1.0), .8)
    for v in bm.verts: q = math.hypot(v.co.x, v.co.y); v.co.z = -1.05 * q - .02 * q * q + 1.5 * noise.noise(v.co * .55) * min(1, q / 2.0) + .5 * noise.noise(v.co * 1.7) * min(1, q / 2)
    hill = mesh_ob(bm, snow, peak, smooth_=False); hill.data.materials.append(rock)
    for p in hill.data.polygons: p.material_index = int(p.normal.z < .52 + .12 * noise.noise(p.center * .8))
    flag = S.add(empty()); cyl(.018, 1.3, mat("white", .5), flag, (0, 0, .65), seg=8); fl = box((.55, .02, .34), mat("red", .7), flag, (.29, 0, 1.10), .01)
    # the space station, a cartoon of it
    iss = S.add(empty()); w = mat((.85, .86, .88), .4); pan = mat((.05, .10, .42), .25, spec=.8); capsule(.62, 4.6, w, iss, seg=28).rotation_euler = (0, math.pi / 2, 0); capsule(.50, 2.2, mat((.75, .68, .50), .5), iss, (0, 1.4, 0), 24).rotation_euler = (math.pi / 2, 0, 0); box((11, .16, .16), mat((.6, .6, .62), .5), iss, (0, 0, .95))
    for x in (-4.9, -3.4, 3.4, 4.9):
        for s in (-1, 1):
            box((1.15, 3.6, .05), pan, iss, (x, s * 2.2, .95), .01)
            for j in range(6): box((1.17, .03, .06), w, iss, (x, s * (.65 + .62 * j), .95))
    for x in (-1.6, 0, 1.6): cyl(.66, .10, mat((.5, .5, .55), .5), iss, (x, 0, 0), seg=28).rotation_euler = (0, math.pi / 2, 0)
    E1 = S.add(empty()); earth(60, E1, seg=128, tilt=(-.3, .2, 2.2)); E2 = S.add(empty()); earth(3.0, E2, tilt=(.35, 0, 2.4)); M2 = S.add(empty()); moon(.82, M2, seg=96); dots = S.many(join([box((.34, .16, .035), mat((.95, .9, .8), .6, emit=.35), None)])); me_ = S.add(empty()); ball(.16, mat("orange", .4, emit=1.6), me_, seg=20); ball(.30, mat("orange", .4, emit=.7, alpha=.35), me_, seg=20)
    MOON = V3(0, 11.0, 17.4); big = S.add(empty()); moon(16, big, craters=420, seg=220, seed=7); ground = S.add(empty()); moon(16, ground, craters=300, seg=200, seed=9)
    cake = S.add(empty()); cyl(.20, .13, mat((.96, .75, .80), .6), cake, (0, 0, .07), seg=28, bevel=.02); cyl(.205, .035, mat("white", .6), cake, (0, 0, .135), seg=28, bevel=.012); cyl(.012, .11, mat("blue", .5), cake, (0, 0, .20), seg=10); flame = ball(.022, mat((1, .75, .2), .3, emit=5), cake, (0, 0, .275), scale=(1, 1, 1.7), seg=10); hat = S.add(empty()); cyl(.10, .24, mat("purple", .6), hat, (0, 0, .12), seg=24, r2=.005); ball(.03, mat("yellow", .6), hat, (0, 0, .25), seg=10)
    hair_ = mat((.86, .86, .88), .95); brown = mat((.30, .16, .07), .95); beads = [S.add(ball(.10, hair_, seg=12)) for _ in range(70)]; dark = [S.add(ball(.10, brown, seg=12)) for _ in range(34)]; gone = S.many(join([box((1, 1, 1), stone, bevel=.1)]), True); conf = [S.many(join([box((1, .6, .15), mat(c, .5, emit=.2))]), True) for c in ("red", "yellow", "teal", "pink")]; wind = S.many(join([box((1, 1, 1), mat((1, 1, 1), .9, emit=.6))]), True)

    def climb(a, k, amp=.62, base=V3(0, 0, 0), rot=math.pi, lift=.05):
        """Person a after k steps."""
        n = math.floor(k); f = smooth(k - n, .15, .9); p = base + V3(0, (n + f) * RUN, (n + 1 + min(1, f * 1.4)) * RISE + lift * math.sin(f * math.pi)); S.show(a, p, (0, 0, rot)); walk(a, k, amp); a["head"].rotation_euler = (0, 0, 0); return p
    def whisk(a, pts, m=beads, r=1.0):
        """A beard as a string of balls through world points pts."""
        n = len(m); L = [0.0]
        for p, q in zip(pts, pts[1:]): L.append(L[-1] + (V3(q) - V3(p)).length)
        for k, o in enumerate(m):
            x = L[-1] * k / (n - 1); j = max(i for i in range(len(L) - 1) if L[i] <= x + 1e-6); f = (x - L[j]) / max(1e-6, L[j + 1] - L[j]); S.show(o, V3(pts[j]).lerp(V3(pts[j + 1]), f), scale=r * (1.15 - .55 * k / n) * (1 + .12 * math.sin(k * 2.1)))
    def chin(a): bpy.context.view_layer.update(); return a["head"].matrix_world @ V3(0, -.15, -.20)

    def leap(t):
        """Between the last step and the Moon, in slow motion. t = 0 is the first frame of the video and the end of the last shot."""
        space((.50, .52, .66)); steps(-60, 1); S.show(big, MOON, (.3, 0, .4 + .02 * t)); S.show(E1, (-95, 10, -78)); p = V3(0, .95 + .62 * t, .95 + .42 * t - .04 * t * t); S.show(old, p, (-.18 + .10 * osc(t, .4), 0, math.pi - .35 - .30 * smooth(t, 0, .8)))
        pose(old, L=(.4 * osc(t, 1.7), 1.7 + .5 * osc(t, 1.3), 0), R=(.4 * osc(t, 1.7, .5), 1.7 - .5 * osc(t, 1.3), 0), legs=(1.0 + .35 * osc(t, 1.5), -.9 - .35 * osc(t, 1.5)), head=(-.10, 0, -.45)); face(old, look=(.1, .3), wide=1.3, small=.75, brow=1, mouth=(1.2, 1.1))
        c = chin(old); whisk(old, [c] + [c + V3(.10 * math.sin(k * .8 + t * 3), -.42 * k, -.10 * k - .16 * math.sin(k * .5 - t * 2.4)) for k in range(1, 9)], r=.95); return V3(3.1 - .20 * t, .95 + .50 * t, .75 + .15 * t), V3(0, .85 + .60 * t, 1.66 + .34 * t), 33., .06 * osc(t, .25) - .05

    @S.view("leap")
    def _(s, u, d): return leap(s)

    @S.view("reach")
    def _(s, u, d):  # his face and his hands, coming at the lens, the beard and the whole Earth behind him
        t = s + .9; leap(t); p = V3(0, .95 + .62 * t, .95 + .42 * t - .04 * t * t); pose(old, L=(.3 * osc(s, 3), 2.5 + .3 * osc(s, 2.3), 0), R=(.3 * osc(s, 3, .5), 2.5 - .3 * osc(s, 2.3), 0), legs=(1.0 + .4 * osc(s, 2), -.9 - .4 * osc(s, 2)), head=(-.05, 0, .10 * osc(s, 1.4))); face(old, look=(0, .2 - .5 * u), wide=1.38, small=.62, brow=1, mouth=(1.2, .9 + .3 * osc(s, 3)))
        return p + V3(.85 - .35 * u, 2.1 - .45 * u, 1.35), p + V3(0, .1, .74), 34., .10 - .16 * u

    @S.view("jump")
    def _(s, u, d):  # three steps of run-up, then off the edge, into the first frame
        c, t, l, r = leap(s - d if s - d > -.34 else -.34); off = d - .34
        if s < off: k = -4.2 * (1 - s / off); p = climb(old, k, .9); old["head"].rotation_euler = (-.1, 0, -.6); face(old, look=(0, .4), wide=1.0, brow=-1, mouth=(1.1, .5)); pose_ = chin(old); whisk(old, [pose_] + [pose_ + V3(.06 * math.sin(j + s * 9), -.40 * j, -.24 * j + .05 * math.sin(j - s * 9)) for j in range(1, 9)], r=.95)
        q = 1 - smooth(u, .15, .95); return c.lerp(V3(2.6, -2.6, 1.0), q), t.lerp(V3(0, -.7, .7), q), l, r

    @S.view("feet")
    def _(s, u, d):  # shoes come at the lens, one step a second
        W.set(*DAY, amb=(.62, .66, .70)); ahead(0.45); S.show(field); S.show(home, (-7.6, -4.4, 0)); S.show(air_, (0, -60, 0)); steps(0, 40); k = 2 + s * 1.0 + .25; p = climb(hero, k, .9, lift=.10); pose(hero, L=(.3 * osc(s, .5), 0, 0), R=(-.6, .1, 0), legs=(hero["legL"].rotation_euler.x, hero["legR"].rotation_euler.x)); face(hero, mouth=(1.2, .2)); q = 2.1 + s
        return at(q) + V3(1.35 - .25 * u, .90, .66), at(q) + V3(.02, -.05, .46 + .04 * u), 30., .10 - .16 * u

    @S.view("sandwich")
    def _(s, u, d):
        W.set(*DAY, amb=(.62, .66, .70)); ahead(0.45); S.show(field); S.show(home, (-3.2, -9, 0), (0, 0, .3)); S.show(air_, (0, -60, 0)); steps(0, 60); p = climb(hero, 9 + s * 1.6, .55); a = hero["armR"]; a.rotation_euler = (-2.0 - .2 * osc(s, 1.5), .10, 0); food.scale = (1.7,) * 3; food.rotation_euler = (1.3, 0, s * 2.0); hero["armL"].rotation_euler = (-.3 * osc(s, .8), .6, 0); face(hero, look=(-.7, .1), wide=1.12, brow=.7, mouth=(1.45, .42), blink=blinks(s, 1.1)); hero["head"].rotation_euler = (0, .12 * osc(s, .9), .12); hero["body"].rotation_euler = (0, 0, 0)
        return p + V3(1.25 - .25 * u, 1.55 - .35 * u, 1.02), p + V3(-.02, 0, .68), 31., -.06 + .10 * u

    @S.view("gull")
    def _(s, u, d):  # it dives in from behind the camera, takes the bread and leaves over the lens
        W.set(*DAY, amb=(.62, .66, .70)); ahead(-0.45); S.show(field); S.show(home, (-3.0, 4.2, 0), (0, 0, .3)); S.show(air_, (0, -46, 6)); steps(0, 90); run = 1.7 * max(0, s - .92); p = climb(hero, 56 + s * 1.2 + 2 * run, .4 + .5 * (run > 0)); p = p - V3(0, 2 * run * RUN, 2 * run * RISE); hit = .62; a = s > hit; food.scale = (1.7 if not a else .001,) * 3; food.rotation_euler = (1.3, 0, .6); hero["armR"].rotation_euler = (-2.0 + (.6 * osc(s, 3) if a else 0), .10, 0); hero["armL"].rotation_euler = (-1.6 + .5 * osc(s, 4) * (run > 0) if a else -.2, .3, 0)
        look = (-.5, .3) if not a else (.3 * osc(s, 1.2), 1.0 - .4 * u); face(hero, look=look, wide=1.05 + .3 * a, small=1 - .25 * a, brow=.4 + .6 * a, mouth=(1.2, .3) if not a else (1.15, 1.25), tilt=.6 * a); hero["head"].rotation_euler = (-.25 * a, .1 * osc(s, 5) * a, 0); hand = p + V3(-.12, .34, .80); cam = p + V3(-1.35, 1.70, 1.10)
        x = s / hit if not a else (s - hit) / .55; g = cam.lerp(hand, smooth(x, 0, 1)) + V3(-.55 * (1 - x), .2, .55 * (1 - x)) if not a else hand + V3(.75 * x + .3 * x * x, 1.6 * x, .35 * x + 1.5 * x * x); S.show(bird, g, (0, .3 if not a else -.35, math.pi / 2 if not a else -math.pi / 2 + .3), 1.0); flap(bird, s, 5.5, .8); prey.scale = (1.35 if a else .001,) * 3; j = shake(s, hit, .03); hero["root"].location = p + V3(0, 2 * run * RUN * .42, 2 * run * RISE * .42 + .05 * abs(osc(s, 2)) * (run > 0)); return cam + V3(.15 * u, 0, 0) + j, p + V3(.02, run * .08, .80 + .16 * smooth(u, .4, .8)) + j, 27., .05 - .08 * u

    @S.view("everest")
    def _(s, u, d):  # the climber has fought for weeks, he strolls past
        W.set((.03, .16, .55), (.55, .78, .98), 0, .85, .42); S.show(low, (0, -20, 2)); S.show(peak, (0, 0, -.55))
        # the flight runs from left to right behind the summit: turned by a quarter, so it has its own copies
        S.put(side, [Matrix.Translation(V3(k * RUN, 1.55, (k + 1) * RISE - .15)) @ Matrix.Rotation(-math.pi / 2, 4, "Z") for k in range(-26, 26)]); k = -4.2 + 6.4 * u + 1.0; n = math.floor(k); f = smooth(k - n, .15, .9); S.show(hero, (( n + f) * RUN, 1.45, (n + 1 + min(1, f * 1.4)) * RISE - .15), (0, 0, math.pi / 2 - .5), 1.25); walk(hero, k, .7); food.scale = (.001,) * 3; hero["armR"].rotation_euler = (0, -2.2 - .4 * osc(s, 2.5), 0); hero["head"].rotation_euler = (0, 0, -.4); face(hero, look=(-.5, 0), brow=.5, mouth=(1.4, .3))
        S.show(climber, (-.05, .05, -.50), (0, 0, -.05 + .75 * smooth(u, .35, .6)), 1.25); see = smooth(u, .30, .45); pose(climber, L=(-.4, .5 + .3 * osc(s, 3), 0), R=(-1.2 * (1 - see), .4, 0), legs=(.25, -.2), head=(0, 0, .5 * see)); face(climber, look=(.6 * see, .1 * see), wide=1 + .4 * see, small=1 - .3 * see, brow=-.5 + 1.5 * see, mouth=(1.0, .25 + 1.0 * see)); S.show(flag, (-.62, -.05, -.60), (0, .10 + .05 * osc(s, 2), .2)); fl.rotation_euler = (0, 0, .25 * osc(s, 2.4))
        S.put(wind, [Matrix.Translation(V3((k_ * 1.37 + s * 7) % 7 - 3.5, -.9 + (k_ % 5) * .5, (k_ * .61) % 3.0 - .9 + .1 * osc(s, 1, k_ * .1))) @ Matrix.Scale(.028, 4) for k_ in range(60)]); return (-.35 + .35 * u, -3.6 + .25 * u, .45), (.10, .4, .52), 31., .05 - .08 * u

    side = S.many(st.src.data.copy(), True)

    @S.view("iss")
    def _(s, u, d):  # solar panels rush over the lens, the astronaut looks up from the coffee
        space((.34, .38, .55)); S.show(E1, (0, 30, -72), (0, 0, .03 * s)); S.show(iss, (4.6 - 5.2 * u, 3.4, 1.9 - .4 * u), (.25, .10, .35)); steps(-60, 60); p = climb(hero, -1.5 + 3.0 * u, .7); hero["root"].rotation_euler = (0, 0, math.pi + .9); food.scale = (.001,) * 3; hero["armL"].rotation_euler = (0, 2.3 + .4 * osc(s, 2.5), 0); hero["head"].rotation_euler = (0, 0, .75); face(hero, look=(.4, .2), brow=.6, mouth=(1.4, .35), blink=blinks(s, 1.2))
        see = smooth(u, .30, .45); S.show(astro, V3(-.98 + .10 * osc(s, .4), -.95, .98 + .08 * osc(s, .5)), (.12 * osc(s, .5), .22 + .1 * osc(s, .3), .35 - .1 * u), 1.05); pose(astro, L=(-.7, .8 + .3 * osc(s, 1.2), 0), R=(-.6, .5, 0), legs=(.4 + .2 * osc(s, .8), -.2), head=(0, 0, .55 * see)); face(astro, look=(.55 * see, .1), wide=1 + .45 * see, small=1 - .3 * see, brow=.2 + .8 * see, mouth=(1.0, .15 + 1.05 * see))
        return V3(-.9 + .5 * u, -3.3 + .3 * u, 1.55), V3(-.42, .2, 1.12), 27., -.10 + .16 * u

    @S.view("line")
    def _(s, u, d):  # from Earth back and back until the whole way is in the picture
        space((.22, .25, .40)); S.show(E2, (0, 0, -5.2), (0, 0, .3 * s)); S.show(M2, (0, 0, 6.6)); S.put(dots, [(0, 0, -2.1 + .062 * k) for k in range(128)]); S.show(me_, (0, -.18, -2.1 + 7.85 * V["year_pct"] / 100), scale=.75 + .35 * abs(osc(s, 1.6))); q = smooth(u, .05, .8)
        return (lerp(1.6, -2.5, q), -lerp(5.0, 26, q), lerp(-1.4, 2.0, q)), (0, 0, lerp(-1.95, .9, q)), 40., .25 * (1 - q)

    @S.view("birthday")
    def _(s, u, d):
        space((.40, .42, .58)); steps(-50, 50); S.show(E1, (30, -110, -78)); p = at(1) + V3(0, .02, -.17); S.show(hero, p + V3(0, .02, 0), (0, 0, 0 + .12 * osc(s, .5))); pose(hero, L=(-.95, .05, 0), R=(-.95, .05, 0), legs=(-1.45, -1.45), head=(.22 * smooth(s, .2, .7), .10 * osc(s, .5), 0)); food.scale = (.001,) * 3; dr = smooth(s, .15, .6); face(hero, look=(.6 * osc(s, .5) * (1 - dr), -.3 * dr), blink=.42 * dr, brow=.2 - .3 * dr, tilt=1.0 * dr, mouth=(1.3 - .5 * dr, .35 - .22 * dr))
        S.show(cake, p + V3(0, -.36, .17), (0, .04 * osc(s, 1), 0), .85); flame.scale = (1, 1, 1 + .3 * osc(s, 6)); bpy.context.view_layer.update(); S.show(hat, hero["head"].matrix_world @ V3(0, .02, .165), (.1, .12, 0)); [S.put(c, [m for m in burst(p + V3(0, -.3, .9), s * .55, 12, 1.8, .035, k, .7, 2.2, 1.4)]) for k, c in enumerate(conf)]
        return p + V3(.55 - .35 * u, -2.35 + .55 * u, .72), p + V3(0, 0, .52), 29., .05 - .08 * u

    @S.view("beard")
    def _(s, u, d):  # it shoots out of his chin, towards the lens
        ahead(0.45); space((.42, .44, .60)); steps(-50, 50); S.show(E1, (20, -110, -84)); p = climb(hero, 2 + 2.2 * s, .5); hero["root"].rotation_euler = (0, 0, math.pi); food.scale = (.001,) * 3; hero["head"].rotation_euler = (-.05, .06 * osc(s, 3), 0); g = smooth(s, .10, d * .9); face(hero, look=(.1 * osc(s, 3), -.85), wide=1.15 + .25 * g, small=.8, brow=1, mouth=(1.0, .5 + .7 * g), tilt=.4); hero["armL"].rotation_euler = (0, .8 + .4 * osc(s, 2.5), 0); hero["armR"].rotation_euler = (0, -.8 - .4 * osc(s, 2.5), 0); c = hero["root"].matrix_world @ V3(0, 0, 0); c = chin(hero) + V3(0, -.02, .05)
        L = 2.7 * g + .05; whisk(hero, [c + V3(.10 * math.sin(j * .9 + s * 5) * min(1, j / 3) + L * j * .045, min(1, j / 2.2) * .16 + L * j / 10 * .62, -L * j / 10 * .30 - .012 * j * j * g) for j in range(0, 11)], dark, 1.35); return p + V3(1.30 - .2 * u, 1.75, 1.10), p + V3(.05, .15, .60), 25., -.07 + .12 * u

    @S.view("trip")
    def _(s, u, d):  # eight meters of beard over the steps, and a foot on it
        ahead(-0.45); space((.42, .44, .60)); steps(-40, 60); S.show(E1, (-20, 40, -110)); hit = .24; f = max(0, s - hit); k = 1 + 1.6 * min(s, hit); p = climb(old, k, .8); fall = smooth(f, 0, .40)
        if f > 0: S.show(old, p + V3(0, .10 * fall, .30 * math.sin(fall * math.pi) - .04 * fall), (-.95 * fall, 0, math.pi - .5 * fall)); pose(old, L=(-.4 * fall, .4 + 1.9 * fall + .4 * osc(s, 4), 0), R=(-.4 * fall, .4 + 1.9 * fall - .4 * osc(s, 4), 0), legs=(-1.0 * fall + .3 * osc(s, 5) * fall, -.6 * fall - .3 * osc(s, 5) * fall), head=(.70 * fall, 0, 0))
        face(old, look=(0, .3), wide=1 + .35 * (f > 0), small=1 - .3 * (f > 0), brow=1 if f > 0 else -.2, mouth=(1.1, 1.2 if f > 0 else .2)); c = chin(old); n = 24; whisk(old, [c, c + V3(.28, .05, -.25)] + [at(k - 2 - j) + V3(.34 * math.sin(j * .55), 0, .06 + .02 * math.sin(j * 3)) + V3(0, .12 * osc(s * 2, 1, j * .1) * (f > 0), 0) for j in range(0, n)], r=1.0)
        j = shake(s, hit + .32, .08); return p + V3(-1.35 + .3 * u, 1.9 - .2 * u, 1.75) + j, p + V3(.08, -.7 + .45 * u, .22) + j, 25., .10 - .16 * u

    @S.view("top")
    def _(s, u, d):  # seen from the Moon: he makes it, arms up, the stairs fall away to Earth
        ahead(0.3); space((.46, .48, .64)); steps(-160, 1); S.show(E1, (-14, -150, -108)); k = min(0.0, -3.0 + 4.2 * s); p = climb(old, k, .7); up = smooth(s, .62, .85); old["armL"].rotation_euler = (-.1, .22 + 2.5 * up + .2 * osc(s, 3) * up, 0); old["armR"].rotation_euler = (-.1, -.22 - 2.5 * up + .2 * osc(s, 3) * up, 0); old["head"].rotation_euler = (-.12 * up, 0, 0); hop = .10 * abs(osc(s, 2)) * up; old["root"].location = p + V3(0, 0, hop)
        face(old, look=(0, .5), wide=1.1, brow=.8, blink=0, mouth=(1.45, .3 + .75 * up)); c = chin(old); whisk(old, [c, c + V3(.12, .06, -.28), c + V3(.22, .02, -.62)] + [at(k - 1 - j) + V3(.30 * math.sin(j * .6) + .1, 0, .07) for j in range(0, 20)], r=.95)
        for q, cc in enumerate(conf): S.put(cc, burst(p + V3(0, .2, .9), s - .66, 16, 2.6, .05, q, 1.0, 2.5, 1.6))
        if s > .95: S.show(flag, at(0) + V3(-.40, .02, 1.5 * max(0, 1 - (s - .95) / .14)), (0, .22 * math.exp(-5 * max(0, s - 1.09)) * osc(s, 5), math.pi - .35), .95); fl.rotation_euler = (0, 0, .3 * osc(s, 2.2))
        return V3(.75 - .3 * u, 2.55 - .3 * u, 1.25), V3(0, .05, .92), 27., .06 - .10 * u

    @S.view("gap")
    def _(s, u, d):  # the missing steps light up one by one, he wobbles on the last real one
        setattr(S.lamp, "rotation_euler", (.95, .75, .4)); space((.50, .52, .66)); steps(-60, 1); S.show(big, MOON, (.3, 0, .3)); n = int(round(count(now(s)))); S.put(red, [tuple(at(k + 1)) for k in range(max(0, min(14, n)))]); wob = smooth(s, .1, .4); S.show(old, at(0) + V3(0, .06, 0), (-.16 * wob + .13 * osc(s, 1.5) * wob, 0, math.pi - .55)); pose(old, L=(1.4 * osc(s, 2.4), 1.3, 0), R=(1.4 * osc(s, 2.4, .5), 1.3, 0), legs=(.25 * osc(s, 2.4), -.25 * osc(s, 2.4)), head=(-.1, 0, -.35))
        face(old, look=(.3, -.3 + .8 * u), wide=1.35, small=.65, brow=1, mouth=(1.05, 1.0), tilt=.5); c = chin(old); whisk(old, [c, c + V3(.14, -.05, -.30), c + V3(.22, -.20, -.70)] + [at(-1 - j) + V3(.30 * math.sin(j * .6) + .1, 0, .07) for j in range(0, 18)], r=.95); S.put(gone, burst(at(0) + V3(0, .25, -.1), s, 14, 1.6, .07, 3, .3, 6))
        q = smooth(u, .1, .9); return V3(2.0 + 2.6 * q, .9 - 2.0 * q, 1.15 + .35 * q), V3(0, .15 + 1.6 * q, .85 + .85 * q), 26., .06 - .10 * u

    @S.view("gullmoon")
    def _(s, u, d):  # it was faster
        space((.46, .48, .62)); S.show(ground, (0, 0, -16.0)); S.show(E1, (-55, 165, 38), (0, .3, 0)); pk = max(0, osc(s, 1.7)); S.show(bird, (0, 0, .235), (0, 0, 2.45), 1.25); flap(bird, s, 1, 0, fold=True); bird["head"].rotation_euler = (0, -.35 * pk, -.40 * smooth(s, .5, .7)); prey.scale = (.85 * (1 - .25 * smooth(u, .3, .8)),) * 3; S.show(flag, (.75, .7, -.05), (0, .06, -.3), .75)
        return V3(-.10 + .25 * u, -1.65 + .30 * u, .50), V3(.12, 0, .36), 28., -.05 + .08 * u

    def now(s): sh = [x for x in P["shots"] if x["view"] == "gap"][0]; return sh["start"] + s
    return S.start()


# ---------------------------------------------------------------- everybody jumps
RI = [(-71.80, 42.01), (-71.38, 42.02), (-71.38, 41.89), (-71.34, 41.88), (-71.33, 41.78), (-71.22, 41.71), (-71.13, 41.66), (-71.12, 41.50), (-71.20, 41.47), (-71.32, 41.47), (-71.30, 41.60), (-71.36, 41.72), (-71.41, 41.65), (-71.42, 41.47), (-71.48, 41.37), (-71.86, 41.31), (-71.79, 41.42)]  # rough corners, a cartoon map


def scene_jump():
    V, S = P["values"], Stage(); W = Sky(DAY[0], DAY[1], strength=.8, horizon=.42); sun((.75, -.45, .4), 4.0, reach=40); DUSK = ((.10, .09, .42), (1.0, .50, .42), 0, .85, .5); dusk = lambda: W.set(*DUSK, amb=(.62, .52, .66)); rng = random.Random(4)
    down, up = [S.many(crowd_mesh(c), True) for c in SHIRTS], [S.many(crowd_mesh(c, True), True) for c in SHIRTS]
    def crowd(items):
        """items: (feet, up vector, yaw, size, arms up, squash)."""
        A, B = [[] for _ in SHIRTS], [[] for _ in SHIRTS]
        for k, (o, z, tw, s, arms, sq) in enumerate(items): y = V3(math.sin(tw), math.cos(tw), 0); x = y.cross(z).normalized(); y = z.cross(x); (B if arms else A)[k % 8].append(Matrix(((x.x * s, y.x * s, z.x * s * sq, o[0]), (x.y * s, y.y * s, z.y * s * sq, o[1]), (x.z * s, y.z * s, z.z * s * sq, o[2]), (0, 0, 0, 1))))
        for c, a in zip(down + up, A + B): S.put(c, a)
    dave = S.add(actor("yellow", "navy", hair=(.80, .22, .04))); looks = [("orange", (.10, .05, .03), (.86, .55, .36)), ("teal", (.02, .02, .025), (.36, .18, .10)), ("purple", (.62, .42, .14), (.90, .62, .44)), ("red", (.05, .03, .03), (.62, .36, .20)), ("green", (.02, .02, .025), (.80, .50, .32))]; five = [S.add(actor(a, "navy", hair=b, skin=c)) for a, b, c in looks]; pet = S.add(dog())
    RP = 9.0; world = S.add(empty()); earth(RP, world, seg=128, tilt=(1.15, 0, 1.75)); puffs = S.add(empty())
    for k in range(9): c = cloud((0, 0, 0), .5, k); c.parent = puffs; a = k * .7 + .4; q = RP + 1.6 + .5 * (k % 3); c.location = (q * math.sin(a) * (1 if k % 2 else -1), 2.2 + k * .45, q * math.cos(a) - .9 * (k % 2))
    ball_people = []; n = 560
    for k in range(n): z = 1 - (1 - math.cos(.62)) * (k + .5) / n; a = k * 2.39996 + rng.uniform(-.1, .1); q = math.sqrt(1 - z * z); ball_people.append((V3(q * math.cos(a), q * math.sin(a), z), rng.uniform(-.5, .5), rng.uniform(.55, .68), rng.uniform(-1, 1)))
    # the island: grass on a slab, sand under it
    K = 13.0; pts = [((x + 71.49) * .748 * K, (y - 41.68) * K) for x, y in RI]; isle = S.add(empty())
    def slab(z0, z1, grow, m):
        bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x * grow, y * grow, z0)) for x, y in pts]); f.normal_update(); e = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, 0, z1 - z0), verts=[v for v in e["geom"] if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bmesh.ops.triangulate(bm, faces=[q for q in bm.faces if len(q.verts) > 4]); return mesh_ob(bm, m, isle, smooth_=False)
    slab(-.35, 0, 1.0, mat((.22, .50, .10), .9)); slab(-.80, -.30, 1.05, mat((.80, .62, .36), .95)); sea = S.add(empty()); cyl(400, .02, mat((.02, .33, .62), .16, spec=.7), sea, (0, 0, -.62), seg=128); flat = S.add(empty()); cyl(60, .02, mat((.22, .50, .10), .95), flat, (0, 0, -.01), seg=96)
    def inside(x, y):
        c = False
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
        return c
    spots = [];
    for _ in range(9000):
        p = (rng.uniform(-6, 6), rng.uniform(-6, 6))
        if inside(*p) and inside(p[0] * 1.04, p[1] * 1.04) and all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > .065 for q in spots): spots.append(p)
    drops = S.many(join([ball(1, mat((.75, .90, 1.0), .2), seg=10)]), True); dust = S.many(join([ball(1, mat((.90, .82, .70), .95), seg=10)]), True); wind = S.many(join([box((1, 1, 1), mat((1, 1, 1), .9, emit=.6))]), True); ring = S.add(mesh_ob(torus(1, .035), mat((.95, .95, .92), .8, emit=.4)))
    dial = S.add(empty()); cyl(1.7, .4, mat("white", .5), dial, seg=48).rotation_euler = (math.pi / 2, 0, 0); mesh_ob(torus(1.7, .13), mat("red", .4), dial).rotation_euler = (math.pi / 2, 0, 0); pan = S.add(empty()); cyl(5.4, .28, mat("grey", .35), pan, seg=64, bevel=.05); foot = S.add(empty()); box((6.4, 5, 5.2), mat("red", .45), foot, (0, 0, -2.6), .5); cyl(.7, 1.5, mat("grey", .3), foot, (0, 0, .3), seg=32)
    for k in range(13): a = -2.3 + k * 4.6 / 12; o = box((.08, .06, .28), mat("black", .5), dial, (1.38 * math.sin(a), -.23, 1.38 * math.cos(a))); o.rotation_euler = (0, a, 0)
    needle = empty(dial, (0, -.28, 0)); box((.10, .06, 1.35), mat("red", .3), needle, (0, 0, .55), .01); ball(.15, mat("black", .3), needle, seg=16)
    # Earth and the Moon with eyes
    pal = S.add(empty()); earth(2.0, pal, seg=96, tilt=(1.15, 0, 1.75)); ge = [eye(pal, (s * .62, -1.62, .55), .46, mat((.16, .42, .16), .7)) for s in (-1, 1)]; gm = empty(pal, (0, -1.93, -.35)); ball(.34, mat((.12, .02, .03), .5), gm, scale=(1, .30, 1), seg=20)
    mo = S.add(empty()); moon(1.0, mo, seg=110); me = [eye(mo, (s * .34, -.84, .22), .24, mat((.55, .55, .54), .9)) for s in (-1, 1)]; mm = empty(mo, (0, -.98, -.28)); ball(.16, mat((.12, .02, .03), .5), mm, scale=(1, .30, 1), seg=16)
    # true scale: 1 unit = 1e-10 m. A molecule 3.65 units wide and next to it the distance Earth moves
    mv = V["moved"] / 1e-10; rad = V["molecule"] / 1e-10 / 2; mol = S.add(empty()); bl = mat((.40, .13, .80), .25)
    for s in (-1, 1): ball(rad * .72, bl, mol, (s * rad * .28, 0, 0), seg=72)
    crowd_mol = S.add(empty())
    for loc, c in (((4.6, 7, 4.2), (.95, .25, .15)), ((-5.2, 9, 5.5), (.10, .45, .95)), ((-4.6, 6, -4.8), (.95, .25, .15)), ((4.8, 10, -5.6), (.10, .45, .95)), ((0, 12, 9), (.95, .25, .15))):
        for s in (-1, 1): ball(rad * .72, mat(c, .25), crowd_mol, (loc[0] + s * rad * .28, loc[1], loc[2] + s * .3), seg=32)
    BAR = V3(0, -rad * .72 - mv * 1.2, 0); bar = S.add(empty()); rd, wh = mat("red", .4, emit=1.2), mat("white", .4, emit=.9); box((mv * .25, mv * .25, mv), rd, bar)
    for s in (-1, 1): box((mv * 1.1, mv * .25, mv * .12), wh, bar, (0, 0, s * mv * .56))
    rings = [S.add(mesh_ob(torus(1, .02), wh)) for _ in range(4)]

    top = V3(0, 0, RP)
    def planet(h, squat, arms, lean=0.0):
        S.show(world); S.show(puffs); crowd([(v * (RP + h * (1 + .12 * r)), v, tw, s, arms and k % 7 != 0, 1 - .28 * squat) for k, (v, tw, s, r) in enumerate(ball_people)])
    def air(t):
        """Everybody hangs in the air over the small planet. t = 0 is the first frame of the video and the end of the last shot."""
        dusk(); planet(1.15 + .25 * t - .10 * t * t, 0, True)
        for k, (a, x, y, z, sc) in enumerate(((five[0], -.72, -5.0, 9.05, 1.15), (five[1], .58, -5.3, 9.75, 1.15), (five[2], -.25, -4.4, 10.35, 1.10), (dave, .34, -5.9, 8.72, 1.0))): S.show(a, (x + .03 * t * (1 if x > 0 else -1), y, z + .22 * t - .05 * t * t + .05 * osc(t, .6, k * .3)), (.18 * osc(t, .5, k * .2), .30 * osc(t, .35, k * .31), .3 * osc(t, .3, k * .4)), sc); pose(a, L=(.5 * osc(t, 1.6, k * .3), 2.2 + .4 * osc(t, 1.5, k * .2), 0), R=(.5 * osc(t, 1.6, k * .3 + .5), 2.2 + .4 * osc(t, 1.4, k * .4), 0), legs=(.7 * osc(t, 1.3, k * .2), -.7 * osc(t, 1.3, k * .2)), head=(0, 0, .2 * osc(t, .7, k * .3))); face(a, look=(.4 * osc(t, .8, k * .2), -.2), wide=1.2, brow=1, mouth=(1.3, .9 + .3 * osc(t, 2, k * .3)), blink=blinks(t + k * .37, 1.6))
        return V3(.55 - .35 * t, -8.6 + .25 * t, 9.55 + .10 * t), V3(.05, -1.0, 9.45), 25., .10 * osc(t, .22)

    @S.view("air")
    def _(s, u, d): return air(s)

    @S.view("dave")
    def _(s, u, d):  # close on the one with the loose shoe, the planet under his feet
        t = s + .8; air(t); p = V3(.34 + .03 * t, -5.9, 8.72 + .22 * t - .05 * t * t + .05 * osc(t, .6, .9)); face(dave, look=(.1, -.7 + 1.0 * u), wide=1.35, small=.7, brow=1, mouth=(1.2, .8 + .3 * osc(s, 3)))
        return p + V3(.75 - .5 * u, -1.75 + .35 * u, 1.55), p + V3(0, 0, .66), 34., -.14 + .20 * u

    @S.view("again")
    def _(s, u, d):  # everybody ducks and goes up into the first frame
        x = s - d; c, t, l, r = air(max(x, -.40)); h = max(0, 1 - (max(0, -x) / .42) ** 2); crowdh = 1.15 * h; planet(crowdh, 1 - h, h > .25)
        for a, z in zip((five[0], five[1], five[2], dave), (9.05, 9.75, 10.35, 8.72)): a["root"].location.z = lerp(8.0, a["root"].location.z, h)
        q = 1 - smooth(u, .1, .95); return c.lerp(V3(2.6, -10.8, 10.2), q), t.lerp(V3(0, -1.5, 8.6), q), l, r

    def island(h=0.0, arms=False, sq=1.0, only=None, turn=None, jig=0.0, t=0.0):
        out = []
        for k, (x, y) in enumerate(spots):
            if only is not None and k >= only: break
            hh = h(k) if callable(h) else h; tw = (.4 * math.sin(k * 1.7)) if turn is None else math.atan2(-(turn[0] - x), -(turn[1] - y)); out.append((V3(x, y, hh + jig * abs(osc(t, 2.4, k * .37))), V3(0, 0, 1), tw, .56 * (1 + .1 * math.sin(k * 2.3)), arms, sq))
        crowd(out)

    @S.view("pour")
    def _(s, u, d):  # they rain in, the last ones bounce off the edge
        W.set(*DAY); S.show(isle); S.show(sea); n = len(spots); island(lambda k: max(0, 9 * (k / n - 1.25 * u) * 2.6) if k / n > 1.25 * u else .12 * math.exp(-8 * (1.25 * u - k / n)) * abs(osc(s, 5, k * .1)), only=int(n * min(1, 1.25 * u + .38)), arms=False)
        for k, a in enumerate(five[:3]): x = (s * .9 + k * .33) % 1.0; S.show(a, V3(-3.4 + 3.1 * k + .2 * x, -5.6 - 2.3 * x, .1 + 1.6 * x - 3.2 * x * x), (1.9 * x, .5 * x * (k - 1), .3 * k), .95); pose(a, L=(0, 2.4 + .4 * osc(s, 4), 0), R=(0, 2.4 - .4 * osc(s, 4), 0), legs=(.8 * osc(s, 3), -.8 * osc(s, 3))); face(a, wide=1.3, brow=1, mouth=(1.1, 1.1))
        S.put(drops, [m for k in range(6) for m in burst((-3.2 + 3.1 * (k % 3), -8.0, -.6), s - .35 - .40 * k, 14, 2.6, .12, k, 1.6)]); a = .55 - .5 * u; return V3(9.5 * math.sin(a), -12.5 * math.cos(a) + 1.5 * u, 7.2 - 1.4 * u), V3(0, -.6, .3), 27., .10 - .15 * u

    @S.view("squash")
    def _(s, u, d):  # cheeks against the glass of the lens
        W.set(*DAY); S.show(flat); crowd([(V3(-3 + .42 * (k % 15) + .1 * math.sin(k), .55 + .40 * (k // 15), 0), V3(0, 0, 1), .3 * math.sin(k * 1.3), 1.0, False, 1) for k in range(120)]); push = smooth(s, 0, .5)
        for k, (a, x, y) in enumerate(((five[0], -.30, -.10), (five[1], .30, -.06), (five[2], .0, .22), (five[3], -.58, .26), (five[4], .60, .24))): S.show(a, (x * (1.25 - .25 * push) + .015 * osc(s, 3, k * .2), y, .20 * (k == 2)), (0, .10 * osc(s, .9, k * .3), -x * .35), (1.0 + .12 * push * (k < 2), 1, 1)); pose(a, L=(0, .1, 0), R=(0, .1, 0), head=(0, (.22 if x < 0 else -.22) * push, .15 * osc(s, 1.1, k * .3))); face(a, look=(1.0 * osc(s, .9, k * .23), .3 * (k < 2)), wide=1.0 + .2 * push, brow=.5, tilt=.7, mouth=(.62, .55 + .2 * osc(s, 3, k * .4)), blink=blinks(s + k * .3, 1.2))
        return V3(.12 - .24 * u, -1.72 + .30 * u, .86), V3(0, 0, .78), 28., -.08 + .16 * u

    @S.view("edge")
    def _(s, u, d):  # one step back for the photo
        W.set(*DAY); S.show(isle); S.show(sea); island(jig=.05, t=s); a = five[3]; f = max(0, s - .30); p = V3(-.6, -5.15, 0); S.show(a, p + V3(0, -.35 * min(1, s / .3) - 1.0 * f, .02 + 1.1 * f - 4.9 * f * f), (1.6 * f, 0, .25), 1.0); pose(a, L=(.3, 1.9 + .5 * osc(s, 5), 0), R=(.3, 1.9 - .5 * osc(s, 5), 0), legs=(.6 * osc(s, 4), -.6 * osc(s, 4))); face(a, wide=1.35, small=.65, brow=1, mouth=(1.1, 1.15)); S.put(drops, burst((-.6, -6.3, -.55), s - .66, 26, 3.4, .13, 5, 1.7)); return V3(.9 - .3 * u, -7.9, .95), V3(-.5, -5.0, .42), 31., .08

    @S.view("scale")
    def _(s, u, d):  # the whole state on a kitchen scale
        W.set((.95, .55, .30), (1.0, .82, .55), 0, .9, .45); hit = .22; q = math.exp(-5 * max(0, s - hit)); dz = 2.2 * (1 - s / hit) if s < hit else -.55 * (1 - q * math.cos(16 * (s - hit))); S.show(foot, (0, 0, -1.55)); S.show(pan, (0, 0, min(0, dz) - .72)); S.show(isle, (0, 0, dz + .15)); sq = 1 - .30 * q * (s > hit); n = V3(0, 0, 1); crowd([(V3(x, y, dz + .15), n, .4 * math.sin(k * 1.7), .56, s > hit and k % 3 == 0, sq) for k, (x, y) in enumerate(spots)])
        a = -2.3 + 4.75 * min(1, max(0, s - hit) / .5) + .08 * osc(s, 14) * (s > .72); needle.rotation_euler = (0, a, 0); S.show(dial, (0, -2.75, -4.1), (0, 0, 0), 1.15); j = shake(s, hit, .22) + shake(s, .74, .10); S.put(dust, burst((0, -2.8, -2.2), s - .74, 18, 5, .16, 3)); return V3(3.0 - 2.4 * u, -12.6 + 1.3 * u, 2.6 - .5 * u) + j, V3(0, -.5, -1.65) + j, 26., .08 - .12 * u

    def rank(crouch, h=0.0, t=0.0, armsup=False):
        S.show(flat); crowd([(V3(-4.5 + .62 * (k % 15) + .1 * math.sin(k), 1.5 + .55 * (k // 15), h), V3(0, 0, 1), .15 * math.sin(k), .95, armsup, 1 - .3 * crouch) for k in range(105)])
        for k, a in enumerate(five): S.show(a, (-1.5 + .75 * k, .15 * (k % 2), h - .10 * crouch), (0, 0, 0), (1, 1, 1 - .10 * crouch)); pose(a, L=(-.9 * crouch if not armsup else 0, 2.5 * armsup + .3 * crouch, 0), R=(-.9 * crouch if not armsup else 0, 2.5 * armsup + .3 * crouch, 0), legs=(-.55 * crouch, -.55 * crouch), head=(-.05, 0, 0), body=(.45 * crouch, 0, 0)); face(a, look=(0, .1), brow=-.9 * crouch, mouth=(1.0, .15 + .8 * armsup), wide=1 + .2 * armsup, blink=0)

    @S.view("dial")
    def _(s, u, d):  # the dial comes off and flies past the lens, three of them look down after it
        W.set((.95, .55, .30), (1.0, .82, .55), 0, .9, .45); S.show(foot, (0, 0, -1.55)); S.show(pan, (0, 0, -1.27)); S.show(isle, (0, 0, -.40)); n = V3(0, 0, 1); crowd([(V3(x, y, -.40), n, .4 * math.sin(k * 1.7), .56, True, 1) for k, (x, y) in enumerate(spots)]); f = max(0, s - .12)
        S.show(dial, (.2 + .5 * f, -2.75 - 9.5 * f * f - 1.2 * f, -4.1 + 3.4 * f - 5.5 * f * f), (-1.1 * f, 2.0 * f, .5 * f), 1.15); needle.rotation_euler = (0, 2.45 + 9 * s, 0); S.put(dust, burst((.1, -2.9, -3.6), s - .10, 22, 6, .15, 4)); j = shake(s, .10, .16)
        for k, (a, x) in enumerate(((five[0], -1.35), (five[2], .05), (five[1], 1.45))): g = max(0, s - .72) if k == 1 else 0; S.show(a, (x, -5.05 - 1.6 * g, -1.13 + 1.2 * g - 9 * g * g), (.22 + .10 * smooth(s, .2, .5) + 2.4 * g, 0, .10 * osc(s, 1.2, k * .3)), 2.0); pose(a, L=(-.2, 1.2 + .5 * osc(s, 2.6, k * .3), 0), R=(-.2, 1.2 - .5 * osc(s, 2.6, k * .3), 0), head=(.35, 0, 0)); face(a, look=(.1, -.45), wide=1.3, small=.75, brow=1, mouth=(1.1, .8))
        return V3(1.6 - .9 * u, -13.0 + 1.2 * u, -.4) + j, V3(.1, -3.5, -.95) + j, 23., -.08 + .10 * u

    @S.view("squat")
    def _(s, u, d):  # down the line, everybody ducks
        dusk(); rank(smooth(s, .05, .5) + .05 * osc(s, 9) * (s > .5)); return V3(-2.3 + 2.0 * u, -1.35, .62), V3(-.3 + 1.0 * u, .2, .58), 26., .12 - .10 * u

    @S.view("lace")
    def _(s, u, d):  # and Dave
        dusk(); S.show(flat); crowd([(V3(-4.5 + .62 * (k % 15), 1.3 + .55 * (k // 15), 0), V3(0, 0, 1), .1, .95, False, .72) for k in range(75)]); look = smooth(s, .25, .4); S.show(dave, (0, 0, -.12), (0, 0, .15), 1.0); pose(dave, L=(-1.25 + .2 * osc(s, 5), -.1, 0), R=(-1.25 - .2 * osc(s, 5), -.1, 0), legs=(-1.0, .55), head=(.55 - .75 * look, 0, .25 * look), body=(.75, 0, 0)); face(dave, look=(-.3 * look, -.7 + .9 * look), wide=1 + .35 * look, small=1 - .25 * look, brow=.1 + .9 * look, mouth=(.8, .15 + .8 * look)); return V3(-.55 + .15 * u, -1.75 + .2 * u, .42), V3(.02, -.12, .33), 28., -.08

    @S.view("under")
    def _(s, u, d):  # from the grass: a forest of legs goes up and leaves the sky
        dusk(); h = 3.0 * (1 - (1 - min(1, s / .8)) ** 2); S.show(flat); crowd([(V3(-3.2 + .58 * (k % 12) + .1 * math.sin(k * 2), -.9 + .55 * (k // 12), h * (1 + .15 * math.sin(k * 1.9))), V3(0, 0, 1), .3 * math.sin(k), 1.0, True, 1) for k in range(108) if not (k % 12 in (5, 6) and k // 12 < 2)])
        for k, a in enumerate(five): S.show(a, (-1.3 + .65 * k, -.55 + .5 * (k % 2), h * (1.0 + .06 * k)), (0, 0, .2 * (k - 2)), 1.1); pose(a, L=(0, 2.6, 0), R=(0, 2.6, 0), legs=(.5 * osc(s, 2, k * .2), -.5 * osc(s, 2, k * .2))); face(a, wide=1.2, brow=1, mouth=(1.3, 1.1))
        S.put(dust, [m for k in range(9) for m in burst((-1.6 + .4 * k, -.3 + .3 * (k % 3), .03), s, 6, 1.2, .07, k, .8, 3)]); return V3(.1, -2.6, .10), V3(0, .2, .75 + 1.1 * smooth(u, .1, .8)), 22., .12 * (1 - u)

    @S.view("alone")
    def _(s, u, d):  # the whole state, one dog
        W.set(*DAY); S.show(isle); S.show(sea); S.show(pet, (-.3, -1.2, 0), (0, 0, .9 + .25 * osc(s, .5)), 1.5); dog_do(pet, s, look=(0, .9), wide=1.2, mouth=.2, ears=.6 * smooth(s, .4, .6), head=(.42 * smooth(s, .5, .7) - .42 * smooth(s, 1.0, 1.15), -.25, 0)); island(lambda k: 3.6 + .5 * math.sin(k) + 1.2 * u, True); return V3(-1.6 + .5 * u, -4.4 + .5 * u, .95 - .1 * u), V3(-.2, -.6, 1.55 - .35 * u), 25., -.08 + .10 * u

    def faces(e, m, look, wide, small, blink, mouth):
        for x in e: set_eye(x, look, blink, wide, small)
        m.scale = (mouth[0], 1, mouth[1])

    @S.view("flyaway")
    def _(s, u, d):  # the wrong guess, played out: Earth shoots past the Moon at the camera
        W.set((.004, .006, .03), (.05, .03, .16), 1.0, .8, .5, amb=(.45, .45, .62)); q = smooth(u, .10, 1.0) ** 1.6; p = V3(-1.2, 15, -1.6).lerp(V3(1.9, -4.6, 1.5), q); S.show(pal, p, (.35 * osc(s, 1.1), 2.2 * q - .3, .25 * osc(s, 1.3))); faces(ge, gm, (.3 * osc(s, 2.5), .3), 1.30, .6, 0, (1.0, .9 + .35 * osc(s, 5))); S.show(mo, (-1.55, 1.8, 1.3), (0, .1 * osc(s, .8), -.25 + .9 * q), 1.1); faces(me, mm, (lerp(.6, 1.0, q), -.4 + .8 * q), 1.25, .7, 0, (.8, .5 + .6 * q)); S.put(wind, streaks((0, 4, 0), s, 40, 34, 2.2, 6, 3, (0, -1, 0), 30, .03)); return V3(0, -7.6, .2), V3(0, 0, .15), 26., .18 * u

    @S.view("strain")
    def _(s, u, d):  # it pushes with all it has, then gives up, and the Moon has seen everything
        W.set((.004, .006, .03), (.05, .03, .16), 1.0, .8, .5, amb=(.45, .45, .62)); p = 1 - smooth(u, .55, .68); S.show(pal, (.035 * osc(s, 15) * p, 0, .10 * p - .12 * (1 - p)), (0, .05 * osc(s, 13) * p, .12), (1 + .05 * p, 1, 1 - .06 * p)); faces(ge, gm, (.3, .7 * p - .8 * (1 - p)), 1.25 - .15 * u, .62 + .38 * u, .10 + .32 * (1 - p), (1.35 * p + .7 * (1 - p), .22 + .5 * (1 - p))); S.show(mo, (1.75, 1.2, 2.0), (0, 0, -.5), .7); faces(me, mm, (-.8, -.7), 1.1, .9, .42, (.8, .12)); return V3(-.7 + .5 * u, -5.6 + .4 * u, .1), V3(.32, 0, .15), 29., -.08 + .12 * u

    @S.view("nope")
    def _(s, u, d):  # it has not moved at all
        W.set((.004, .006, .03), (.05, .03, .16), 1.0, .8, .5, amb=(.45, .45, .62)); S.show(pal, (0, 0, -.1), (0, .03 * osc(s, 1), .10 * osc(s, .8))); b = .48; faces(ge, gm, (.7 * osc(s, 1.0), 0), 1.0, 1.0, max(b, blinks(s, .55, .2)), (1.15, .10)); S.show(mo, (2.1 - .2 * u, 3.0, 2.9), (0, 0, -.5), .8); faces(me, mm, (-.8, -.7), 1.1, 1.0, .2, (.6, .2)); return V3(.5 - .5 * u, -7.4 + .7 * u, .3), V3(0, 0, -.05), 27., .03

    def tiny(d_): cam = bpy.context.scene.camera.data; cam.clip_start = d_ * .01
    def gauge(s, look, wide=1.0, mouth=(.6, .15), blink=.38):
        """The molecule, the red bar in front of it and Earth, a cartoon, squinting at how little that is."""
        S.show(pal, BAR + V3(mv * 1.75, -mv * .10, -mv * .55), (0, .06 * osc(s, 1.1), -.30), mv * .52); faces(ge, gm, look, wide, .8, blink, mouth); S.show(mol); S.show(crowd_mol); S.show(bar, BAR); [S.show(o, BAR, (math.pi / 2, 0, 0), mv * 4.5 * 9 ** (k + 1) / 3) for k, o in enumerate(rings)]

    @S.view("molecule")
    def _(s, u, d):  # true scale: dive from one molecule to the red bar in front of it
        W.set((.03, .05, .16), (.10, .22, .50), 0, 1.0); gauge(s, (-.8, .2)); mol.rotation_euler = (0, .10 * osc(s, .5), 0); crowd_mol.location = (.6 * osc(s, .3), 0, .5 * osc(s, .4)); q = smooth(u, .30, 1.0); k = math.exp(lerp(math.log(13.5), math.log(mv * 30), q)); tiny(k); return BAR + V3(k * .30, -k, k * .12), BAR + V3(0, 0, k * .02), 32., .5 * q

    @S.view("bar")
    def _(s, u, d):
        W.set((.03, .05, .16), (.10, .22, .50), 0, 1.0); see = smooth(u, .45, .6); gauge(s, (lerp(-.95, -.1, see), .1), 1 + .35 * see, (lerp(.6, 1.0, see), lerp(.15, .8, see)), .40 * (1 - see)); bar.location = BAR + V3(0, 0, mv * .10 * osc(s, 9) * math.exp(-3 * s)); k = mv * lerp(12, 5.4, smooth(u, 0, .7)); tiny(k); return BAR + V3(-k * .22, -k, k * .16), BAR + V3(mv * 1.10, 0, -mv * .22), 36., -.30 + .22 * smooth(u, 0, .7)

    @S.view("fall")
    def _(s, u, d):  # eight billion pairs of shoes, straight down on the lens
        dusk(); h = max(0, 5.2 * (1 - (s / max(.3, d - .08)) ** 2)); S.show(flat); crowd([(V3(-3.2 + .58 * (k % 12) + .1 * math.sin(k * 2), -2.0 + .55 * (k // 12), h * (1 + .10 * math.sin(k * 1.9))), V3(0, 0, 1), .3 * math.sin(k), 1.0, True, 1) for k in range(132) if not (k % 12 in (5, 6) and 1 < k // 12 < 4)])
        for k, a in enumerate(five): S.show(a, (-1.2 + .60 * k, -.55 + .5 * (k % 2), h * (1.0 + .05 * k)), (0, 0, .2 * (k - 2)), 1.1); pose(a, L=(.4 * osc(s, 4, k * .2), 2.4, 0), R=(.4 * osc(s, 4, k * .3), 2.4, 0), legs=(.7 * osc(s, 3, k * .2), -.7 * osc(s, 3, k * .2)), head=(.5, 0, 0)); face(a, look=(0, -.9), wide=1.35, small=.65, brow=1, mouth=(1.1, 1.2))
        S.show(pet, (.55, -1.15, 0), (0, 0, .7), .85); dog_do(pet, s, look=(0, 1.0), wide=1.4, mouth=1.0, ears=1.0, head=(0, -.45, 0)); return V3(.05, -2.45, .14), V3(.05, .25, 1.75 - .55 * smooth(u, .3, 1)), 21., -.12 * (1 - u)

    @S.view("boom")
    def _(s, u, d):  # the state takes the hit, the dog takes off
        W.set(*DAY); hit = .10; f = max(0, s - hit); dip = -.55 * math.exp(-4 * f) * math.cos(13 * f) * (f > 0); S.show(sea); S.show(isle, (0, 0, dip)); h = 2.0 * (1 - (s / hit) ** 2) if s < hit else 0; crowd([(V3(x, y, dip + h + (.45 * abs(osc(f, 1.6, k * .13)) * math.exp(-1.5 * f) if f else 0)), V3(0, 0, 1), .4 * math.sin(k * 1.7), .56, k % 2 == 0, 1 - .4 * math.exp(-6 * f) * (f > 0)) for k, (x, y) in enumerate(spots)]); R_ = 1 + 17 * f; S.show(ring, (0, 0, -.55), (0, 0, 0), (R_, R_, 6 * math.exp(-f)))
        S.put(dust, [m for k in range(12) for m in burst((5.2 * math.cos(k * .524), 6.0 * math.sin(k * .524), 0), f if f else -1, 12, 4.2, .34, k, .9, 4)]); S.show(pet, V3(.6 + 1.1 * f, -3.6 - 2.6 * f, .3 + 7.4 * f - 2.0 * f * f), (0, 5 * f, .9 + 2 * f), 2.0); dog_do(pet, s, wide=1.5, mouth=1.0, legs=1.0, ears=1.3); j = shake(s, hit, .55, fade=3.5); return V3(1.5 - 1.5 * u, -15.5 + 1.0 * u, 3.6 + .6 * u) + j, V3(.1, -.5, 1.3 + 1.0 * u) + j, 26., .10 * osc(s, 1.2)

    @S.view("back")
    def _(s, u, d):  # Earth settles, a dog floats by
        W.set((.004, .006, .03), (.05, .03, .16), 1.0, .8, .5, amb=(.45, .45, .62)); w = math.exp(-2.6 * s); S.show(pal, (.55 * w * osc(s, 3), 0, -.2 + .5 * w * osc(s, 3.7)), (0, .30 * w * osc(s, 3), .15 * osc(s, .8))); faces(ge, gm, (osc(s, 2.2) * (.4 + .6 * w), osc(s, 2.2, .25) * w), 1.15, .75, blinks(s, .9, .3), (.7, .35 + .4 * w)); S.show(pet, V3(-2.0 + 2.6 * s, -3.4, 1.05 + .25 * osc(s, .5)), (0, 1.0 * s, .3), 1.05); dog_do(pet, s, look=(-.4, 0), wide=1.35, legs=.7, mouth=.8, ears=1.0); S.show(mo, (2.2, 3, 3.0), (0, 0, -.5), .8); faces(me, mm, (-.6, -.6), 1.25, .8, 0, (.7, .7)); return V3(-.4 + .5 * u, -7.8, .45), V3(0, 0, .10), 27., .05

    @S.view("late")
    def _(s, u, d):  # everybody stares, he is the only one in the air
        dusk(); S.show(flat); c = V3(0, 0, 0); f = (s - .05) / (d * .80); h = 1.15 * max(0, 1 - (2 * f - 1) ** 2) if 0 < f < 1 else 0; ring_ = [(1.9 + .55 * r, a) for r in range(6) for a in range(14 + 4 * r)]; crowd([(V3(q * math.cos(a_ := math.tau * a / (14 + 4 * round((q - 1.9) / .55)) + q), q * math.sin(a_), 0), V3(0, 0, 1), math.atan2(math.cos(a_), math.sin(a_)), .95, False, 1) for q, a in ring_ if math.sin(math.tau * a / (14 + 4 * round((q - 1.9) / .55)) + q) > -.55])
        for k, a in enumerate(five[:4]): x = (-1.05, 1.05, -.62, .66)[k]; S.show(a, (x, (.35, .35, 1.0, 1.0)[k], 0), (0, 0, (.75 if x < 0 else -.75)), 1.0); pose(a, L=(-.1, .1, 0), R=(-.1, .1, 0), head=(-.35 * h, 0, 0)); face(a, look=((.6 if x < 0 else -.6), .8 * h), blink=.45, brow=-.8, mouth=(.9, .10))
        see = smooth(s, .40, .55); S.show(dave, (0, -.15, h), (.06 * osc(s, 2), 0, 0), 1.05); pose(dave, L=(0, 2.5 - 1.3 * see, 0), R=(0, 2.5 - 1.3 * see, 0), legs=(-.6 * (h > .1), .5 * (h > .1)), head=(0, 0, .45 * osc(s, 1.2) * see)); face(dave, look=(.9 * osc(s, 1.2) * see, 0), wide=1.1 + .3 * see, small=1 - .35 * see, brow=1, tilt=.9 * see, mouth=(1.45 - .75 * see, .9 - .65 * see)); return V3(.5 - .6 * u, -2.9 + .4 * u, .85 + .45 * h), V3(0, .1, .78 + .62 * h), 28., .06 - .10 * u

    return S.start()


SCENES = {"cow": scene_cow, "stairs": scene_stairs, "jump": scene_jump}
