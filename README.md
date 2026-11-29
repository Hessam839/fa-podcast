# fa-podcast

Persian text → fully diacritized text → TTS → mixed podcast episode, with a **117k-word Persian
pronunciation dictionary** that corrects the LLM's harakat before the text reaches the speech model.

Built for long audio serials listened to by ear (e.g. while driving). Every stage is a plain Python
script that an agent harness (Claude Code, Hermes, Codex, …) can run step by step. No GPU needed.

```
plain text ──LLM harakat──▶ raw ──dictionary check──▶ final ──TTS chunks──▶ WAVs ──mix──▶ episode.mp3
 (tags kept)   (verified:    (fa_dict + listener     (report of     (only changed   (intro, bed,
               text intact)   lexicon + rules)        flagged words)  chunks redone)  outro, loudnorm)
```

## Install

Python ≥ 3.10, `curl`, `ffmpeg`/`ffprobe` on PATH. No pip packages needed at runtime.
To rebuild the dictionary from sources you need `pyarrow` once (see "Rebuild the dictionary").

## Quick start

```bash
cp examples/config.example.json my/podcast.json      # edit endpoints, models, voice, music, paths
export LLM_API_KEY=...  TTS_API_KEY=...               # names are set in the config (key_env)
# write my/texts/ep01_plain.txt  (see "Writing the text")
python -m fa_podcast.pipeline my/podcast.json 01 diac    # LLM harakat
python -m fa_podcast.pipeline my/podcast.json 01 check   # dictionary pass + report
python -m fa_podcast.pipeline my/podcast.json 01 tts     # speech
python -m fa_podcast.pipeline my/podcast.json 01 verify  # optional ASR check of lexicon words
python -m fa_podcast.pipeline my/podcast.json 01 mix     # final mp3 + light mp3
python tests/test_all.py                                 # regression tests (offline)
```

Run long steps in the background; a 30-minute episode is about 37 TTS chunks.

## The dictionary (`dict/fa_dict.json`)

