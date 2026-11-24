"""Build the merged Persian pronunciation dictionary `fa_dict.json`.

Sources (all downloaded once into a cache dir; see SOURCES.md):
  1. user overrides      lexicon.json (ear-verified by the listener; highest priority)
  2. KaamelDict          HF MahtaFetrat/KaamelDict (GPL; 116k words; multi-pronunciation + POS)
  3. word-vowels         HF developer-ninja/persian_word_vowels_pronunciations (Apache-2.0; 54k)
  4. HomoRich            HF MahtaFetrat/HomoRich-G2P-Persian (CC0) -> list of true homographs
Output entry:  word -> {"forms":[harakat strings], "ph":[phonemes], "pos":[...], "src":"user|kaamel|vowels",
                        "homograph":bool, "nodiff":bool}
usage: python build_fa_dict.py <cache_dir> <out.json> [lexicon.json]
"""
import csv, json, sys, ast, os, re
try:
    from .fa_harakat import harakat, canon
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from fa_harakat import harakat, canon   # noqa: E402
csv.field_size_limit(10**8)
CACHE, OUT = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else (os.environ.get('FA_CACHE', 'cache'), 'dict/fa_dict.json')
D = re.compile('[\u064B-\u0652]')
def bare(w): return D.sub('', w).replace('ي', 'ی').replace('ك', 'ک')

out = {}
stats = {'kaamel': 0, 'kaamel_aligned': 0, 'vowels': 0, 'vowels_aligned': 0, 'user': 0}

# 2. KaamelDict
for row in csv.DictReader(open(os.path.join(CACHE, 'KaamelDict.csv'), encoding='utf8')):
    w = bare(row['grapheme'].strip())
    if not w: continue
    try: phs = [''.join(p) for p in ast.literal_eval(row['phoneme'])]
    except Exception: continue
    try: pos = ast.literal_eval(row['POS']) if row['POS'] else []
    except Exception: pos = []
    try: prob = ast.literal_eval(row['prob']) if row['prob'] else []
    except Exception: prob = []
    forms = [harakat(w, p) for p in phs]
    stats['kaamel'] += 1; stats['kaamel_aligned'] += all(forms)
    # collapse forms that differ only by a trailing ezafe kasra (مِثل / مِثلِ are one word)
    core = [canon(re.sub('\u0650$', '', f)) if f else None for f in forms]
    uniq = list(dict.fromkeys(c for c in core if c))
    out[w] = {'forms': uniq or forms, 'ph': phs, 'pos': pos, 'prob': prob, 'src': 'kaamel',
              'nodiff': row['nodiff'] == 'True', 'homograph': len(uniq) > 1 and row['nodiff'] != 'True'}

# 3. word-vowels (fills gaps; if Kaamel failed to align, try these phonemes)
vw = json.load(open(os.path.join(CACHE, 'wv.json'), encoding='utf8'))
byw = {}
for r in vw: byw.setdefault(bare(r['writing']), []).append(r['vowels'])
for w, phs in byw.items():
    if not re.fullmatch('[\u0600-\u06FF\u200c]+', w): continue
    phs = list(dict.fromkeys(phs)); forms = [harakat(w, p) for p in phs]
    stats['vowels'] += 1; stats['vowels_aligned'] += all(forms)
    e = out.get(w)
    if e is None:
        out[w] = {'forms': forms, 'ph': phs, 'pos': [], 'src': 'vowels', 'nodiff': False, 'homograph': len(phs) > 1}
    elif not any(e['forms']) and any(forms):
        e['forms'], e['ph'], e['src'] = forms, phs, 'vowels'
    else:   # second opinion: readings the other source lists (used to accept an LLM choice, never to override)
        alt = [f for f in forms if f and canon(re.sub('\u0650$', '', f)) not in e['forms']]
        if alt: e['alt_forms'] = alt

# 4. HomoRich homograph list (sentence-level data stays in cache; we only mark words)
hp = os.path.join(CACHE, 'homographs.json')
if os.path.exists(hp):
    for w in json.load(open(hp, encoding='utf8')):
        if bare(w) in out: out[bare(w)]['homograph'] = True

# 5. LLM gap fill (unverified; only where nothing else gave a spelling)
gp = os.path.join(os.path.dirname(OUT) or '.', 'gap_fill.json')
stats['gap_fill'] = 0
if os.path.exists(gp):
    for w, g in json.load(open(gp, encoding='utf8')).items():
        e = out.get(w)
        if e is None or not any(e.get('forms') or []):
            out[w] = {**(e or {'pos': [], 'nodiff': False}), 'forms': [g['form']], 'ph': [g['ph']], 'src': 'llm', 'homograph': False}
            stats['gap_fill'] += 1

# 1. user overrides (ear-verified) win
LEXP = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(OUT) or '.', 'lexicon.json')
lex = json.load(open(LEXP, encoding='utf8')) if os.path.exists(LEXP) else {}
for k, v in lex.items():
    if k.startswith('_') or ' ' in k or '(' in k: continue
    w = bare(k); stats['user'] += 1
    out[w] = {**out.get(w, {'ph': [], 'pos': [], 'nodiff': False}), 'forms': [canon(v)], 'src': 'user', 'homograph': False}

json.dump(out, open(OUT, 'w', encoding='utf8'), ensure_ascii=False)
stats['total'] = len(out)
stats['with_form'] = sum(1 for e in out.values() if any(e['forms']))
stats['homographs'] = sum(1 for e in out.values() if e['homograph'])
print(json.dumps(stats))
