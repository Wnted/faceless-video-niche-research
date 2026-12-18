# Winners (daily money loop)

## 2026-12-18 (run 1)
Data: `state/winners/2026-12-18.json` (src/winners.py: 22 Shorts searches + 4 long-form, last 7 days, ~2,650 quota units).
Outlier = views far above the channel's subscriber count (small channels, so the format works, not fame).
Captions: 0/20, YouTube bot-checks GitHub runner IPs; studied titles, durations, descriptions instead. TikTok Creative Center: see raw file (fail soft).
Most raw "motivation", "history", "animals" outliers are Hindi/Telugu (RPM ~5% of EN): ignored for decisions.

### Winning patterns (with numbers)
1. **"What if you..." physical scenario** (highest median of all 22 niches: 1.37M/7 d). Small channels: "What If You Dug a Hole Through the Entire Earth?" 1.27M on 2k subs (30 s); "What If You Drove a Car to the Moon?" 753k on 9.6k subs; "What If Countries Fought With National Animals?" 1.96M on 14.8k. Same in PT: "Você acorda no Titanic com uma mochila de 2026" 810k on 2.7k subs; "Uma baleia te engoliu. Dá pra sair vivo?" 498k on 4.1k subs. -> second-person scenario + real science answer.
2. **One curiosity question about one concrete thing** (the "why" title): "Why Pipe Fitters Fill Pipes With Sand" 6.8M; "Why Do Your Fingers Go Wrinkly in the Bath?" 406k; "Do Broken Bones Really Grow Back Stronger?" 62k on 946 subs; DE "Warum Schienen auf Schotter liegen!" 38k on 201 subs; JA "猫の爪、なぜ部屋に落ちてる？" 232k on 206 subs; ES "¿Dónde cae una bala disparada al aire?" 303k. -> keeps our everyday-objects idea but the title is a question, the hook is the answer.
3. **Relatable psychology "why do people..." + counterintuitive answer**, 40-65 s: "Why do men only say don't cry when they try to comfort you?" 594k on 1.4k subs; "Do bad grades mean you are dumb? Psychology proves the opposite" 188k on 1.4k subs. Psychology EN = top RPM.
4. **Stoic anecdote beats quote card ~10x**: "He Burned the Traitors' Names Unread | Anecdotes from Marcus Aurelius" 324k on 7.8k subs (135 s); quote-card stoic Shorts 13-54k. Motivation EN market is mostly Indian exam motivation (low RPM).
5. **Quiz: "one is wrong, only 1% find all 3"** 149k x2 on 2.5k subs (20 s, 4.7 uploads/day); "Can You Guess The Opposite Of These 10 Words?" 271k on 2k subs; Bible quiz 1.64M on 4.4k subs (78 s). Our fake-flag format is on-trend.
6. **History mini-story with an open question**, 100-170 s: "Only one Greek city refused to follow Alexander. What happened to it?" 1.07M on 2.2k subs; "Napoleon Deleted 300 German States" 526k on 3.2k. Watch (neighbour niche, longer Shorts).
7. **Long-form psychology "Carl Jung explained"**, 24-44 min: 50-66k views on channels with 217-801 subs. Tiny channels earning real watch hours at psychology RPM. Watch (run 1 of 2).
8. **Short text reflections ES/PT** (6 s "Como decía mi abuelo", "Não esqueça disso") 100-570k on 5-30k subs. Short and loopable.

Lengths that win: facts 25-45 s, psychology 40-65 s, what-if 20-70 s, quiz 20 s (single) / 70-100 s (10 Q), history 100-170 s.
Endings: loop back to the object/scenario of the hook (descriptions + durations suggest single-idea, no outro).

### Compare with our numbers
9 uploads total (7 quiz since 2026-12-16, 2 facts since 2026-12-17); no views stored yet, no state/hits.json. Nothing to judge; the hit rule (3x median of last 20) starts at 8 ripe uploads per channel.

### What we change (data/winning_patterns.json, enforced by check_scripts.py)
- facts: new scripts use `why_question` or `what_if` (plus `hidden_story`); title = a question, hook = the answer. Avoid "you didn't know"/"facts that sound fake" titles.
- facts_psych: `why_people` / `myth_flip` relatable-behaviour scripts, 40-60 s.
- facts_pt: `voce_scenario` ("Você ... Dá pra sair vivo?") first; facts_ja: `naze` one-thing questions.
- motivation*: prefer `story` (true episode from a Stoic's life, public-domain sources), 2 of every 4 scripts.
- Every new script sets a `pattern` field so we can later measure which pattern wins on our channels.

### Stop
- Mixed "N random facts" lists on facts EN. Quote-card-only stoic Shorts as the main motivation format. Anything "dark psychology"/manipulation (brand + advertiser risk).

### Candidates (launch only if they win 2 runs in a row at >= 2x expected money)
- Long-form psychology explained (EN) — run 1/2.
- History story Shorts 90-150 s (EN) — run 1/2.
- German facts (`warum` questions, 60-200-sub channels getting 38-71k) — already in backlog.
