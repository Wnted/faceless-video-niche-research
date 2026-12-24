# How the English voices say names

The English voices guess unknown words from their spelling. This is what keeps them right.

- `data/voice_respellings.tsv` is the one shared list: word, respelling, the sound it must have, where that sound was looked up. `src/say_map.py` applies it (and the rules for words with two sounds, like "live" and "lead") to every English line of every channel just before it is spoken. Text on screen never changes.
- `python src/voice_check.py` warns about words nobody has checked. The script checks and every render print the same warnings; they never stop anything. The quiz validators do stop: `check_quiz.py` (all banks) and `check_original_trivia.py` (set, merge, check) fail on a word nobody has checked, so a new quiz question needs its names looked up first.
- A new name: look up how it is said, then `python tools/voice_words.py say NAME`. If it is wrong, `python tools/voice_words.py respell name "IPA"` suggests spellings; add the best one to the table. If it is right, add it to `data/voice_checked.json`.
- `tools/voice_roundtrip.py` lets a free offline speech-to-text model listen to samples before and after. `tools/voice_listen.py` compares a finished mystery video with its script. Both run in Actions: voice-listen.yml.

Nobody has listened to the respellings yet. They were checked by phonemes (both voices) and by a speech-to-text model (docs/voice-roundtrip.tsv, 2026-12-23).
"own judgement" in the table marks sounds without a dictionary or Wikipedia entry behind them.
Read the speech-to-text table with care: the model writes the spelling it knows, so "Maki Maki" for Makemake or "Karen" for Charon is the right sound under another spelling, and "heard only BEFORE" is often that.
Known limits: names without a source stand in the list `no_source_found_reading_unverified` in data/voice_checked.json (Ystävänpäivä is far off, no respelling gets close). The rules for "live", "lead", "read" and "use" look only at the words around them, so an unusual sentence can still be read with the wrong sound.

## Mystery videos, heard by two Whisper models (2026-12-23, dry run 51465166052, listener run 51468834364)
Three Shorts (owney, moth, bulb) and the intro plus first case of the long-form (coffee), 768 script words, small.en and medium.en.
- medium.en: no wrong word. small.en: one, "A culprit" for "The culprit" (coffee, 0:38).
- Written another way with the same sound: Owney as "Oni", Fire Hall as "fire haul", Glasshouse and Cloakroom as two words, numbers as digits. "OH-nee" for Owney has no source that was opened.
- The other five long-form cases were not listened to.

Quiz names without a source for the sound (read as espeak does): Gaedel, Bette (Nesmith Graham).
