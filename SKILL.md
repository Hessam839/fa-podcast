---
name: persian-audio-podcast
description: Use when turning Persian text into a diacritized, TTS-narrated podcast episode.
version: 0.1.0
license: GPL-3.0
metadata:
  tags: [persian, farsi, tts, podcast, diacritics, harakat, g2p]
---

## When to Use
- A Persian story/article must become listenable audio (podcast, audiobook episode).
- A listener reports a misread Persian word in generated audio.
- You need full harakat on Persian text before any TTS engine.

# Persian text → podcast (fa-podcast)

Full skills: `agent-skills/` (install per `agent-skills/README.md`).
Package root: the folder containing this file (`fa_podcast/`, `dict/`, `tests/`). Full reference: `README.md`.

## Before you start
- Copyright gate: narrate only text the user owns or may use (their own story, public domain). For
  in-copyright novels offer an original story in the same genre instead.
- Config: copy `examples/config.example.json`; set the LLM endpoint/models (harakat), TTS endpoint/model/voice,
  music files, paths. Keys go in env vars named by `key_env`, never in the config or chat.
- Cost: price ONE TTS call before a batch; cap by `tts.max_requests`, not by a provider usage counter.
- Run `python tests/test_all.py` once; it must print `ALL TESTS PASSED`.

## Workflow per episode (run each step in the background; each is resumable)
1. **Write** `texts/epNN_plain.txt`: recap → story → cliffhanger; blank line between paragraphs; mood tag
   `[calm]` etc. at paragraph start; no stage words on their own line; ~3,600 words per 30 min. Check
   timeline arithmetic and character facts against earlier episodes before moving on.
2. **diac**: `python -m fa_podcast.pipeline CFG NN diac`. A block that changes the text is rejected and retried
   with the next model. Best harakat models measured: GPT-6 Astra/Sol > Claude Sonnet > Haiku.
3. **check**: `... CFG NN check`. Read `epNN_check_report.json`:
   - `replaced`: dictionary corrections (spot-check a few);
   - `homograph_flag`: decide by context, put the answer in `dict/lexicon.json` if it recurs;
   - `unknown`: run `python -m fa_podcast.fill_gaps CFG --from-report REPORT`, then rebuild the dict.
   Use `python fa_podcast/fa_dehkhoda.py WORD` for single-word doubts (never bulk-scrape).
4. **tts**: `... CFG NN tts`. Exits non-zero if any chunk is missing; rerun to finish.
5. **mix**: `... CFG NN mix`. Refuses to mix with missing chunks. Check the printed narration abs-peak count
   (single digits = clean). Deliver `epNN_light.mp3` to messengers (full mp3 ~30 MB may time out).
6. Report honestly: length, chunk count, that you have NOT listened, credits line for CC BY music.

## When the listener reports a misread word
- Treat it as global: fix every form in every episode text, add the confirmed spelling to `dict/lexicon.json`,
  rebuild `fa_dict.json`, re-run `check` → `tts` (only changed chunks regenerate) → `mix`.
- If the listener corrects YOUR correction (e.g. «غرش» needs shadda), revert at once and record it.
- If they say "fix words only", edit text + lexicon and do not call TTS.
- Word boundaries: use Persian letter classes; `،` `؛` `؟` are inside U+0600–U+06FF.
- Never pick a "canonical" spelling by majority or guess; only from the listener or a dictionary source.

## Known traps
- The tested TTS gateway's WAVs carry an extra header + metadata → loud noise at chunk joins unless repaired
  (`Episode.clean_wav`, applied automatically).
- The LLM may append a question or reflow lines; the text-intact check catches it.
- Some gateways stream SSE even with `stream:false`; `http_json` handles both.
