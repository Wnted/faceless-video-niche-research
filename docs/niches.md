# Niche research: which extra channels earn most per upload (2026-12-17)

**Corrections 2026-12-22** (research/report-2026-12-22.md): the pivot rule cannot be judged yet, so no new channel. Sleep pay per view is unknown: claims run from $0.30 to $12.60 per 1,000 views, all from vendors. New channels reportedly need 8,000 long-form hours or 20M Shorts views in 90 days from 1 February 2027 (unverified), so nothing below pays before that.

Research only. Engine fixed: kokoro-onnx narration (en/es/pt/hi/fr/it/ja/zh, **no German voice**), Pixabay stock clips, captions, quiz renderer, long-form compilations.

## Key facts behind the ranking

1. **Long-form pays 7x to 30x more per view than Shorts.** AIR Media-Tech (274 channels, 2026): Shorts RPM is 3-14% of long-form RPM in almost every niche; Education long-form RPM $14.97 (medium tier) to $18.23 (small tier), implied Education Shorts RPM $0.54-1.44. <https://air.io/en/air-data-findings/youtube-shorts-rpm-vs-long-form-how-much-do-shorts-earn-in-2026> (updated 2026)
2. **Shorts RPM is low everywhere.** US median ~$0.33, UK/DE ~$0.16-0.17; finance has the biggest Q4 lift (+60%). <https://air.io/en/air-data-findings/what-is-youtube-shorts-rpm-in-your-niche-in-2026>, <https://air.io/en/monetization/what-rpm-can-you-expect-from-shorts-in-2026> (2026)
3. **Niche CPM/RPM (long-form, estimates):** finance/investing RPM ~$4-12 (vidIQ, March 2026), education/how-to $2-6 (vidIQ) vs $10-18 (AIR); sources disagree. <https://vidiq.com/blog/post/most-profitable-youtube-niches/>, <https://outlierkit.com/blog/most-profitable-youtube-niches>
4. **Country:** Germany RPM ~$2-10, Japan ~$2.5-6, France ~$2-6.5 long-form; Shorts DE $0.09-0.16, FR $0.06-0.10. <https://fluxnote.io/guides/youtube-rpm-by-country>, <https://videodubbing.com/blog/post/youtube-rpm-earnings-per-1000-views-by-country-2026/>, <https://fluxnote.io/guides/youtube-shorts-rpm-by-country> (2026). German would need a different TTS (Piper has free German voices), so it is not ranked.
5. **Policy:** "repetitious" was renamed "inauthentic content" on 2025-07-15 and covers mass-produced, templated videos; demonetization is channel-wide. July 2026 clarification split it into Generic/Repetitive, Unsatisfying/Off-putting, AI personas on sensitive topics. <https://techcrunch.com/2025/07/09/youtube-prepares-crackdown-on-mass-produced-and-repetitive-videos-as-concern-over-ai-slop-grows>, <https://www.tubefilter.com/2026/07/13/youtube-inauthentic-content-monetization-policy-update/>, <https://techcrunch.com/2026/07/20/youtube-clarifies-policies-around-ai-slop-and-upsetting-videos/>
6. **Sleep documentaries:** established faceless format ("Fall asleep to...", "Documentary for sleep"); vendor data: avg RPM $12.6 across 31 faceless documentary channels, but RPM can drop when viewers sleep or mute. Competitors: Boring History for Sleep, Sleepless History, The Sleepy History Channel (64.4K subs, started July 2025). <https://blog.autonolab.com/niches/2026-02-06-faceless-youtube-sleep/>, <https://blog.autonolab.com/niches/2025-11-29-faceless-youtube-documentary/>, <https://vidiq.com/youtube-stats/channel/@thesleepyhistorychannel/about/>

All RPM figures are third-party estimates, not YouTube data. Treat ranges as planning numbers.

## Ranked top 8 (money per upload)