| priority | source | licence | role |
|---|---|---|---|
| 1 | `dict/lexicon.json` | yours | spellings a **listener confirmed by ear**; always win |
| 2 | [KaamelDict](https://huggingface.co/datasets/MahtaFetrat/KaamelDict) (116,629 words) | GPL | phonemes, POS, homograph probabilities |
| 3 | [persian_word_vowels_pronunciations](https://huggingface.co/datasets/developer-ninja/persian_word_vowels_pronunciations) (53k) | Apache-2.0 | fills KaamelDict gaps |
| 4 | [HomoRich](https://huggingface.co/datasets/MahtaFetrat/HomoRich-G2P-Persian) | CC0 | list of true homographs |
| 5 | `dict/gap_fill.json` | — | LLM-supplied **phonemes** for words no source covers (unverified) |
| manual | Dehkhoda via abadis.ir (`fa_dehkhoda.py`) | site terms | one-word lookups to settle flagged words; never bulk-scraped |

Phonemes are turned into Arabic-script harakat by `fa_harakat.py` (search-based aligner: short vowels → َ ِ ُ,
doubled consonants → ّ, silent final «ه», «خوا», hiatus «یا», tanwin «اً»). Coverage: 112k of 117k words
aligned; the rest come from gap fill or the lexicon.

**Licence:** GPL-3.0 for the whole repository (code and dictionary), matching KaamelDict. See `SOURCES.md`.

### How the check stage decides, per word

| lookup status | action |
|---|---|
| `user` | replace with the listener-verified spelling |
| `dict` / `morph` / `llm` | replace (stem from dictionary + known suffix/prefix; LLM's ezafe kasra kept) |
| `homograph` | keep the LLM's choice if it is one of the dictionary's options, else **flag** |
| `unknown` | keep the LLM's form, **flag** |

Then context rules (`rules.py`) settle frequent homographs: «نه» → نَه (not «نُه» nine), «یک» → یِک,
«ده» → دَه before a counted noun (سال، تا، روز…), else دِه (village).

The report `epNN_check_report.json` lists `replaced`, `homograph_flag` and `unknown` words with counts.
Review flagged words with `python fa_podcast/fa_dehkhoda.py <word>` and add confirmed spellings to
`lexicon.json`, then rebuild the dictionary.

### Rebuild the dictionary

```bash
mkdir cache && cd cache
curl -L -o KaamelDict.csv https://huggingface.co/datasets/MahtaFetrat/KaamelDict/resolve/main/KaamelDict.csv
curl -L -o wv.arrow https://huggingface.co/datasets/developer-ninja/persian_word_vowels_pronunciations/resolve/main/word_vowels/data-00000-of-00001.arrow
curl -L -o homorich.parquet https://huggingface.co/datasets/MahtaFetrat/HomoRich-G2P-Persian/resolve/main/data/train-01.parquet
python -m venv v && v/bin/pip install pyarrow           # Windows: v\Scripts\pip
v/bin/python - <<'EOF'
import pyarrow as pa, pyarrow.parquet as pq, json
json.dump(pa.ipc.open_stream(open('wv.arrow','rb')).read_all().to_pylist(), open('wv.json','w',encoding='utf8'), ensure_ascii=False)
h = pq.read_table('homorich.parquet', columns=['Homograph Grapheme']).column(0).to_pylist()
json.dump(sorted({x for x in h if x}), open('homographs.json','w',encoding='utf8'), ensure_ascii=False)
EOF
cd .. && python fa_podcast/build_fa_dict.py cache dict/fa_dict.json dict/lexicon.json
python -m fa_podcast.fill_gaps my/podcast.json            # optional: LLM phonemes for remaining gaps
python fa_podcast/build_fa_dict.py cache dict/fa_dict.json dict/lexicon.json
```

Verify downloads by size (KaamelDict ≈ 9.5 MB, HomoRich parquet ≈ 66 MB) on slow links; resume with `curl -C -`.

## Writing the text (`epNN_plain.txt`)

- Paragraphs separated by a blank line; chunks never split a paragraph.
- Mood tags in square brackets at paragraph start: `[calm] [serious] [whispers] [softly] [laughs] [dry]
  [sighs] [determined] [urgently]`. The TTS acts on them and does not read them.
- **Never** write stage words as their own line (`سکوت.`, `مکث.`): the TTS reads them aloud. Use a
  paragraph break for a pause.
- Start each episode with a short recap, end with a cliffhanger.
- Words ↔ minutes: about **3,600 Persian words ≈ 30 min** of narration (Gemini Puck voice).

## TTS notes

- Any OpenAI-compatible `/audio/speech` endpoint; tested with `gemini-3.8-flash-tts`, voice `Puck`, `wav`
  (that model rejects mp3).
- That gateway returns **WAV-inside-WAV plus a trailing metadata chunk**. Concatenated raw, the extra bytes are
  a loud burst of noise at every chunk boundary (~every 45 s). `Episode.clean_wav` repairs every chunk;
  `mix` prints the narration's abs-peak sample count (single digits = clean, thousands = corrupted).
- `made.json` records the exact text of each WAV, so after a pronunciation fix only changed chunks are
  regenerated.
- Cap requests by count (`max_requests`), not by the provider's usage counter: counters can be shared
  across tools and are not always in dollars.

## Pronunciation QA loop (listener reports a misread word)

1. Find every form of the word in all episodes (harakat-insensitive, whole-word regex over letters only:
   `،` `؛` `؟` sit inside U+0600–U+06FF, so `[\u0600-\u06FF]` is the wrong boundary class).
2. Add the confirmed spelling to `dict/lexicon.json`; rebuild `fa_dict.json`.
3. Re-run `check` then `tts` (only changed chunks) then `mix`.
4. If the TTS ignores the vowel, test 2–3 spellings (plain, sukun, shadda) on one sentence first.
5. Never "normalise" a word by majority vote without a source: a guessed canon once flipped six correct words.

## Layout

```
fa_podcast/
  pipeline.py      diac | check | tts | mix   (config-driven)
  fa_harakat.py    phonemes → harakat aligner (+ self-test)
  fa_lookup.py     dictionary lookup with suffix/prefix morphology
  fa_check.py      merge LLM harakat with dictionary; report
  rules.py         context rules for نه / یک / ده (+ self-test)
  build_fa_dict.py merge sources → dict/fa_dict.json
  fill_gaps.py     LLM phonemes for words no source covers
  fa_dehkhoda.py   single-word Dehkhoda hint (manual review only)
dict/  fa_dict.json, lexicon.json, gap_fill.json
examples/config.example.json
tests/test_all.py
SKILL.md          short agent entry point
agent-skills/     full portable skills (pipeline + serial writing) — see agent-skills/README.md
tools/            spell_probe.py, tts_ab.py (TTS spelling A/B tests), upload_release.sh (GitHub delivery)
```
