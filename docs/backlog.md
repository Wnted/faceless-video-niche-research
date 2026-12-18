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
- [ ] in progress 2026-12-18 (longform-intl, PC chat) **Long-form FR + PT facts** (LANG entries in longform_facts.py, weekly, gated on the channel token). Python part only; the workflow file needs Jacob (bot token can't push workflows). Note (pacer, 13:35): cold open needs a `tease` string per LANG entry (falls back to the plain intro without it); FR/PT tease + credit strings ready on branch pacer/longform-fr-pt, not merged to avoid overlap.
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
