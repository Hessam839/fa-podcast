"""Diacritized Persian -> Finglish (Latin) for TTS.

Style (listener-approved sample «fin_2»):
  â = آ/ا (long a) ; i = ی (long) ; u = و (long) ; a e o = fatha kasra damma
  sh kh ch zh gh? -> q for ق/غ ; ' for ع/ء only between vowels ; ezafe = '-e' (dast-e) ; ZWNJ joins (mishavad)
  Persian punctuation -> Latin (، -> ,  ؟ -> ?  ؛ -> ;) ; «» kept ; [tags] kept.

Two sources per word, best first:
  1. dictionary phonemes (fa_dict.json 'ph', KaamelDict alphabet) when the word's vowels agree with the
     reviewed harakat text (so homograph choices made in review win);
  2. letter-by-letter transliteration of the reviewed harakat text itself.
`python -m fa_podcast.finglish in_diac.txt out.txt` ; run as a script for the self-test.
"""
import json, os, re, sys, unicodedata

HAR = '\u064B-\u0652'
FATHA, KASRA, DAMMA, SHADDA, SUKUN, TANWIN_A = '\u064E', '\u0650', '\u064F', '\u0651', '\u0652', '\u064B'
CONS = {'ب': 'b', 'پ': 'p', 'ت': 't', 'ط': 't', 'ث': 's', 'س': 's', 'ص': 's', 'ج': 'j', 'چ': 'ch',
        'ح': 'h', 'ه': 'h', 'خ': 'kh', 'د': 'd', 'ذ': 'z', 'ز': 'z', 'ض': 'z', 'ظ': 'z', 'ر': 'r',
        'ژ': 'zh', 'ش': 'sh', 'غ': 'q', 'ق': 'q', 'ف': 'f', 'ک': 'k', 'گ': 'g', 'ل': 'l', 'م': 'm',
        'ن': 'n', 'و': 'v', 'ی': 'y', 'ع': "'", 'ء': "'", 'ئ': "'", 'أ': "'", 'ؤ': "'"}
PH = {'A': 'â', 'C': 'ch', 'S': 'sh', 'Z': 'zh', 'x': 'kh', 'q': 'q', '?': "'", 'G': 'q', 'c': 'ch'}
PUNCT = {'،': ',', '؟': '?', '؛': ';', '٫': '.', '٬': ','}
VOW = set('aeoâiu')

def canon(s): return unicodedata.normalize('NFC', s)

def from_phonemes(ph):
    out = ''.join(PH.get(c, c) for c in ph)
    out = re.sub(r"^'", '', out)                 # word-initial glottal stop is not written
    return out

