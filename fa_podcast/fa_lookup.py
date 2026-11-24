"""Persian pronunciation lookup over fa_dict.json, with morphology.

lookup(word) -> {"form": harakat string or None, "status": "user|dict|morph|homograph|unknown", "options":[...]}
Handles: punctuation, ezafe kasra on input, ZWNJ, plural/possessive/indefinite/comparative suffixes,
verb prefixes می/نمی/ن/ب. Stem harakat is taken from the dictionary; suffix harakat from SUFFIX.
Homographs (several distinct pronunciations) are NOT auto-resolved: status 'homograph' + options.
"""
import json, os, re, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
D = re.compile('[\u064B-\u0652]')
def canon(s): return unicodedata.normalize('NFC', s)
def bare(w): return D.sub('', w).replace('ي', 'ی').replace('ك', 'ک')

# suffix -> harakat form (applied after stem). Longest first.
SUFFIX = [
    ('\u200cهایشان', '\u200cهایِشان'), ('\u200cهایمان', '\u200cهایِمان'), ('\u200cهایتان', '\u200cهایِتان'),
    ('\u200cهایش', '\u200cهایَش'), ('\u200cهایم', '\u200cهایَم'), ('\u200cهایت', '\u200cهایَت'),
    ('هایشان', 'هایِشان'), ('هایش', 'هایَش'), ('هایم', 'هایَم'), ('هایت', 'هایَت'),
    ('\u200cهای', '\u200cهایِ'), ('\u200cها', '\u200cها'), ('های', 'هایِ'), ('ها', 'ها'),
    ('\u200cتر', '\u200cتَر'), ('\u200cترین', '\u200cتَرین'), ('ترین', 'تَرین'), ('تر', 'تَر'),
    ('\u200cشان', '\u200cشان'), ('\u200cمان', '\u200cمان'), ('\u200cتان', '\u200cتان'),
    ('شان', 'شان'), ('مان', 'مان'), ('تان', 'تان'),
    ('\u200cای', '\u200cای'), ('\u200cی', '\u200cیِ'), ('\u200cام', '\u200cاَم'), ('\u200cات', '\u200cاَت'),
    ('\u200cاش', '\u200cاَش'), ('\u200cاند', '\u200cاَند'), ('\u200cاید', '\u200cاید'), ('\u200cایم', '\u200cایم'),
    ('ان', 'ان'), ('ات', 'ات'),
    ('ش', '\u064Eش'), ('م', '\u064Eم'), ('ت', '\u064Eت'), ('ی', 'ی'),
]
PREFIX = [('نمی\u200c', 'نِمی\u200c'), ('می\u200c', 'می\u200c'), ('نمی', 'نِمی'), ('می', 'می')]
PUNCT = '.,،؛:!؟?«»"()[]…-'

class Dict:
    def __init__(self, path=None):
        path = path or os.environ.get('FA_DICT') or os.path.join(HERE, '..', 'dict', 'fa_dict.json')
        self.d = json.load(open(path, encoding='utf8'))
    def entry(self, w):
        e = self.d.get(w)
        if not e: return None
        forms = [f for f in e.get('forms', []) if f]
        if not forms: return None
        if e.get('src') == 'user': return ('user', [canon(forms[0])])   # listener's spelling verbatim (کارِه)
        distinct = list(dict.fromkeys(canon(re.sub('\u0650(?=ه$)', '', f)) for f in forms))
        if e.get('src') == 'llm': return ('llm', distinct[:1])
        alt = [canon(re.sub('\u0650(?=ه$)', '', f)) for f in e.get('alt_forms', []) if f]
        if len(distinct) > 1 and not e.get('nodiff') and e.get('homograph'): return ('homograph', list(dict.fromkeys(distinct + alt)))
        return ('dict', list(dict.fromkeys(distinct + alt)))
    def lookup(self, word):
        lead = ''.join(c for c in word[:1] if c in PUNCT)
        core = word.strip(PUNCT)
        tail = word[len(lead) + len(core):]
        ez = core.endswith('\u0650')            # ezafe already marked on input
        w = bare(core).strip('\u200c')
        def wrap(st, opts, extra='', user_stem=False):
            fs = [canon(o + extra) for o in opts]
            if ez: fs = [f if f.endswith('\u0650') else f + '\u0650' for f in fs]
            return {'form': lead + fs[0] + tail if st != 'homograph' else None, 'status': st,
                    'options': [lead + f + tail for f in fs], 'user_stem': user_stem}
        r = self.entry(w)
        if r: return wrap(*r)
        # prefixes (verbs) then suffixes
        for p, ph in PREFIX:
            if w.startswith(p) and len(w) > len(p) + 1:
                r = self.entry(w[len(p):])
                if r and r[0] != 'homograph': return wrap('morph', [ph + r[1][0]], user_stem=r[0] == 'user')
        for s, sh in SUFFIX:
            if w.endswith(s) and len(w) > len(s) + 1:
                stem = w[:-len(s)]
                r = self.entry(stem)
                if r and r[0] != 'homograph':
                    base = r[1][0]
                    if sh.startswith('\u064E') and base[-1:] in 'اوی': sh = sh[1:]   # vowel-final stem: no fatha
                    return wrap('morph', [base + sh], user_stem=r[0] == 'user')
        return {'form': None, 'status': 'unknown', 'options': []}

if __name__ == '__main__':
    d = Dict()
    for w in ['زیرِ', 'مثلِ', 'کنارِ', 'بعد،', 'دستش', 'گرگ\u200cها', 'نگاهم', 'دست\u200cهایش', 'پله', 'غرش', 'زبر', 'ده', 'تخم\u200cمرغ\u200cها', 'می\u200cخندید', 'نمی\u200cدانستم', 'سپندات،']:
        print(w, d.lookup(w))
