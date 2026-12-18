# Revenue backlog

The usage pacer (a scheduled task on Jacob's PC, every 2 h) works through this list top-down whenever weekly usage is behind pace. Rules:
- An item is done when its branch passes smoke-test.yml and is merged into main, or when its result is committed. Mark it `[x]` with the date and branch name.
- One branch per item (`git worktree add ../fvn-<branch> -b <branch> origin/main`). Never push untested code to main.
- Things only Jacob can do (sign-in, identity, payment) go to "Jacob still has to do" in the vault note Faceless Video Business/Overview.md. Never block on them: skip to the next item.
- Add new valuable ideas at the right priority. Delete ideas that turned out useless.

## Now
- [x] 2026-12-17 merged 2026-12-18 (facts-pt) **Portuguese (Brazil) facts channel** `facts_pt`: copy the facts_es pattern (kokoro pt voices pf_dora / pm_alex / pm_santa, lang pt-br), 30 scripts in natural Brazilian Portuguese, fact-checked, produce-facts-pt.yml gated on state/yt_facts_pt.enc. Secrets YT_CLIENT_ID_PT/SECRET_PT (Google project 4, not made yet) with fallback to _ES.
- [x] 2026-12-17 (quiz-formats) **Quiz new formats**: emoji guess, "this or that", single "only geniuses get this" question, fake flag. Add as a `format` arm in learn.py so the bandit picks. Smoke-test each.
- [ ] **Motivation queue to 60** scripts (public-domain wording only, formats quote/list/story, never 4 of one format in a row), fact-check every quote on Gutenberg/Wikisource.
- [ ] **Spanish queue to 60** scripts, fact-checked.
- [ ] **TikTok fix** (Jacob wants TikTok kept, 2026-12-17): find why sandbox uploads stay PROCESSING_UPLOAD (try PULL_FROM_URL from a verified domain, chunk sizes, video specs per TikTok docs, compare with working open-source posters on GitHub). Then prepare the production app review: app description, demo video plan, scopes. Write findings to docs/tiktok.md.
- [ ] **Anti-template variation for facts**: 3 caption styles, 2-3 layouts, voice per script, random clip grading, so videos don't look mass-produced (YouTube inauthentic-content policy).

## Next
- [ ] Long-form in Spanish (weekly 10 min compilation from done facts_es scripts).
- [x] Trend feed (branch trend-feed): weekly research of what facts/quiz/stoic topics trend (last 30 days), write state/trends.json that the cloud writer reads for topic choice.
- [ ] Clip relevance audit: render one facts video, extract a frame per line, check it matches the narration; tighten search terms or add a fallback list.
- [x] 2026-12-18 (facts-hi) Hindi facts channel `facts_hi` (huge views, low RPM) after PT works.
- [ ] Thumbnails for long-form: bold text + cutout, A/B through learn arms.
- [ ] Quiz long-form in Spanish.

## Done
- [x] 2026-12-17 Shorts-to-long-form funnel: "Full video" line on Shorts, top comment with chapters + Amazon links, weekly description refresh (shorts-funnel). Needs re-auth (youtube-auth) per channel for the force-ssl scope; pin comments by hand.
- [x] 2026-12-17 French facts channel pipeline (facts-fr, `facts_fr`, voice ff_siwis): 30 fact-checked scripts (source per script), produce-facts-fr.yml gated on state/yt_facts_fr.enc, secrets YT_CLIENT_ID_FR/SECRET_FR fall back to _ES. Waiting on channel + youtube-auth (channel facts_fr)
- [x] 2026-12-17 Facts 30-45 s, quiz loop, PD stoic (facts-short, quiz-loop, stoic-pd)
- [x] 2026-12-17 100 fact-checked facts scripts (ids 101-200)
- [x] 2026-12-17 Spanish facts channel pipeline (facts-es), waiting on channel + youtube-auth
- [ ] in progress: longform-8min, daily-report (agents running 2026-12-17)