| # | Niche | Lang | Format | Est. RPM | Why it fits | Main risk |
|---|---|---|---|---|---|---|
| 1 | Sleep science/history facts | en | 1-3 h long-form + Shorts funnel | LF unknown (vendors: $0.30-12.60) | Huge watch time per upload, many mid-rolls, reuses fact pipeline, calm Pixabay nature clips are plentiful | Inauthentic if scripts repeat; RPM dilution from sleeping viewers; crowded top |
| 2 | "How things work" tech/science explained | en | 8-12 min long-form + Shorts | LF $6-15, Shorts $0.2-0.5 | Education is the top RPM category (AIR); stock B-roll of machines, space, cities fits | Needs accurate scripts; generic stock visuals feel thin |
| 3 | Money history and economics explained (no advice) | en | 8-12 min long-form + Shorts | LF $6-14, Shorts $0.3-0.6 | Finance-adjacent CPM without telling anyone what to buy; strong Q4 lift | YMYL: one "you should invest" line risks limited ads or misinformation strikes |
| 4 | Psychology facts / human behaviour | en | Shorts daily + weekly 10 min compilation | LF $4-9, Shorts $0.15-0.35 | Highest share-rate Shorts; quiz renderer fits ("which type are you") | Pop-psych misinformation; very saturated Shorts |
| 5 | Japanese trivia (雑学) | ja | 10-20 min compilations + Shorts | LF $3-7 | Zatsugaku with synthetic voice is a native Japanese genre, so TTS is accepted; less English-style competition | Kokoro ja quality and natural scripts need native-level checking |
| 6 | Geography / "what if" | en | 8-15 min long-form + quiz Shorts | LF $3-8 | Quiz flags/maps renderer already exists; evergreen | Needs maps, not just stock clips; many big incumbents |
| 7 | French culture générale facts | fr | Shorts + weekly long-form | LF $2-6, Shorts $0.06-0.10 | Tier-1 ads, far less faceless competition than English; copy facts_es pattern | Smaller market; voices ff_siwis only (one voice) |
| 8 | Spanish long-form facts/sleep | es | 10 min to 1 h compilations | LF $1.5-4 (US Hispanic higher) | Channel and scripts already exist, near-zero build cost | Low RPM outside US audience |

Shorts-only channels in any language earn cents per 1,000 views; every channel above should treat Shorts as the funnel and long-form as the income.

## Build notes

1. **Sleep facts (en).** New `sleep_en` producer: 20-30 calm chapters (900-1,500 words each, written fresh, not copied facts scripts) stitched to 60-120 min. kokoro speed ~0.85, af_heart/bm_george, soft brown-noise bed, 20-40 s slow nature clips with crossfades and a dim grade, no burned captions (they fight sleep; upload an SRT instead). One upload per 2-3 days. Thumbnail: dark scene, "Fall asleep to..." title. Shorts funnel: 30 s cuts of the best chapter with "full 2 h version" pinned.
2. **Tech explained (en).** Reuse longform-8min branch: 10-12 segment script per topic ("how GPS works"), clip search per segment, chapter markers in description. Fact-check against Wikipedia before render. Bandit arm on title style.
3. **Money history (en).** Same long-form engine. Hard rule in the writer prompt and a regex gate: no "buy", "invest in", tickers, or predictions. Add a static "education only, not financial advice" line to description. Topics: hyperinflation, tulip mania, why gold, how banks create money.
4. **Psychology (en).** facts producer with a new queue plus quiz "personality" format; weekly compilation of the best 20 Shorts into a 10 min video. Cite one study per script in the description.
5. **Japanese trivia (ja).** Copy facts_es: jf_alpha/jm_kumo voices, lang ja, Noto Sans JP captions, 30 scripts written natively and checked by a second model pass. Test kokoro ja pronunciation on 5 scripts before committing a channel.
6. **Geography / what if (en).** Extend quiz renderer with map PNGs (Natural Earth, public domain) and flags; long-form "what if X disappeared" over stock + maps.
7. **French facts (fr).** Clone facts_es with ff_siwis, lang fr-fr; separate Google project secrets like PT.
8. **Spanish long-form.** Already in backlog "Next": compile done facts_es scripts weekly; add a sleep variant later.

Anti-template rule for all: vary caption style, layout, voice and grading per video (backlog item "Anti-template variation"), and never upload the same narration twice.

## Is a 1-3 h "sleep/ambient facts" video a good high-RPM play?

Unproven, but the best bet on watch hours if people stay (2026-12-22: only 5 small-channel sleep videos in our data, the two space ones did best at 3.5 h and 7.7 h, none was one hour long, and we have no retention data). One render can give 60-180 min of watch time and up to dozens of mid-rolls, and RPM per view can be several times a 10 min video because total ad slots scale with length. Downsides: per-hour RPM is lower than awake content (muted or sleeping viewers, lower ad engagement), the top of the niche is crowded, and a long video built from recycled Short scripts reads as "mass-produced" under the inauthentic-content rule. Make it work by writing new calm narrative scripts, keeping visuals slow and varied, placing few ads in the first 10 min, and testing 60 vs 120 min. Start in English; add Spanish later.
