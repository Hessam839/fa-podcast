"""Fill dictionary gaps: words with phonemes we could not align, or words seen in texts but missing.

python -m fa_podcast.fill_gaps <config.json> [--from-report report.json] [--limit N]

Order of sources for each gap word (stop at the first that yields an aligned spelling):
  1. Dictionary phonemes re-tried with morphology split (stem + suffix) via fa_lookup.
  2. LLM (config 'llm', e.g. Sepano Astra): asked for the PHONEMES in the KaamelDict alphabet, not for harakat;
     the answer is then aligned with fa_harakat. Words whose answer does not align are left for a human.
  3. Dehkhoda hint (fa_dehkhoda) is printed for words still unresolved; a human/agent confirms and writes the
     final spelling to lexicon.json.
Results go to dict/gap_fill.json (word -> {"form", "ph", "src":"llm"}); build_fa_dict picks it up next build.
LLM answers are NOT listener-verified: they rank below the dictionary and the lexicon.
"""
import json, os, re, sys
from .fa_harakat import harakat, canon
from .fa_lookup import Dict
from .pipeline import load_cfg, http_json

PROMPT = ("Give the standard Tehrani Persian pronunciation of each word as phonemes in this alphabet: "
          "a e o (short), A i u (long), ? (glottal stop), and consonants b p t s j C(=ch) h x d z r Z(=zh) S(=sh) q "
          "f k g l m n v y. Double a letter for gemination. One line per word: <word>\\t<phonemes>. No other text.")

def ask(cfg, words):
    L = cfg['llm']; key = os.environ[L['key_env']]
    txt = http_json(L['base_url'] + '/chat/completions', key,
                    {'model': L['models'][0], 'stream': False, 'temperature': 0, 'max_tokens': 4000,
                     'messages': [{'role': 'system', 'content': PROMPT}, {'role': 'user', 'content': '\n'.join(words)}]},
                    L.get('timeout', 200))
    out = {}
    for line in txt.splitlines():
        if '\t' in line:
            w, p = line.split('\t', 1); out[w.strip()] = re.sub(r'[^aeoAiu?bptsjChxdzrZSqfkglmnvy]', '', p)
    return out

def main(argv=sys.argv[1:]):
    cfg = load_cfg(argv[0]); d = Dict(cfg['dict_path'])
    gp = os.path.join(os.path.dirname(cfg['dict_path']), 'gap_fill.json')
    gaps = json.load(open(gp, encoding='utf8')) if os.path.exists(gp) else {}
    words = []
    if '--from-report' in argv:
        rep = json.load(open(argv[argv.index('--from-report') + 1], encoding='utf8'))
        words = [re.sub('[\u064B-\u0652]', '', w).strip('،.؛؟!»«') for w in rep.get('unknown', {})]
    else:
        words = [w for w, e in d.d.items() if not any(e.get('forms') or [])]
    limit = int(argv[argv.index('--limit') + 1]) if '--limit' in argv else 400
    todo = [w for w in dict.fromkeys(words) if w and w not in gaps and d.lookup(w)['status'] == 'unknown'][:limit]
    print('gap words to resolve:', len(todo), flush=True)
    for k in range(0, len(todo), 40):
        batch = todo[k:k+40]
        try: ans = ask(cfg, batch)
        except Exception as e: print('llm error', e); continue
        for w in batch:
            p = ans.get(w)
            f = harakat(w, p) if p else None
            if f: gaps[w] = {'form': canon(f), 'ph': p, 'src': 'llm'}
        json.dump(gaps, open(gp, 'w', encoding='utf8'), ensure_ascii=False, indent=0)
        print(f'{min(k+40, len(todo))}/{len(todo)} resolved so far {len(gaps)}', flush=True)
    left = [w for w in todo if w not in gaps]
    print('unresolved (check with fa_dehkhoda, then lexicon.json):', left[:80])

if __name__ == '__main__':
    main()
