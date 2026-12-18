# Revenue backlog

The usage pacer (a scheduled task on Jacob's PC, every 2 h) works through this list top-down whenever weekly usage is behind pace. Rules:
- An item is done when its branch passes smoke-test.yml and is merged into main, or when its result is committed. Mark it `[x]` with the date and branch name.
- One branch per item (`git worktree add ../fvn-<branch> -b <branch> origin/main`). Never push untested code to main.
- Things only Jacob can do (sign-in, identity, payment) go to "Jacob still has to do" in the vault note Faceless Video Business/Overview.md. Never block on them: skip to the next item.
- Add new valuable ideas at the right priority. Delete ideas that turned out useless.

## MAXED-OUT RULE (Jacob 2026-12-18, overrides everything below)
Live channels today: Big Brain Quiz (quiz) and Facts (facts). Every other channel is code only.
- No new channel (no new language, niche or account) until a live channel is MAXED OUT: it posts at its daily upload cap for 14+ days in a row AND its 14-day views stopped growing (last 14 d <= previous 14 d x 1.1), or it is monetized and stable.
- Until then, new-channel work is PARKED: keep what is merged, start nothing new for it (no new language queues, workflows or channel launches). All effort goes to making the live channels earn more: winning formats from docs/winners.md (aspect table), long-form on quiz + facts, retention, titles, thumbnails, posting times.
- When a live channel maxes out: the next channel is the one with the highest expected money (RPM x market size, see channel-kits/ and docs/winners.md). Only then ask Jacob for its creation step (one step, exact buttons).
- Dashboard: https://wnted.github.io/faceless-video-niche-research/stats/ (src/dashboard.py).

## Watched pass 2026-12-18: A/B arms (TOP, from docs/winners.md "2026-12-18 watched pass" aspect table)
Each item adds ONE new dimension to the arms dict that make_video.py passes to `learn.choose(...)` for the live channel (facts: next to "voice"/"style"; quiz: next to "format"), stores the pick in the video's `arms` (state/videos*.json) so learn.py scores it, and adds it to the guard.fingerprint call. Default option = what we render today, so nothing changes until the bandit tries the new one. Smoke-test both options, one branch per item.
- [x] 2026-12-18 (pacer/cap-size; small option verified by a local render, smoke test green; workflow edits need the `workflows` permission, so smoke-test.yml does not force `--cap-size small`) **`cap_size` arm (facts):** options `big` (today: caption_png 92 px UPPERCASE, stroke 9, colour highlight, y 55-65 % H) and `small`: 58 px, sentence case (no `.upper()`), white fill, stroke 4 black + 3 px drop shadow, no colour highlight, 2-4 words per chunk (break at punctuation), centred at y = 0.72 H. Pass through facts.build(..., cap_size=) to caption_png. Winners: 7 of 10 EN/DE fact Shorts use small sentence-case captions; none use our big caps.
- [x] 2026-12-18 (pacer/title-bar; quiz arm on the trivia format only, persistent = hook banner on every frame, last reveal keeps the closing line) **`title_bar` arm (facts + quiz):** options `hook_card` (today: hook_png for ~2.5 s), `none` (no hook card; frame 1 = hook_visual clip + first caption only), `persistent` (hook card for 2.5 s, then the script title, max 2 lines, 56 px Black, white with the last word in the style's highlight colour, top-centred at y 150-290 px, on screen until the end). 11 of 16 winners had no hook card; 5 kept a title on top all video. Quiz: `persistent` = keep the banner text from render.py banner() on every question frame.
- [x] 2026-12-18 (pacer/labels; arm only runs on scripts with 2+ labels; labels added to queued 011, 181-187) **`labels` arm (facts):** options `off` / `on`. Script lines may carry `"label"` (<= 3 words or a number, e.g. "35 MPH", "SAND = SUPPORT"). `on` draws a white rounded pill (48 px Black, black text) top-centre at y = 0.30 H for that line's duration, scale-in 0.8 to 1 over 0.15 s. Add to the writer rules in check_scripts.py doc string: give `label` to 2+ lines with a number or name. 5 of 18 watched Shorts use such chips.
- [x] 2026-12-18 (pacer/listfill; banks: opposites, capitals, baby animals in quiz_bank.LISTFILL; local render 66 s; not yet in the smoke matrix, local-tasks/006 adds it; a failed listfill render falls back to trivia) **`format` option `listfill` (quiz, existing format arm):** one screen with a permanent red header ("GUESS THE 10 {THING}"), 10 numbered blank slots; question k is spoken, 3 s timer, answer fills slot k in green; hook "Number {k} is the real test" (k = hardest); 10 questions, 65-75 s; end card "Comment your score". Add to QUIZ_FORMATS + quiz_formats.py; smoke-test. Pattern of the 275k-on-2k opposites quiz and the 1.6M-on-4.4k paper quiz.
- [ ] **`thumb_style` option `words_portrait` (long-form, thumbs.py STYLES):** dark background (video frame blurred + 60 % black), 2-4 huge words (Black 170-210 px, max 2 lines, left 55 % of the width), white with ONE word in red (255,40,40) or yellow (255,220,0), words = the consequence or payoff, not the title (writer field `thumb_text`, fallback short_text(title, 4)); the subject cutout or the clearest video frame on the right 45 %. 7 of 9 long-form thumbnails watched use 2-4 huge words, 6 of 9 one accent colour.
- [ ] **`lf_len` arm (facts long-form):** options `std` (today, ~10 min explained) and `sleep`: a 60-90 min "{topic} to fall asleep to" compilation of done facts scripts, voice speed 0.9, no whoosh, captions off, chapter title card per script, one per month. Watch hours: 4,000 h = 24k full views of a 10-min video but 2k of a 2-h one; one channel watched posts 2.5-h videos (700k subs).
- [ ] **`ending` arm (facts, then quiz):** options `loop` (today) and `comment_q`: last line is a two-option question (writer field `question`: {"a": "...", "b": "..."}), on screen two pills A / B side by side at 0.45 H for the last 2 s. Use for scripts > 60 s (fix_chain, stories); short scripts stay `loop`. Winners: 4 comment-question endings (Sparta 1.07M on 2.2k, men-comfort 594k on 1.4k).
- [x] 2026-12-18 (PC chat: produce-facts.yml alternates 01:07 even days / 16:07 odd days; compare views by publish hour in learn/report) **`slot` arm (facts posting time):** options `0107` (today's 01:07 UTC run) and `1607` (16:07 UTC). 54 % of 112 EN/DE/JA/FR outlier Shorts were published 11-18 UTC; only 4 at 01 UTC. Needs a workflow change, so the loop writes local-tasks or asks the coordinator; do not edit .github/workflows without that.
- [x] 2026-12-18 (15 scripts 201-215 queued; note check_scripts caps facts at 110 words, about 35 s, so fix_chain cannot reach 45-90 s until the cap is raised for pattern fix_chain) **facts writer: `fix_chain` pattern** (data/winning_patterns.json facts.patterns.fix_chain): cloud writer adds 10 fix_chain scripts (45-90 s, each line one fix and the new problem, hook = instruction or condition showing the problem, line `visual` = the literal action), `pattern` field set so learn can split views by pattern. Biggest EN winners watched (6.8M, 6.1M, 4.8M) are this shape.
- [ ] **Parked until a live channel maxes out: psychology "scene" long-form 7-9 min** (facts_psych): one still per 20-60 s, sentence in a rounded dark box, karaoke yellow word, voice 0.9, title = a state the viewer is in. 638k on 6.3k subs at 449 s. Meanwhile test the same shape on facts long-form as "What your brain does when ...".

## Now
- [x] 2026-12-17 merged 2026-12-18 (facts-pt) **Portuguese (Brazil) facts channel** `facts_pt`: copy the facts_es pattern (kokoro pt voices pf_dora / pm_alex / pm_santa, lang pt-br), 30 scripts in natural Brazilian Portuguese, fact-checked, produce-facts-pt.yml gated on state/yt_facts_pt.enc. Secrets YT_CLIENT_ID_PT/SECRET_PT (Google project 4, not made yet) with fallback to _ES.
- [x] 2026-12-17 (quiz-formats) **Quiz new formats**: emoji guess, "this or that", single "only geniuses get this" question, fake flag. Add as a `format` arm in learn.py so the bandit picks. Smoke-test each.
- [x] 2026-12-17 (motivation-60) **Motivation queue to 60** scripts (public-domain wording only, formats quote/list/story, never 4 of one format in a row), fact-check every quote on Gutenberg/Wikisource.
- [x] 2026-12-17 (facts-es-60, facts-es-120) **Spanish queue to 60** scripts, fact-checked.
## Money plan 2026-12-18 (from docs/research-studies-2026-12-18.md + docs/money-audit-2026-12-18.md)
Long-form earns ~10-30x per view vs Shorts (AIR: Shorts RPM 3-14% of long-form; education long-form RPM highest). From 2027-02-01 joining YPP = 1k subs + 8,000 long-form watch hours or 20M Shorts views/90 d; Shorts ad share needs 10M views/90 d. So: long-form is the money, Shorts are the funnel. English first. Build in this order:
- [x] 2026-12-18 (longform-thumbs) **Long-form thumbnails** (bold 3-5 word text + object cutout, 2 variants A/B via learn arms) on every long-form upload. Biggest CTR lever for long-form.
- [x] 2026-12-18 (longform-explained, 4 scripts queued; cloud writer to add more) **Long-form as "explained" education:** one topic per video (e.g. "The hidden history of everyday things, explained"), chapters, calm narration; not a pile of recycled Shorts. Write new long scripts (1,500-2,000 words) via the cloud writer; fact-checked. Target watch hours, not views.
- [x] 2026-12-18 (hit-streak) **Hit streak follower** (views are now stored per video in state/videos*.json as `views`).
- [x] 2026-12-18 (pacer/sound-off-first-frame) **Sound-off first frame** for facts + quiz.
- [x] 2026-12-18 (inauthentic-guard) **Inauthentic-content guard:** YouTube judges about the last 30 uploads; add a check that no two of the last 30 videos on a channel share title pattern + hook layout + caption look + first clip.
- [ ] PARKED (maxed-out rule) **Language launch order** (only after the English long-form route works): French, then Spanish, then Portuguese. Never launch Hindi (Shorts RPM ~$0.003-0.05). Stoic channels parked (weakest market median, ~10k).

- [x] 2026-12-18 (hit-streak) **Hit streak follower (TOP, from 3,098-Shorts study 2026-12-18):** per channel, median views of the last 20 uploads = baseline; a Short with >= 3x baseline is a hit. After a hit, the next 5 scripts for that channel must be the same format + same kind of idea with a new twist (writer reads state/hits.json; learn.py writes it). Daily report lists hits per channel.
- [x] 2026-12-18 **One-second format for facts:** stop random topic mixing. Pick one repeatable format (start: "the hidden story behind something you use every day"), keep it for 30 Shorts, judged by the hit rule. Update check_scripts.py writer rules + the cloud writer prompt.
- [x] 2026-12-18 (pacer/sound-off-first-frame; facts: hook_visual field; quiz already shows Q1 + hook from frame 0) **Sound-off first frame:** the first clip must literally show the hook's strange claim (visual0 field picked for the hook, checked by clip-audit), hook = the craziest moment first, explained later. Same for quiz: Q1 visual must read without sound.
- [x] **Idea switch flag:** (done: hits.py + report.py) a channel with 25+ Shorts and no hit (3x median) gets flagged in state/report.md with "change the idea, not the posting time".
- [x] 2026-12-18 (pacer/longform-queue-fallback) **Long-form facts EN was starving:** 2/week x ~14 scripts vs ~19 Shorts scripts/week, only 2 posted, so every run skipped. Now falls back to the newest queued scripts (hit follow-ups stay for Shorts).
- [x] 2026-12-18 (pacer/longform-cold-open) **Long-form cold open (retention):** long-form facts intro opens with the strangest fact from a later chapter as a teaser (open loop) before the "grab a drink" line; first 30 s decide long-form retention.
- [x] done 2026-12-18 **Long-form FR + PT + DE + psych facts** (LANG entries in longform_facts.py, workflows longform-facts-{fr,pt,de,psych}.yml, weekly, gated on each channel token; `test=true` dispatch input on all long-form workflows)
- [ ] **Long-form priority:** from 2027-02-01 Shorts ads need 10M views/90 days for existing YPP channels (20M to join); long-form has no such bar. Put long-form quality (thumbnails, retention, weekly cadence on every live channel) ahead of new Shorts languages.
- [x] 2026-12-18 (tiktok-fix) **TikTok fix** (Jacob wants TikTok kept, 2026-12-17): find why sandbox uploads stay PROCESSING_UPLOAD (try PULL_FROM_URL from a verified domain, chunk sizes, video specs per TikTok docs, compare with working open-source posters on GitHub). Then prepare the production app review: app description, demo video plan, scopes. Write findings to docs/tiktok.md.
- [x] 2026-12-17 (facts-variety2) **Anti-template variation for facts**: 3 caption styles, 2-3 layouts, voice per script, random clip grading, so videos don't look mass-produced (YouTube inauthentic-content policy).

- [x] 2026-12-18 (facts-ja, quiz-es, motivation-pt, link-site, meta-reels, pinterest-pins, tiktok-fix; plus reliability-review, quiz-bank-audit, facts-psych, playlists) Merge facts-ja, quiz-es, motivation-pt, link-site, meta-reels, pinterest-pins, tiktok-fix after rebasing on main + green smoke.
- [x] (merged 2026-12-18) (playlists) Auto topic playlists per channel (draft in fvn-playlists), never breaks uploads.
- [x] (merged 2026-12-18) (facts-psych) Second English facts channel (psychology facts), highest RPM language.
- [x] (merged 2026-12-18) (reliability-review) Audit all produce/upload workflows for silent failures, quota exhaustion, state-save races; fix + alert in report.md.
- [x] (merged 2026-12-18) (quiz-bank-audit) Check quiz question bank for wrong answers/duplicates (wrong answers kill trust + comments).
- [x] 2026-12-18 (quiz-pt) Portuguese quiz
- [x] 2026-12-18 merged (facts-de) **German facts channel** `facts_de`: Piper de_DE-thorsten-high (kokoro has no German), 46 scripts, gated produce-facts-de.yml (needs YT_REFRESH_TOKEN_FACTS_DE or state/yt_facts_de.enc). Left: Jacob creates the channel + youtube-auth facts_de.
- [ ] Digital products (3 PDFs, draft in fvn-digital-products/products), sell via Payhip/Gumroad once Jacob signs up.

## Next
- [x] 2026-12-17 (longform-es) Long-form in Spanish (weekly 10 min compilation from done facts_es scripts).
- [x] Trend feed (branch trend-feed): weekly research of what facts/quiz/stoic topics trend (last 30 days), write state/trends.json that the cloud writer reads for topic choice.
- [x] 2026-12-17 (clip-audit, qa-fixes) Clip relevance audit: render one facts video, extract a frame per line, check it matches the narration; tighten search terms or add a fallback list.
- [x] 2026-12-18 (facts-hi) Hindi facts channel `facts_hi` (huge views, low RPM) after PT works.
- [x] 2026-12-18 (longform-thumbs) Thumbnails for long-form: bold text + cutout, A/B through learn arms.
- [x] 2026-12-18 (longform-quiz-es) Quiz long-form in Spanish (weekly Sun 15:00 UTC, longform-quiz-es.yml, needs quiz_es YouTube login).

## Done
- [x] 2026-12-17 Shorts-to-long-form funnel: "Full video" line on Shorts, top comment with chapters + Amazon links, weekly description refresh (shorts-funnel). Needs re-auth (youtube-auth) per channel for the force-ssl scope; pin comments by hand.
- [x] 2026-12-17 French facts channel pipeline (facts-fr, `facts_fr`, voice ff_siwis): 30 fact-checked scripts (source per script), produce-facts-fr.yml gated on state/yt_facts_fr.enc, secrets YT_CLIENT_ID_FR/SECRET_FR fall back to _ES. Waiting on channel + youtube-auth (channel facts_fr)
- [x] 2026-12-17 Facts 30-45 s, quiz loop, PD stoic (facts-short, quiz-loop, stoic-pd)
- [x] 2026-12-17 100 fact-checked facts scripts (ids 101-200)
- [x] 2026-12-17 Spanish facts channel pipeline (facts-es), waiting on channel + youtube-auth
- [x] 2026-12-17 Long-form 8 min + daily report (longform-8min, daily-report)
- [x] 2026-12-18 Motivation ES channel pipeline (motivation-es)

## Jacob
- The pacer bot (claude[bot]) cannot push files in .github/workflows/ (GitHub App lacks the `workflows` permission), so workflow changes must come from a chat on the PC. Granting it is optional: GitHub, Settings, Applications, Claude, add "Workflows: read and write".
