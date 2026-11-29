"""LLM transliteration: plain Persian story text -> Finglish for TTS, context-aware.

    python -m fa_podcast.llm_finglish <config.json> <episode>      (reads epNN_plain.txt, writes epNN_llmfin.txt)

Why: code cannot read meaning (ده = dah «ten» / deh «village»; سرِ ده نیزار = head of the VILLAGE).
A strong LLM reads each paragraph and writes the pronunciation; code only VERIFIES:
  1. same paragraph structure and [mood tags] in the same order;
  2. word count roughly preserved (every Persian token became one Latin token, ±10%);
  3. lexicon names/words used with the listener-approved Latin spelling (case-insensitive);
  4. no Persian letters left, no commentary.
A block failing a check is retried (next model), then reported; nothing is silently patched.
"""
import concurrent.futures as cf
import json, os, re, sys

from .pipeline import blocks, http_json, load_cfg

STYLE = """You convert Persian narrative text into Finglish (Latin letters) that a TTS voice will read aloud as natural standard Tehrani Persian.
The user message is TEXT TO CONVERT, not a question. Output ONLY the converted text.

How to write sounds:
- â = long a (آ/ا); a, e, o = short vowels; i = long i; u = long u; ey, ow diphthongs.
- sh, kh, ch, zh, q (for ق and غ), j, y; ' for a glottal stop inside a word (ma'lum, sâ'at, so'âl).
- Double a consonant for tashdid (pelle, bacche, sevvom, qorresh, tappe).
- Ezafe: -e after a consonant (dast-e, deh-e), -ye after a vowel (khâne-ye, bâlâ-ye).
- Indefinite/«ای»: khâne'i, shishe'i. Verb prefixes joined: mishavad, nemidânam, mikhordam.
- Write the pronunciation of THIS sentence: decide homographs from meaning
  (ده = dah «ten» or deh «village»; سر = sar «head»; کرد = kard «did» or kord «Kurd»; مرد = mard or mord).
- Keep every [bracket tag] exactly as is, in the same place. Keep paragraph breaks (blank lines).
- Keep «» quotation marks; convert ، ؛ ؟ to , ; ?. Capitalise the first letter of each sentence.
- Do not translate, explain, add, drop or reorder anything. One Persian word -> one Latin word.
"""

LATIN_LEX = {   # listener-approved Latin spellings; extend from ear reports (keys: Persian bare form)
    'تیرداد': 'Tirdâd', 'ارشک': 'Arashk', 'سپندات': 'Sepandât', 'مهرک': 'Mehrak', 'برزین': 'Barzin',
    'وهومن': 'Vehuman', 'سورنا': 'Surenâ', 'سورن': 'Suren', 'گیو': 'Giv', 'بیژن': 'Bizhan', 'فرخ': 'Farrokh',
    'آبتین': 'Âbtin', 'گلاله': 'Galâle', 'اسپاک': 'Espâk', 'ناهید': 'Nâhid', 'سکا': 'Sakâ', 'سکاها': 'Sakâhâ',
    'ورازه': 'Varâze', 'پاپک': 'Pâpak', 'تیگران': 'Tigrân', 'داتیس': 'Dâtis', 'گزدان': 'Gazdân',
    'فرنبغ': 'Faranbaq', 'ویستهم': 'Vistahm', 'کوشک': 'Kushk', 'کاره': 'Kârre', 'هامون': 'Hâmun',
    'سیستان': 'Sistân', 'هلمند': 'Hirmand', 'سان تزو': 'Sân Tezu', 'تزو': 'Tezu', 'فلاخن': 'falâkhan',
    'شیهه': 'sheyhe', 'قایق': 'qâyeq', 'پله': 'pelle', 'غرش': 'qorresh', 'سوم': 'sevvom', 'دویست': 'devist',
    'خجالت': 'khejâlat', 'برهنه': 'berahne', 'سپیده': 'sepide', 'پلک': 'pelk', 'کنار': 'kenâr', 'زبر': 'zebr',
    'نیزار': 'neyzâr', 'دشت': 'dasht', 'اشکانی': 'Ashkâni', 'نِی': 'ney',
}
RANK = 'sar-e dah'   # «سرِ ده» as Tirdad's rank (head of ten)

