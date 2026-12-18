# Faceless money audit (2026-12-18, read only, from repo state + research files)

## 1. Real numbers (honest: there are almost none)
- No view counts are stored anywhere in the repo. state/weights.json is empty ({}), state/report.md does not exist, no YouTube API key in env. state/videos*.json only hold ids + arm labels.
- Uploads so far: Big Brain Quiz 7 (flags 2, trivia 4, emoji 1, 2026-12-16 to 12-18), facts 2 (animals, space, 12-17). Everything else is built, not live.
- So: no best/worst, no 3x-median hits, no format winner can be named from own data. The bandit has nothing to learn from yet (0 weights). First real read: ~2026-12-24 when 20+ Shorts exist.
- Note: Overview.md table still says quiz "2 a day" and facts "~65 s"; the workflow cron gives quiz 4/day (3 on Mon) and facts 3/day at 30-45 s. Stale doc, not a bug.
- Only market data exists (research/data-2026-12-17.json, 25 top Shorts per topic, 7-day views): fun facts median 1.5M, motivational quotes 993k, life hacks text 1.1M, food facts 829k, animal facts 752k, history 546k, psychology 331k, space 353k; trivia quiz 157k, geography quiz 144k, emoji 80k, riddles 88k; stoic quotes 10k, money facts 14k, true crime 20k. These are survivor-biased top-25 lists, not what a new channel gets, but the ranking says facts-style Shorts have 3 to 10x the ceiling of quiz Shorts, and stoic quotes are the weakest text niche. Hit-streak study (3,098 Shorts) already says one repeatable format per channel.

## 2. Money math (monthly, rough, my assumptions)
Assumed Shorts RPM (per 1k views, creator share): EN $0.04-0.08, FR $0.03-0.05, ES $0.015-0.03, PT-BR $0.01-0.02, HI $0.003-0.008. Long-form RPM: EN facts/quiz $3-6 (AIR's $15 is optimistic for non-US mixed audience), FR $2-3.5, ES $1-2, PT $0.8-1.5, HI $0.3-0.8.
Realistic median for a new faceless channel: 3-10k views/Short; good case 30-50k; one 1M hit moves the month.
| Channel | Uploads/mo | Views/mo (base / good) | Revenue/mo (base / good) |
|---|---|---|---|
| Big Brain Quiz EN | 120 | 0.6M / 5M | $30 / $300 |
| Facts EN | 90 | 0.9M / 4M | $45 / $200 |
| Long-form EN (4/mo, funnel) | 4 | 20k / 150k | $80 / $700 (+Amazon, needs 3 sales) |
| facts_fr | 60 | 0.4M / 2M | $15 / $80 |
| facts_es / motivation_es | 60 each | 0.5M / 3M | $10 / $70 each |
| facts_pt | 60 | 0.5M / 3M | $6 / $45 |
| facts_hi | 60 | 2M / 15M | $10 / $100 (monetization bar is the problem, see below) |
| Old Stoa EN | 90 | 0.3M / 1M | $15 / $50 |
All of these are $0 until YPP approval. Per the brief, from 2027-02-01 joining needs 20M Shorts views/90 days or 4,000 watch hours (not verified by me). Shorts at 0.6M-1M/month per channel will NOT reach 20M/90d; 4,000 watch hours via long-form is the realistic gate, and long-form ads have no Shorts bar. This is the single biggest money lever: watch hours, not Shorts count.
Where marginal effort pays most: (1) one long-form EN upload (~$20-100 each now, and builds the 4,000 h) beats one Shorts (~$0.03-0.4); about 100:1 per upload. (2) Making the facts Shorts format hit (a single 1M hit = $50-80 and subs for the funnel). (3) Everything in ES/PT/HI Shorts is worth cents per upload; their value is only options (Hindi/PT views are huge but RPM 5-10x lower).

## 3. Reallocation (ranked)
1. MORE: long-form EN, to 2 per week (facts + quiz), ahead of any new Shorts language. Highest RPM, no Shorts bar, builds watch hours. Already in backlog as priority; the cost is thumbnails/retention, so finish longform-thumbs first.
2. MORE: hit follower + one format for facts (done as decision), plus add psych/"fun facts"-style topics on EN facts, because market medians are 3-10x quiz. Judge at 30 Shorts, not before.
3. LESS: quiz Shorts 4/day to 2/day if quota or review time is tight; quiz ceiling (~150k median) is the lowest of the live niches. Keep flags/"find the odd one" (24/25 small-channel hits) and drop emoji/riddle formats unless first 20 prove otherwise. Keep quiz long-form, since quiz funnel + Amazon tag is the only affiliate path.
4. LAUNCH ORDER for new channels: (a) facts_psych EN (same RPM, same engine, no new language); (b) French (best non-EN RPM, little faceless competition, one voice); (c) Spanish facts (US Hispanic share, 1 channel, queue 120 already); (d) PT-BR, only if Jacob has spare time, low RPM but cheap; (e) Spanish stoic/motivation, after ES facts proves the pipeline.
5. STOP / never launch: Old Stoa EN stoic (market median 10k, weakest niche in data, "stoic mindset" name collision, public domain wording limits scripts) and Hindi facts as a money channel (RPM ~5-10% of EN; only worth it as a pure subscriber/watch-hour experiment, and one more channel adds inauthentic-content and quota overhead). Park motivation_es and Spanish quiz too: they dilute attention across 6+ new channels before any one format has a measured hit.
6. Process: stop adding channels until views are logged. Add a tiny step that writes per-video views (YouTube Data API videos.list, 1 unit/50 ids) into state/views.json daily; without it the bandit, the hit rule and this audit all run blind. This is the highest-value hour of work right now.
