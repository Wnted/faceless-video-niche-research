# Winners (weekly write-up)

## 2026-12-29
Data: state/winners_digest.md (23-29 Dec, English, channels under 20k subs) + the ordinary-upload cohort in state/winners/2026-12-23.json. Lists = most viewed results (ceilings). Nothing downloaded (0/27, no transcripts): thumbnails + titles only.
- **New since 22 Dec, biggest money signal: map Shorts are the only facts topic where an ordinary upload gets views.** Cohort median 11,585 (p75 54,093, n=34, every one over 1k, top titles on topic) against space 250 (p75 998, n=35). Our maps 1,072/1,067 (n=2) vs our space median ~876 (n=8). The facts queue is 97 space and 6 maps. The keep rule (10 map posts, at least 1.5x space) stays; what's blocking it is the 6 map stories still waiting for visual scores. Two of the cohort's top 4 maps are 16 s "true size" comparisons.
- **Quiz needs a different idea:** 29 uploads, 0 hits (hits.json, 27 ripe). Every format sits at ~1k: flags 1,134 (n=8), emoji 1,079 (n=5), worksheet 966 (n=6), listfill 813 (n=3), trivia 492 (n=5). The emoji/flag cohort median is 1,233 (n=10, but 25 of 50 were off-topic and the top 2 are hashtag-only). That's ordinary, so it's not a format problem.
- **Quiz change: "rules you use every day" topic quizzes.** quizZWizZ (7.6k subs, 138 uploads) had 7 Shorts over 100k in 10 days (median 226k, 71-83 s). All use one frame, "{Topic} Quiz: How Well Do You Know {X}?", on driving rules, mental math, family words, saying hello in 7 languages, NFL rules, Bible and general knowledge. Same length and layout as our worksheet; the topic is what differs. Added as quiz pattern `rules_quiz`.
- **Quiz, also untested:** Soul Signals' "intuition test, comment your results" (62 s, numbered parts) has 3 videos, 340k-2.1M (one channel = n=1). Our `participation` pattern has no renderer yet.
- **Holds:** body "how does your body X" (21.1M on 19.9k, body list median 106k, n=26), big what-if premises, label pills, small captions, bright literal renders, words_portrait long-form thumbs. Bible: 2nd channel (quizZWizZ 2.3M), but ours got 661-1,172 (n=3).
- **Facts, ours:** maps 1,070 (n=2), body 972 (n=3), space 876 (n=8), everyday objects 460 (n=5). The only hit (1,990) is a space list. Keep everyday objects parked.
- **History = ancient engineering:** Wild Clippings (7.2k subs), 4 Roman/ancient Shorts, median 3.8M. That's one channel, so n=1. One photoreal 3D object, small lowercase captions. This fits `fix_chain` ("how Romans welded water pipes"), so I added it as a fix_chain topic.
- **Stop:** nothing new to stop. Generic "facts" titles stay banned: the "facts" list has the lowest median of the factual searches, 52k (n=14).
- **Long-form:** no change. Ordinary uploads: sleep/space median 42 (n=44), quiz long 47 (n=27). Our 17 views on 6 facts long-forms and 70 on 4 quiz long-forms are normal, not broken. The facts-long winners (Netherlands travel 606k, movie facts 419k) are off our topics.
- **Fixed:** two Hindi/Hinglish videos (ranked #3 and #4 by money_score) got through the English filter. I extended `winners._HINGLISH` (nhi, sirf, hota, ladki, jayakishori...; left out "mein" because it's German too).
- **Pivot verdict: no new channel.** 9 niche flags at 2x, but every one is measured against our "facts" list, which is the weakest. The motivation flag is Hindi-polluted, and the what-if #1 is a stick-figure parable. Animals (785k, n=22, 21 channels) and ancient engineering are parked in docs/backlog.md as facts tests.
- **Don't know:** why every quiz format stops at ~1k (distribution test or topic?), whether "true size" maps at 16 s pass check_scripts (93-word minimum), and what anything earns per 1k for us (no YPP).

### Watched today (thumbnail only; f01+ frames and transcripts missing)
- zCFZ7-oi-Us 21.1M/19.9k body: two-line question title at the top (white + huge yellow word, heavy outline), white arrow to a cut fingertip, bright cyan background. One literal macro object.
- WH3ogPbPT4E 11.8M/7.8k "what if": flat 2D stick figures in grey, one red phone is the only colour, only a SUBSCRIBE pill. A moral parable (#motivation), not science.
- nC2SpH5RykY 5.0M/7.2k history: photoreal 3D bronze pipe on a wood slab, small lowercase white caption low-centre, no title text.
- HtYm6eiij-0 3.2M/5.4k space: meme edit, white top band with red + black caps, 3D sun bowl filled with Jupiters (size shown as an object).
- BD1OX3cnqg0 3.1M/4.2k space: clean 3D ISS/Soyuz with an air jet from a hole, 2-3-word condensed white caps at ~75 % height.
- DpqFtrCFZMw 2.5M/6.2k maps: satellite map, glowing red country outline with a cartoon face, name label with "US" in yellow. Our map engine can do this minus the face.
- 3rU6CD3a8bw 419k/884 long (movie facts): portrait left, yellow-framed inset with red arrow, giant yellow quote line. Same as our words_portrait arm.
- zQYUs52c2q4 606k/4.6k long (travel): sexualised street photo + "I CAN'T BELIEVE!" label. Clickbait; we won't use it.
- Skipped: ByHb9Mr5Cic (Hindi news card), Piw67oWH4RI (Hinglish), both filter leaks. Overall: 6 of 8 show one literal object/scene, bright renders; none shows a hook card.

### Strategy claims (titles only, no transcripts; claims, not facts)
- Q6p-c0qISW4: "1 MILLION Views… But YouTube Paid Me Just $8.29" = $0.008 per 1k Shorts views (unverified, audience country unknown). 3RzFqIZNV0Y: an "8-step roadmap" with free AI tools, no numbers.

## 2026-12-22
Full report with n and caveats: research/report-2026-12-22.md. Data: 18-22 Dec, titles and counts only, nothing watched. Lists are the most viewed results: ceilings, not what we should expect.
- **Pivot rule: cannot be judged yet, no new channel.** The 7 niches at 2x quiz are mostly skits, music clips and Indian-language videos. Judge again from 28 Dec on the cleaned lists in state/winners_digest.md.
- **Money:** long-form hours first (space sleep, one 20-25 min space explainer, one rebuilt quiz). Shorts are for reach and testing topics, they pay cents.
- **Facts Shorts:** big what-if premises first (small-channel median 1.26M, n=15, but 113k-1.30M, median 331k, for space, body and the physical Earth, n=6), then space, body and maps. No new everyday-object scripts (2k, n=46; the search wording is part of that) and no "facts you didn't know" lists. Two or three dated sky Shorts for January, dates checked with NASA.
- **Quiz Shorts:** no trivia slides (about half the views of our other formats, n=5 against 12). Test unscramble-the-country, Bible with a named theme, and guess the country from clues (untested idea, no direct evidence), 8 of each. Do not rank emoji against flags yet.
- **Corrections to the entries below:** Bible at 2.0M is one outlier (the other three got 289k-386k). "Only 1%" titles show no benefit (n=2) and are untrue, so stop using them. The "big caption", posting-time and thumbnail patterns come from winners only, so they are ideas, not proof.
- **Not known:** what a normal upload gets, why our long-forms get 0-15 views, whether one-hour sleep videos work.

## 2026-12-19
Data: state/winners/2026-12-19.json (2,852 quota units, 22 Shorts niches + 4 long-form niches). **Nothing downloaded and 0/20 captions** (yt-dlp blocked on the runner), TikTok blocked, so this is titles + thumbnails only. 12 of the 20 outliers were Hindi/Indian videos tagged "en" by the API. Fixed: `winners.guess_lang` marks Indic script / Hinglish words as `hi` and `outliers()` drops them (never Hindi).

### Top patterns today (numbers = views on channel subs)
1. **What If You ... (physical scenario) is the biggest EN Shorts genre this week.** "What If You Built a Deer That Hunts Humans" 6.9M/71k (92 s), "...Lizard That Breathes Blue Fire" 5.2M/45k (71 s), dig a hole through Earth 1.3M/2.1k (30 s), cookie eats speaker magnets 0.94M/776 (33 s), Pangaea comes back 0.43M/813 (33 s). Thumbs: one big literal object in the centre, a depth/number label with an arrow ("22 MI"), or a boxed persistent top title. **Change:** 10 `what_if` facts scripts (216-225, body/everyday science, one label per line); check_scripts lets `what_if` run 3-7 lines / 60-150 words.
2. **Bible quiz on paper: 2.0M on 5k subs (78 s)**, quiz niche #1 for two days (1.6M yesterday). One sheet, pen ticks answers. **Change:** listfill bank `bible answers` (34 textbook questions, 12/10/12 easy/medium/hard) so the bandit can draw it.
3. **Dated sky events:** "The Moon Will Break 3 Records This Christmas Eve" 1.8M/4.2k (78 s, "RECORD 1" red label pill above the moon, one-word captions), meteor peak date 2.3M/3.1k. Timely, so only worth it if a script goes out within 2-3 days of writing; our queue is 14 days deep, so not now.
4. **Label pills confirmed again:** moon "RECORD 1", dig-hole "22 MI", list "1." badge in the top right corner (10 weird things 4.1M/22k). Labels already in the facts writer (`label`).
5. **Long-form thumbnails (confirmed):** Jung "IT RETURNS TO THEM" (75k on 535 subs, 33 min) = 2-4 huge words, second line red, portrait on the right, inset scene box; "Forget Stoicism. Try Rocky." 412k on 52k = split face (statue | boxer), no text. Matches the `thumb_style` words_portrait arm.

### Our numbers
quiz: 7 Shorts, 3,567 views (emoji 1,028 and flags 914/785 beat trivia 482/358). facts: 2 Shorts, 1,829. hits.json has not judged anything yet (0 ripe). Too early to stop a format; emoji/flags lead.

### Stop / keep
- Keep fix_chain (15 queued) and add what_if; no new "random facts" / "you didn't know" titles (avoid list).
- Strategy videos today were income-bait ("$1,000/day", "10 days usa shorts challenge"): no numbers worth keeping.

## 2026-12-18 watched pass (frames + transcripts)
Watched on Jacob's PC (yt-dlp <=480p, ffmpeg frames 4 fps first 3 s + every 2 s + last frame, faster-whisper base, scene cuts >0.3). Patterns only, no one's script, title or footage copied.
- **YouTube Shorts: 25** (20 from `state/winners/2026-12-18.json` picked by views x RPM x views/subs, 1 failed with 403; + 5 recent from the biggest faceless competitors: Zack D. Films x2, Amazing Mind Facts, Psychology Insight, Daily Stoic). Four "EN" picks turned out to have Hindi/Urdu audio (name psychology, Marcus chaos, mango pickle, helmets): used for visuals only.
- **Long-form: 4 first-75-s + full transcript of 2** (Carl Jung explained 66k on 495 subs, Jung "Rubedo" 57k on 801 subs, Every Type of Jacket Explained 1.9M, psychology "intimidating" 51k on 217 subs) + **9 long-form thumbnails**.
- **TikTok: 6.** Discovery is blocked: yt-dlp tag/discover pages fail ("No working app info"), Creative Center blocked (also in the json). Took the top videos of reachable niche accounts (facts, psychology, philosophy text), so these are evergreen winners, not today's trend.
- **Strategy videos: 5 transcripts** (vidIQ Shorts pay, vidIQ fastest-growing faceless, Shorts vs long-form, two automation channels). Only claims with numbers kept.

### Top money findings (ranked by expected money for us)
1. **Second-person "scene" psychology at 7-8 min = long-form RPM with Shorts-level effort.** Amazing Mind Facts: 638k on 6.3k subs (100x subs), 449 s, ONE blurred still background, a rounded dark text box with the sentence, calm voice 2.4 words/s, title is a state the viewer is in ("When someone is on your mind all the time"). Psychology Insight: 190k on 43k, 408 s, 2D cartoon, "It's 12:47 am and you're wide awake" opener, karaoke yellow word. Jung long-forms (33-44 min) open the same way ("There is a strange thing that happens when someone hurts you deeply", "You are not here by accident") with 0-1 cuts/10 s over one archival portrait. Cheapest high-RPM format we saw. For live channels: run it on **facts** long-form as "What your brain does when ..." (body/brain explained) before any facts_psych launch (MAXED-OUT rule).
2. **"Fix chain" Shorts (problem, so, but, so) are the biggest EN/DE/JA winners.** Pipe fitters 6.8M (47 s, 3.3 w/s, 3.4 cuts/10 s), Zack D seal-gut parka 4.8M (26 s), deer "what if you built" 6.1M (91 s), DE speed camera 71k on 123 subs (60 s), JA dome stadium 427k (81 s). First sentence is an instruction or condition that shows the problem ("Bend an empty steel pipe and it caves in"; "Stell einen Blitzer an die Straße ..."). Every next line = one fix and the new problem it makes. Ends on the finished object (loop). New facts pattern `fix_chain`.
3. **Captions are small, not shouty.** 7 of 10 EN/DE fact winners use 2-4 word sentence-case white captions with a thin outline at 68-78 % height; only 3 use one big word. None use our 92 px UPPERCASE with heavy stroke. Biggest visual gap to test.
4. **Long-form RPM math (strategy transcripts):** vidIQ's own 160 Shorts averaged **$0.13 per 1k** (range $0.05-0.75; same channel's Shorts differ 4-6x by topic, money/business topics pay most); 10M Shorts views paid $1,105; a 4.5M Short paid $158. A faceless long-form channel: 594k views = $2,800 (~$4.70 per 1k, ~36x Shorts) and kept earning with no uploads for a month. Watch hours: 4,000 h needs 24k full views of a 10-min video but 2k of a 2-h one; a 700k-sub channel posts 2.5-h videos. Format consistency beats ideas: a 30-video channel with one fixed format makes ~$9k/month.
5. **Comment-question endings drive the long Shorts.** Sparta story (1.07M on 2.2k) ends "brave to say no, or foolish to fight alone?" with BRAVE / FOOLISH pills on screen; men-comfort psych (594k on 1.4k) ends "are you like this too?"; quiz winners end "comment your score". Short facts (<45 s) instead loop back to the object (pipe, fingers, cat claw, seal parka).

### New per-channel notes (not in run 1)
- **facts:** fix_chain scripts can run 45-90 s (longer = more ad slots, still held by the chain). Label chips beat plain captions for numbers ("35 MPH" vs "27 MPH", "PIG TEETH", "NERVES"): 5 of 18 Shorts.
- **quiz:** two 1.6M/275k quizzes put the whole quiz on ONE screen (Bible: 7 questions on paper, pen ticks answers, stopwatch; opposites: 10 blank numbered slots fill in green, "Number eight is the real test" hook). Flags (149k x2 on 2.5k): permanent top header "ONE FLAG IS WRONG" + difficulty pill + shrinking time bar + "That's Romania's flag!" reveal + LIKE & SUBSCRIBE end card.
- **motivation (stoic):** the 324k anecdote keeps the title in serif caps at the top for the whole video, oil-painting AI stills, 2.2 w/s, and ends on a 3-line serif moral card over a dark frame. Persistent top label also on "Stoic Emperor" and "Luckyless Letter".
- **facts_de:** both DE winners are animated (low-poly 3D town, AI cat stills), 1-2 word sentence-case captions, fix-chain story or numbered list ("Erstens ... Sechstens").
- **facts_ja:** two-line black text on a white top band with the key word in red, one AI still per sentence, structure "X is not Y. Then what is it?" (reveal).
- **TikTok:** biggest reachable facts TikToks are participation tests ("I doubt you will pass this lung capacity test", 11.3M, breathing circle timer) and listy "random facts" (8.3M); philosophy text (653k) uses one serif word at a time over anime stills in a rounded card. Participation test = candidate quiz/TikTok format.
- **Posting:** outlier Shorts come from channels posting 0.48/day vs 0.50/day for the rest: frequency is not the driver. 54 % of the 112 EN/DE/JA/FR outliers were published 11-18 UTC; our crons fire 3-6 h late, so facts posts land at ~06-07 and ~20 UTC and quiz posts at ~15 and ~02 UTC: only the 11:07 quiz run lands inside that window (checked 2026-12-23).

### Production aspects: winners vs us (counts = videos watched with that trait)
| Aspect | Top performers do | We do now | Change (A/B arm) |
|---|---|---|---|
| Caption style | 2-4 words, sentence case, white, thin black outline or shadow, 68-78 % height (7/10 EN/DE facts); 1 big word centre (3/10); karaoke yellow box or yellow word in psych long-form (2/2) | facts.py caption_png: 3 words, UPPERCASE, Black 92 px, stroke 9, highlight colour, 55-65 % height | `cap_size`: big (now) vs small (58 px sentence case, stroke 4 + shadow, no colour highlight, y 0.72 H) |
| Hook card / on-screen text | No separate hook card in 11/16 Shorts (spoken line + caption + visual do it); persistent top title/series label all video in 5/16 (stoic, quiz x3, psych letters) | hook_png 88-104 px UPPERCASE for first ~2.5 s, then nothing on top | `title_bar`: hook_card (now) vs none vs persistent (title in 2 lines, 56 px, top 8-15 %, whole video) |
| Labels / callouts | Pill or chip naming the thing or number on 5/18 | none (FACT badge only in long-form) | `labels`: off vs on (script line `label`, <=3 words, pill at 0.30 H during the line) |
| Colour grade | Bright, saturated AI/3D/cartoon in 12/18; never darkened | eq brightness -0.06 sat 1.15 on stock (motivation -0.12) | `grade`: dark (now) vs bright (brightness +0.02 sat 1.2) for facts; keep dark for stoic |
| Visual type | AI/3D renders 8, 2D cartoon/map 4, real process footage 2, stock 0 of 18 | Pexels/Pixabay stock clips | Gap, no cheap fix yet: keep stock, pick literal process clips (fix_chain lines name the exact action) |
| Cuts per 10 s, motion | Facts 1.8-3.4, DE 1.6-5.9; psych/stoic 0.2-1 (one image per sentence, slow push-in); long-form 0-1 | cut every 2.4-3.6 s + zoom + whoosh | Keep for facts; long-form psych/scene format: 1 image per 20-60 s |
| Safe zones | Captions 68-78 %, labels/titles 8-15 % top, nothing in right 15 % | captions 55-65 %, hook at y 330 | Covered by `cap_size` small (0.72 H) |
| Voice | AI narrators in nearly all; EN facts 2.9-3.6 w/s; psych/stoic 2.2-2.7 w/s; calm male for Jung | kokoro speed 1.15 facts, 0.95 motivation | Long-form scene format at speed 0.9; Shorts unchanged |
| Music / SFX, loudness | Not measured (whisper only); stoic/psych use soft piano/ambient | quiet pad + whoosh, loudnorm -14 LUFS | No change |
| Length | Facts 26-47 s; fix_chain/what-if 60-91 s; stories 105-135 s; quiz 19 s or 69-77 s; psych scene 7-8 min | facts 25-45 s | Allowed via `pattern` fix_chain (45-90 s) |
| Loop / ending | Object loop 4, comment question 4, moral card 1, subscribe card 2 | loop, no CTA in Shorts | `ending`: loop vs comment_q (2-option question + two pills, last 2 s) |
| Long-form thumbnails | 2-4 huge words in 7/9, one red or yellow word 6/9, a face/portrait 5/9, text = consequence not title 5/9 | thumbs.py frame/split: video frame + bold text + number badge | `thumb_style` add words_portrait |
| Long-form titles / opener | Second-person state or "Signs you've ...", "X explained"; opener = scene the viewer lives, direct address ("pay attention to this next sentence") inside 15 s; chapters in 2/4 | explained format with chapters | Writer rule for long-form: first sentence puts the viewer in a scene, no intro |
| Posting | 0.48 uploads/day median for outliers (same as rest); 54 % published 11-18 UTC | 2 a day each since 2026-12: facts crons 01:07 + 16:07 (land ~06-07 and ~20 UTC), quiz 11:07 + 22:37 (land ~15 and ~02 UTC) | none: 2 posts a day are too few to test a slot (`slot` is frozen in learn.py) |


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
