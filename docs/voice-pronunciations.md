# How the English voices say names

The English voices guess unknown words from their spelling. This is what keeps them right.

- `data/voice_respellings.tsv` is the one shared list: word, respelling, the sound it must have, where that sound was looked up. `src/say_map.py` applies it (and the rules for words with two sounds, like "live" and "lead") to every English line of every channel just before it is spoken. Text on screen never changes.
- `python src/voice_check.py` warns about words nobody has checked. The script and quiz checks and every render print the same warnings. They never stop anything.
- A new name: look up how it is said, then `python tools/voice_words.py say NAME`. If it is wrong, `python tools/voice_words.py respell name "IPA"` suggests spellings; add the best one to the table. If it is right, add it to `data/voice_checked.json`.
- `tools/voice_roundtrip.py` lets a free offline speech-to-text model listen to samples before and after.

Nobody has listened to the respellings yet. They were checked by phonemes (both voices) and by a speech-to-text model (docs/voice-roundtrip.tsv, 2026-12-23).
"own judgement" in the table marks sounds without a dictionary or Wikipedia entry behind them.
Read the speech-to-text table with care: the model writes the spelling it knows, so "Maki Maki" for Makemake or "Karen" for Charon is the right sound under another spelling, and "heard only BEFORE" is often that.
Known limits: names without a source stand in the list `no_source_found_reading_unverified` in data/voice_checked.json (Ystävänpäivä is far off, no respelling gets close). The rules for "live", "lead", "read" and "use" look only at the words around them, so an unusual sentence can still be read with the wrong sound.