def translit(w):
    """Letter-by-letter from a diacritized word. Each base letter + its marks -> Latin."""
    w = canon(w).replace('ي', 'ی').replace('ك', 'ک')
    units = []                                     # (letter, marks)
    for ch in w:
        if '\u064B' <= ch <= '\u0652' and units: units[-1][1] += ch
        else: units.append([ch, ''])
    out = []
    n = len(units)
    def vowel(m): return 'a' if FATHA in m else 'e' if KASRA in m else 'o' if DAMMA in m else ''
    prev = ''                                      # last emitted char
    for k, (ch, m) in enumerate(units):
        first = k == 0 or units[k-1][0] in '\u200c -'
        last = k == n - 1 or units[k+1][0] in '\u200c -'
        v = vowel(m); sh = SHADDA in m
        if ch == '\u200c':
            if k + 1 < n and units[k+1][0] == 'ا' and prev == 'e': out.append("'"); prev = "'"   # خانه‌ام khâne'am
            else: out.append('')
            continue
        if ch == 'آ': out.append('â'); prev = 'â'; continue
        if ch in 'اأإ':
            if TANWIN_A in m: out.append('n' if prev == 'a' else 'an'); prev = 'n'; continue
            if first:
                if v: out.append(v); prev = v
                elif k + 1 < n and units[k+1][0] in 'یو' and not vowel(units[k+1][1]): pass   # ای / او
                else: out.append('â'); prev = 'â'
                continue
            out.append('â'); prev = 'â'; continue
        if ch == 'و':
            if v or sh:                                                     # consonant v (+ vowel)
                out.append(('vv' if sh else 'v') + v); prev = (v or 'v'); continue
            if k > 0 and units[k-1][0] == 'خ' and k + 1 < n and units[k+1][0] in 'اآی':
                continue                                                    # silent: خوا، خوی
            if first and last: out.append('va'); prev = 'a'; continue       # conjunction «و»
            if prev == 'o': continue                                        # damma already gives o
            if first: out.append('u' if units[0][0] == 'ا' else 'v'); prev = out[-1][-1]; continue
            if k == 1 and units[0][0] == 'ا': out.append('u'); prev = 'u'; continue  # او -> u
            if last and n == 2: out.append('o'); prev = 'o'; continue      # تو، دو -> to, do
            if k + 1 < n and units[k+1][0] in 'اآ': out.append('v'); prev = 'v'; continue   # کاروان kârvân
            out.append('u' if prev not in VOW else 'v'); prev = out[-1][-1]; continue
        if ch == 'ی':
            if sh and prev not in VOW:
                out.append('iyy' + v); prev = v or 'y'; continue                    # بَقیّه baqiyye
            if v or sh:
                out.append(('yy' if sh else 'y') + v); prev = (v or 'y'); continue
            if k == 1 and units[0][0] == 'ا': out.append('i'); prev = 'i'; continue   # ای -> i
            if first: out.append('y' if k + 1 < n and units[k+1][0] in 'اآو' else 'i'); prev = out[-1][-1]; continue
            if prev == 'e' and not last: out.append('y'); prev = 'y'; continue        # ey diphthong
            if prev in ('a', 'â', 'o', 'u') : out.append('y'); prev = 'y'; continue   # glide after vowel
            out.append('i'); prev = 'i'
            if k + 1 < n and units[k+1][0] == 'ا': out.append('y'); prev = 'y'         # بیا -> biyâ
            continue
        if ch == 'ه' and last and not v and not sh and prev in ('â', 'u') and n <= 4:
            out.append('h'); prev = 'h'; continue                             # راه râh، چاه châh
        if ch == 'ه' and last and not v and not sh:
            if prev in 'ae' and n <= 2 and units[0][0] in 'کچ':                # که ke، چه che
                continue
            if prev in 'ae' and n <= 2:                                       # دَه dah، دِه deh، نَه na
                out.append('' if (units[0][0] == 'ن' and prev == 'a') or units[0][0] == 'ب' else 'h'); continue
            if prev == 'a' and units[k-1][0] == 'د' and n >= 4: out.append('h'); prev = 'h'; continue  # چهاردَه، سیزدَه
            if prev in VOW: continue                                          # خانه khâne (vowel given)
            out.append('e'); prev = 'e'; continue                             # کوزه written w/o kasra
        c = CONS.get(ch)
        if c is None: out.append(ch); prev = ch[-1:]; continue
        if c == "'": c = '' if first else ("'" if prev not in VOW else "'")
        out.append(((c + c if len(c) == 1 else c[0] + c) if sh else c) + v); prev = (v or (c[-1:] if c else prev))
    return ''.join(out)

def translit_tail(t):
    """suffix after a known stem: «َش» -> ash, «ِشان» -> eshân, «َم» -> am"""
    return translit('ب' + t)[1:] if t else ''

_D = None
def load_dict(path=None):
    global _D
    if _D is None:
        path = path or os.environ.get('FA_DICT') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dict', 'fa_dict.json')
        _D = json.load(open(path, encoding='utf8')) if os.path.exists(path) else {}
    return _D

def short_vowels(s):
    return ''.join(c for c in s if c in 'aeo')

def harakat_vowels(w):
    m = {FATHA: 'a', KASRA: 'e', DAMMA: 'o'}
    return ''.join(m[c] for c in w if c in m)

