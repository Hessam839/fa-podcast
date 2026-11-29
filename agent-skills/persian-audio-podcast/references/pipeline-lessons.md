# Measured lessons (fa-podcast, 22 episodes)

## Harakat models (21 listener-verified words, 2 runs each)
| model family | correct | text intact |
|---|---|---|
| GPT-6 class (Astra/Sol) | 15-17 | yes |
| Claude Sonnet-class | 13-15 | often rewrote text |
| small/fast models | 0-5 | n/a |

## Script for TTS input (same 3 sentences, 6 samples each, Whisper + ear)
| input | «برزین» right | «دشت» right | rank «سرِ دَه» |
|---|---|---|---|
| Persian + harakat | 6/6 | 6/6 | right (by ear) |
| Finglish | 1/6 | 5/6 | right |
| Finglish with æ | - | - | wrong |
| IPA | names wrong | - | - |

## Pipeline numbers
- ~3,600 Persian words ≈ 30 min narration (Gemini Puck). Estimate: words × 29.2 / 3431.
- ~700-char chunks ≈ 37 per episode; ~0.5 s silence between chunks.
- After author-marks + lexicon-in-prompt, dictionary replacements dropped from ~170 to ~60-90 per episode.
- Noise check: narration abs-peak samples single/double digits = clean; thousands = corrupted WAV joins.

## Decision history (why the design is what it is)
1. Code rules for homographs → wrong on meaning → now report-only.
2. Code Finglish → letter-by-letter, blind to context → dropped.
3. LLM Finglish (context-aware) → text right, TTS misread Latin → dropped.
4. Persian + harakat with author marks on ambiguous words + lexicon in the LLM prompt → kept.
5. ASR verify → useful for common words only.
