# The bank contract Short (bank-story)

One finished 3D Short, 1080x1920, 75.4 s, for grown-ups. It has no slot, no queue and no switch: nothing here uploads anything.

The finished video: run 51735836675 (private draft release `bank-story-51735836675`: the video, `-quiet` = the same with the music almost gone, `-phone` = 720 wide).

## Files
`scripts/bank/bank-story.json` the text, `captions.json` the captions, `words.json` when each word is said (read from the voice model itself), `plan.json` where each shot begins and ends, `drawn.json` for which times and in which run the frames of each shot were drawn.
`src/bank_looks.py` hair, stubble and skin masks (single strands, made in code), `src/bank_people.py` poses the figures (own skinning), `bank_kit.py` materials, light, camera, `bank_props.py` things and rooms, `bank_shots.py` the 45 shots, `bank_voice.py` the voice, `bank_align.py` checks with speech-to-text that every word is heard, `bank_finish.py` captions, sound, video. Licences: `assets/bank_story/LICENSE.md`.

## Render
Change `scripts/bank/run.json` on the branch `sprint/bank-story` and push. Never more than 16 `machines`: 20 blocks every other job in the repository. Stages: `voice`; `look` (two frames of every shot); `full`. `frames_from: "drawn"` takes the frames that `drawn.json` names, for a change of sound or captions; with `only` (shot names) just those shots are drawn anew. `look: 7` gives seven pictures of each shot in a look. The results come as a private draft release; delete it after the review. Frames live 14 days as run artifacts, after that everything must be drawn again.
Narrator: Kokoro am_michael at his own pitch, model speed 1.25. The raised pitch of the first version was rejected as too high; never raise it by playing faster. `say` in bank-story.json holds the two lines that needed help to be heard right.
Music: "Patron Saint of Heists", placed by `cues()` in `bank_finish.py` on the words, 13 to 19 dB under the voice, three full stops ("fucking word", "He turns the page", "A debit card"). Effects: 2 to 4 clear ones in ten seconds, table `CUE`. The video job fails if the voice is less than 10 dB over the rest, or the loudness is not -14 LUFS with a true peak under -1 dB.
Another voice over the same pictures: new words.json, voice.flac and plan.json, leave `drawn.json`; each shot is stretched to its new length. Draw a shot anew when it gets more than a tenth longer. After a new render write the new times and the run into drawn.json for the shots that were drawn.
After a new voice (`python src/bank_voice.py work`, or stage `voice`): put words.json in scripts/bank/, voice.wav as `assets/bank_story/voice.flac`, then `python src/bank_shots.py --words scripts/bank/words.json --plan`.
At home: `pip install bpy==5.3.1 numpy` (Python 3.13), `python src/bank_shots.py --words scripts/bank/words.json --look 2 --scale .25 --samples 6 --only hook,terms`.

## Facts and sources (2026-12-24)
Only the first source could be opened in full; of the others the search extract was read, because the pages were out of reach of the session. Dollars at the rate of 2013.

| In the video | Source |
|---|---|
| he changed the bank's agreement of 2008, the bank accepted it; he sued for 24 million roubles, $724,000; both sides withdrew after a settlement nobody disclosed | en.wikipedia.org/wiki/Tinkoff_Bank (opened) |
| he scanned the paper and changed the small print | gazeta.ru 2013/08/14, sostav.ru, finextra.com (extracts). One paper only says he filled in and returned the form |
| 0% interest, no fees, no limit; 3 million roubles (about $90,000) for each broken rule, 6 million for cancelling | scmp.com/business/article/1295705, ibtimes.co.uk (extracts) |
| the ad said 12.9%, the paper 45% | his words, so "he says": themoscowtimes.com 2013/08/11 (extract) |
| the bank signed, apparently without reading, and sent the card | Moscow Times, finextra, ibtimes (extracts) |
| card cancelled in 2010 over late payments, and THEN sued (2012 by rbth and Interfax) for 45,000 roubles (about $1,400) | SCMP, ibtimes, rbth, interfax (extracts) |
| the court held his version to be the contract; he paid the 19,000 (about $575) he had spent, shown as 3 x 5,000 and 4 x 1,000 | gazeta.ru, SCMP (extracts) |
| 6 million for cancelling plus 3 million for each rule he says was broken = 24 million. How many rules: not shown, sources say six or eight | sum of the rows above |
| the founder's tweet: his lawyers see not 24 million but four years for fraud | bfm.ru/news/225245, Moscow Times (extracts). The phone says "translated, shortened" |
| settled 14 August 2013, claims withdrawn, terms not disclosed, he got a new debit card | tbank.ru/about/news/14082013-conflict-resolved, vedomosti.ru, gazeta.ru, bfm.ru (extracts) |

One bundle in the pictures is 100 notes of 5,000 roubles: 6 bundles = 3 million, 12 = 6 million, 48 = 24 million.
Left out: his name and the bank's (the figure is no likeness), how many rules were broken (sources differ), that he left the country.
Made up: every face, the clerk, the lawyers, the judge, the rooms, the props, the bank name on the sign, the "a year. good luck." in the fine print, that he slides the contract over himself (no source says who brought it to court). "I'm guessing somebody read it" is a joke and is said as a guess.
