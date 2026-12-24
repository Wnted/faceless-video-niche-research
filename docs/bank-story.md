# The bank contract Short (bank-story)

One finished 3D Short, 1080x1920, 70.6 s, for grown-ups. It has no slot, no queue and no switch: nothing here uploads anything.

The finished video: run 51667127295 (private draft release of the same name).

## Files
`scripts/bank/bank-story.json` the text, `captions.json` the captions, `words.json` when each word is said (from the voice run), `plan.json` where each shot begins and ends.
`src/bank_people.py` poses the figures (own skinning), `bank_kit.py` materials, light, camera, `bank_props.py` things and rooms, `bank_shots.py` the 44 shots, `bank_voice.py` and `bank_align.py` the voice, `bank_finish.py` captions, sound, video. Licences: `assets/bank_story/LICENSE.md`.

## Render
Change `scripts/bank/run.json` on the branch `sprint/bank-story` and push. Never more than 16 `machines`: 20 blocks every other job in the repository. Stages: `voice`; `look` (two frames of every shot); `full`. `frames_from: RUN` takes the frames of an earlier run, for a change of sound or captions; with `only` (shot names) just those shots are drawn anew. The results come as a private draft release; delete it after the review.
After a new voice: put words.json in scripts/bank/, voice.wav as `assets/bank_story/voice.flac`, then `python src/bank_shots.py --words scripts/bank/words.json --plan`.
At home: `pip install bpy==5.3.1 numpy` (Python 3.13), `python src/bank_shots.py --words scripts/bank/words.json --look 2 --scale .25 --samples 6 --only hook,terms`.

## Facts and sources (2026-12-24)
Only the first source could be opened in full; of the others the search extract was read, because the pages were out of reach of the session. Dollars at the rate of 2013.

| In the video | Source |
|---|---|
| he changed the bank's agreement of 2008, the bank accepted it; he sued for 24 million roubles, $724,000; both sides withdrew after a settlement nobody disclosed | en.wikipedia.org/wiki/Tinkoff_Bank (opened) |
| he scanned the paper and changed the small print | sostav.ru, finextra.com (extracts) |
| 0% interest, no fees, no limit; 3 million roubles (about $90,000) for each broken rule, 6 million for cancelling | scmp.com/business/article/1295705, ibtimes.co.uk (extracts) |
| the ad said 12.9%, the paper 45% | his words, so "he says": themoscowtimes.com 2013/08/11 (extract) |
| the bank signed, apparently without reading, and sent the card | Moscow Times, finextra, ibtimes (extracts) |
| late payments, card cancelled in 2010, sued for 45,000 roubles (about $1,400); the court held his version to be the contract and gave the bank only the 19,000 (about $575) he had spent | SCMP, ibtimes, gazeta.ru (extracts; they differ on the year of the ruling, so no year is said) |
| the founder's tweet: four years for fraud, not 24 million | Moscow Times (extract). The phone in the picture shortens it and says so |
| settled 14 August 2013, both claims withdrawn, terms not disclosed, he got a new debit card | tbank.ru/about/news/14082013-conflict-resolved, vedomosti.ru, bfm.ru (extracts) |

Left out: his name and the bank's (the figure is no likeness), how many rules were broken (sources differ), that he left the country.
Made up: every face, the clerk, the lawyers, the judge, the rooms, the props. "I'm guessing somebody read it" is a joke and is said as a guess.