def dict_phoneme(core):
    """Pick the dictionary pronunciation that agrees with the reviewed harakat (never override review)."""
    d = load_dict()
    bare = re.sub('[' + HAR + ']', '', core).replace('\u200c', '\u200c')
    e = d.get(bare) or d.get(bare.replace('\u200c', ''))
    if not e or not e.get('ph'): return None
    if e.get('src') == 'user':
        return None                                   # listener spelling: transliterate the reviewed form
    hv = harakat_vowels(core)
    phs = [p for p in e['ph'] if p]
    good = [p for p in phs if short_vowels(p.replace('?', '')).rstrip('e') .startswith(hv.rstrip('e')[:len(hv)]) or short_vowels(p).rstrip('e') == hv.rstrip('e')]
    exact = [p for p in phs if short_vowels(p).rstrip('ea') == hv.rstrip('ea')]
    if exact: return exact[0]
    if not hv and len(set(phs)) == 1: return phs[0]
    return None

def word_out(w, d=None):
    """w is one diacritized token without punctuation."""
    if w.endswith('ه' + KASRA) or w.endswith('ه' + KASRA * 2):
        base = translit(w[:-1].rstrip(KASRA))
        # silent final h (خانه khâne) -> khâne-ye ; consonant h (دِه deh, راه râh, کوه kuh) -> deh-e
        return base + ('-e' if base.endswith('h') else '-ye')
    core = w.rstrip(KASRA) if w.endswith(KASRA) and not w.endswith(SHADDA + KASRA) else w
    ezafe = core != w
    # ponytail: transliterate the reviewed harakat text only; dictionary phonemes disagreed on homographs (سر، و).
    bare = re.sub('[' + HAR + ']', '', core)
    m_ = re.match('(نمی|می|ن|ب)\u200c?(?=خورد|خور)', bare)
    if m_:
        pre = {'نمی': 'nemi', 'می': 'mi', 'ن': 'na', 'ب': 'be'}[m_.group(1)]
        k = 0; cnt = 0
        while k < len(core) and cnt < len(m_.group(0)):
            if not ('\u064B' <= core[k] <= '\u0652'): cnt += 1
            k += 1
        while k < len(core) and '\u064B' <= core[k] <= '\u0652': k += 1
        tail = re.sub('^خو[\u064B-\u0652]*ر', '', core[k:])
        r = pre + 'khor' + (translit('ب' + tail)[1:] if tail else '')
        if ezafe: r += '-e'
        return r
    for stem, lat in O_WORDS.items():
        if bare == stem or (bare.startswith(stem) and stem in ('خود', 'خورد', 'خوش') and not bare.startswith('خودن')):
            rest = core[len(core) - len(core.lstrip()):]
            # transliterate the suffix part from the diacritized word after the stem's letters
            k = 0; cnt = 0
            while k < len(core) and cnt < len(stem):
                if not ('\u064B' <= core[k] <= '\u0652'): cnt += 1
                k += 1
            marks = ''
            while k < len(core) and '\u064B' <= core[k] <= '\u0652': marks += core[k]; k += 1
            tail = core[k:]
            vm = 'a' if FATHA in marks else 'e' if KASRA in marks and tail else 'o' if DAMMA in marks else ''
            r = lat + vm + (translit_tail(tail) if tail else '')
            break
    else:
        r = translit(core)
    if ezafe:
        r += '-ye' if r[-1:] in 'âueoi' and not r.endswith('h') else '-e'
    return r

# words whose «و» is a short o, not u (written without damma in our texts). Extend from listener reports.
O_WORDS = {'خود': 'khod', 'تو': 'to', 'دو': 'do', 'چو': 'cho', 'نو': 'no', 'جو': 'jow', 'رو': 'ru',
           'خورد': 'khord', 'خورده': 'khorde', 'خوردن': 'khordan', 'خوش': 'khosh', 'خورشید': 'khorshid', 'سه': 'se'}

TOKEN = re.compile(r'[\u0600-\u06FF\u064B-\u0652\u200c]+')

