---
name: persian-audio-podcast
description: Use when turning Persian text into a TTS podcast episode with correct pronunciation.
version: 0.2.0
license: GPL-3.0
metadata:
  tags: [persian, farsi, tts, podcast, diacritics, harakat, g2p]
  related_skills: [original-serial-writing]
---

# Persian text → podcast (fa-podcast)

## When to Use
- Persian narration of text the user owns or may use: harakat, pronunciation fixes reported by ear, TTS, mixing.
- A listener reports a misread Persian word in generated audio.

Package root = the repo that contains this folder (`fa_podcast/`, `dict/`, `tests/`, `tools/`). Read `README.md` first.

## Setup
- Python ≥ 3.10, `curl`, `ffmpeg`/`ffprobe` on PATH; no pip packages at runtime.
- Copy `examples/config.example.json` → your `podcast.json`. Set:
  - `llm`: OpenAI-compatible chat endpoint + models for harakat (best measured: a strong GPT-class model; keep a fallback).
  - `tts`: OpenAI-compatible `/audio/speech` endpoint, model, voice (tested: `gemini-3.8-flash-tts`, voice `Puck`, wav only).
  - `asr` (optional): `/audio/transcriptions` model for the `verify` step.
  - `lexicon_path`, `dict_path`, music files, folders, `credits`.
- Keys live in env vars named by `key_env` (never in config, chat, or the repo).
- `python tests/test_all.py` must print `ALL TESTS PASSED`.

## Per episode (run each step in the background; all steps resumable)
```bash
python -m fa_podcast.pipeline CFG NN diac    # LLM harakat, context-aware, lexicon in prompt
python -m fa_podcast.pipeline CFG NN check   # dictionary pass + report (rules only REPORT)
python -m fa_podcast.pipeline CFG NN tts     # only changed chunks; WAV repair; runaway guard
python -m fa_podcast.pipeline CFG NN verify  # optional ASR check of lexicon words
python -m fa_podcast.pipeline CFG NN mix     # out/epNN.mp3 (+ _light.mp3)
```
Input: `epNN_plain.txt` written per `original-serial-writing` (author marks only ambiguous words).

## How pronunciation is decided (in priority order)
1. **Author marks** in the plain text (ambiguous words: دَه/دِه، سَر/سِر، rank «سرِ دَه‌نَفَر», names). The LLM must keep them mark-for-mark (`keeps_author_marks`); a final ezafe kasra alone is NOT an author mark; tanwin «اً» is spelling, not a mark.
2. **LLM harakat** for everything else, by sentence meaning; the listener lexicon for words in the block is injected into the prompt as REQUIRED spellings, plus `_context` lines.
3. **Dictionary** (`dict/fa_dict.json`, 117k words) replaces only words with one reading; homographs and inflected words are reported, never forced.
4. **Code rules** (`rules.py`: نه، یک، ده) only report disagreements. Code cannot read meaning («سرِ دهِ نیزار» = head of the village was once rewritten to «سرِ دَه»).

## Listener reports a misread word
1. Is the text wrong or is the TTS ignoring correct harakat? grep `epNN_diac.txt` first.
2. Text wrong → fix every form in every episode (letter-class word boundaries: `، ؛ ؟` sit inside U+0600–U+06FF), add the spelling to the lexicon, rebuild the dictionary, `check → tts → mix` (only changed chunks rebuild).
3. Text right, TTS wrong → `tools/spell_probe.py`: 2–5 spellings in one sentence repeating the word; listener picks. Fixes that worked: final sukun (گیوْ), unambiguous rewording (rank «سرِ ده» → «سرِ ده‌نفر»).
4. Never pick a "canonical" spelling by majority vote or guess.
5. "Fix words only" from the listener → edit text + lexicon, do not call TTS.

## Traps (each cost a rebuild)
- Gemini TTS WAV = WAV-inside-WAV + trailing metadata → loud noise at chunk joins unless repaired (automatic).
- Gemini TTS can run on (8 min for 113 words) on a first chunk where the untagged title is glued to the recap → `tts.title_chunk: true`; chunks > 1 s/word are rejected and refused at mix.
- TTS is non-deterministic: the same correct text may be misread once in a dozen chunks.
- Latin/Finglish input was WORSE than harakat for this TTS (reads Latin `a` as «آ»: Barzin → «بارزین»), IPA worse still. Stay with Persian script.
- Off-the-shelf Whisper mis-writes Persian names (ارشک→عرشک، وهومن→بهومن، سوم→ثوم) → it is a poor judge of names; use `verify` only for common words, the listener's ear for the rest.
- Stage words on their own line («سکوت.») are read aloud; `diac` refuses them.
- LLM gateways may hit 429 usage limits mid-batch; retry after the reset time in the error.
- Large files over a slow messenger link time out; deliver via a release/file host instead of splitting or lowering quality.

See `references/pipeline-lessons.md` for measured numbers and the decision history.