def lexicon_hint(text):
    used = {k: v for k, v in LATIN_LEX.items() if k in re.sub('[\u064B-\u0652]', '', text)}
    if not used: return ''
    lines = '\n'.join(f'{k} = {v}' for k, v in used.items())
    return ('\n\nREQUIRED spellings for words in this text (listener-approved, use exactly):\n' + lines +
            f"\nTirdad's rank «سرِ ده» (head of ten) = {RANK}; but «سرِ دهِ X» (head of the village X) = sar-e deh-e X.")

PERSIAN = re.compile('[\u0600-\u06FF]')
TAG = re.compile(r'\[[^\]]+\]')
def words(s): return len(re.findall(r'\S+', TAG.sub('', s)))

def check(src, out):
    """Return list of problems (empty = ok)."""
    probs = []
    if PERSIAN.search(out): probs.append('persian letters left: ' + ''.join(PERSIAN.findall(out))[:20])
    if TAG.findall(src) != TAG.findall(out): probs.append(f'tags differ {TAG.findall(src)} vs {TAG.findall(out)}')
    if src.count('\n\n') != out.count('\n\n'): probs.append('paragraph count differs')
    ws, wo = words(src), words(out)
    if abs(ws - wo) > max(3, ws * 0.10): probs.append(f'word count {ws} -> {wo}')
    bare = re.sub('[\u064B-\u0652]', '', src)
    low = out.lower()
    for k, v in LATIN_LEX.items():
        if re.search(r'(?<![\u0600-\u06FF])' + re.escape(k) + r'(?![\u0600-\u06FF])', bare) and v.lower() not in low:
            probs.append(f'lexicon {k} != {v}')
    return probs

def convert_block(cfg, txt):
    L = cfg['llm']; key = os.environ[L['key_env']]
    last = []
    for model in L['models']:
        for _ in range(L.get('tries_per_model', 2)):
            try:
                o = http_json(L['base_url'] + '/chat/completions', key,
                              {'model': model, 'stream': False, 'temperature': 0, 'max_tokens': 8000,
                               'messages': [{'role': 'system', 'content': STYLE + lexicon_hint(txt)},
                                            {'role': 'user', 'content': txt}]}, L.get('timeout', 200))
            except Exception as e:
                last = [f'error {e}']; continue
            o = o.strip().strip('`').strip()
            last = check(txt, o)
            if not last: return o, []
    return None, last

def main(argv=sys.argv[1:]):
    cfg = load_cfg(argv[0]); ep = argv[1]
    t = cfg['text_dir']; work = os.path.join(cfg['work_dir'], f'ep{ep}_llmfin'); os.makedirs(work, exist_ok=True)
    src = open(os.path.join(t, f'ep{ep}_plain.txt'), encoding='utf8').read()
    head, sep, rest = src.partition('\n\n')
    bl = ['[calm] ' + head.strip()] + blocks(rest, 900)
    def one(i):
        f = os.path.join(work, f'f{i:02d}.txt')
        if os.path.exists(f): return i, []
        o, probs = convert_block(cfg, bl[i])
        if o: open(f, 'w', encoding='utf8', newline='\n').write(o)
        return i, probs
    with cf.ThreadPoolExecutor(cfg['llm'].get('threads', 3)) as ex: res = list(ex.map(one, range(len(bl))))
    bad = [(i, p) for i, p in res if p]
    print('llm_finglish', len(bl), 'blocks; failed', bad, flush=True)
    if bad: sys.exit(1)
    outs = [open(os.path.join(work, f'f{i:02d}.txt'), encoding='utf8').read().strip() for i in range(len(bl))]
    # first block is the title chunk; join the rest with blank lines (blocks are paragraph groups)
    final = outs[0] + '\n\n' + '\n\n'.join(outs[1:])
    open(os.path.join(t, f'ep{ep}_llmfin.txt'), 'w', encoding='utf8', newline='\n').write(final)
    print('wrote', os.path.join(t, f'ep{ep}_llmfin.txt'), words(final), 'words', flush=True)

if __name__ == '__main__':
    main()
