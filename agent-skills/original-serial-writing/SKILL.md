---
name: original-serial-writing
description: Use when writing a long original audio serial (podcast novel) in Persian for TTS.
version: 0.1.0
license: GPL-3.0
metadata:
  tags: [persian, fiction, serial, podcast, writing]
  related_skills: [persian-audio-podcast]
---

# Writing an original audio serial (Persian, for TTS)

## When to Use
The user wants a long, listenable serial (an original story or their own premise), not a copy of an existing work.

## Gate: copyright
- In-copyright novels/manga: no full text, full translation, full read-aloud, or "rewrite with renamed names and same plot". Offer instead: an original story in the same genre, public-domain works, or summaries.
- A premise the user supplies is theirs: write it in full, never reuse it elsewhere.

## Before episode 1
- Agree tone, length per episode (~30 min ≈ 3,600 Persian words), and how fast the plot moves (long serials: slow).
- Write a story bible + arc plan file (`templates/bible.md`): fixed premise, characters with exact name spellings, assets, arc per 4-10 episodes, hard rules (ages by season, history sanity).

## Each episode
- First line: `<Series>. قسمتِ <ordinal>: <title>.`; recap paragraph; `حالا، ادامه‌ی ماجرا.`; ... ; last line `[calm] ادامه دارد.`
- Blank line between paragraphs; most paragraphs start with one mood tag: `[calm] [serious] [whispers] [softly] [laughs] [dry] [sighs] [determined] [urgently] [quietly]`.
- Never a stage word alone as a paragraph («سکوت.» «مکث.»): TTS reads it.
- Speech verb before the quote: «ارشک گفت: «...»».
- **Author harakat (only where meaning decides):** دَه (ten) / دِه (village), سَر/سِر when ambiguous, ranks and titles written unambiguously (e.g. «سرِ ده‌نفر»), new names once with harakat. Leave the rest bare; the pipeline vocalises it.
- Continuity: anything the reborn hero "knows" must be learned on the page; check timeline arithmetic; recap must match the previous ending.
- Self-check: word count (regex over tag-free text), allowed tags only, no stage-only paragraph, no bare ambiguous «ده».

## Delegating to sub-agents
- 3-4 episodes per sub-agent, sequentially (each round reads the previous two episodes + the bible).
- Pass the format rules verbatim and require the self-check numbers in the reply.
- Review every file yourself before TTS (tags, stage lines, recap, plan deviations). If a sub-agent drifts from the arc, adjust the next round's brief instead of rewriting.