def to_finglish(text, d=None):
    # «…ه‌یِ / ه‌ی» (ezafe after silent h) and «…ه‌ای» (indefinite): handle before word split
    text = re.sub('ه\u200cی[\u0650]?(?![\u0621-\u064A\u067E\u0686\u0698\u06A9\u06AF\u06CC])', 'ه\u0650', text)          # ezafe -> treat as kasra on ه
    text = re.sub('ه[\u064B-\u0652]*\u200cای(?![\u0621-\u064A\u067E\u0686\u0698\u06A9\u06AF\u06CC])', 'ه@@EI@@', text)
    parts = re.split(r'(\[[^\]]+\])', text)
    out = []
    TOKEN_ = re.compile(r'[\u0621-\u063A\u0641-\u064A\u0670\u067E\u0686\u0698\u06A9\u06AF\u06CC\u064B-\u0652\u200c]+(?:@@EI@@)?')   # letters+marks only (، ؛ ؟ excluded)
    for p in parts:
        if p.startswith('['): out.append(p); continue
        p = TOKEN_.sub(lambda m: (word_out(m.group(0)[:-6], d)[:-1] + "e'i") if m.group(0).endswith('@@EI@@') else word_out(m.group(0), d), p)
        for a, b in PUNCT.items(): p = p.replace(a, b)
        p = p.replace('@@EI@@', "e'i")
        out.append(p)
    s = ''.join(out)
    # sentence-initial capital helps some TTS prosody; keep simple: capitalise after . ! ? and newlines
    s = re.sub(r'(^|[.!?]\s+|\n\s*|«\s*|\]\s+)([a-zâ])', lambda m: m.group(1) + m.group(2).upper(), s)
    return s

if __name__ == '__main__':
    if len(sys.argv) == 3:
        src = open(sys.argv[1], encoding='utf8').read()
        open(sys.argv[2], 'w', encoding='utf8', newline='\n').write(to_finglish(src))
        sys.exit(0)
    tests = {
        'گیوْ': 'giv', 'آمَد': 'âmad', 'نِشَست': 'neshast', 'خَندید': 'khandid', 'فَلاخَن': 'falâkhan',
        'دَستِ': 'dast-e', 'گَلاله': 'galâle', 'بود': 'bud', 'اَسب': 'asb', 'شِیهِه': 'sheyhe', 'کِشید': 'keshid',
        'سان': 'sân', 'تِزو': 'tezu', 'می‌گویَد': 'miguyad', 'جَنگ': 'jang', 'فَریب': 'farib', 'اَست': 'ast',
        'این': 'in', 'کار': 'kâr', 'اَنجام': 'anjâm', 'می‌شَوَد': 'mishavad', 'سَرِ': 'sar-e', 'دَه': 'dah',
        'شُدَم': 'shodam', 'مَرد': 'mard', 'دَر': 'dar', 'دِه': 'deh', 'بودَند': 'budand', 'سِپَندات': 'sepandât',
        'کِنارِ': 'kenâr-e', 'قایِق': 'qâyeq', 'ایستاد': 'istâd', 'وَ': 'va', 'را': 'râ', 'بِه': 'be', 'یاد': 'yâd',
        'آوَرد': 'âvard', 'اَگَر': 'agar', 'سَکاها': 'sakâhâ', 'بیایَند': 'biyâyand', 'زَمین': 'zamin', 'گِل': 'gel',
        'خانه': 'khâne', 'خواهَر': 'khâhar', 'پِلّه': 'pelle', 'غُرِّش': 'qorresh', 'اَرَشْک': 'arashk',
        'سِوُّم': 'sevvom', 'تو': 'to', 'دو': 'do', 'اِحتِمالاً': 'ehtemâlan', 'تیرداد': 'tirdâd', 'یِک': 'yek',
        'نَه': 'na', 'کوزِه': 'kuze', 'نِیزار': 'neyzâr', 'خودَش': 'khodash', 'او': 'u', 'مِهرَک': 'mehrak',
    }
    bad = []
    for w, exp in tests.items():
        got = word_out(w)
        if got != exp: bad.append((w, got, exp))
    for b in bad: print('BAD', *b)
    print(f'{len(tests) - len(bad)}/{len(tests)} ok')
