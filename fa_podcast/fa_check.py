"""Verify / correct LLM-diacritized Persian against fa_dict.json.

python fa_check.py in.txt out.txt report.json
For every word of the LLM text (harakat already inserted):
  user  : listener-verified spelling                -> always replaces
  dict  : single dictionary pronunciation           -> replaces (keeps the LLM's ezafe kasra)
  morph : stem from dictionary + known suffix/prefix -> replaces
  homograph : several pronunciations                -> keep the LLM's form if it is one of the options,
                                                       else flag (report) and keep LLM form
  unknown : not in dictionary                       -> keep LLM form, flag in report
[bracket tags] are never touched. Report lists flagged words with counts so a human/agent can add them to
lexicon.json (then rebuild fa_dict.json).
"""
import json, re, sys, os
from collections import Counter
try:
    from .fa_lookup import Dict, canon, bare
    from .rules import apply_rules
except ImportError:  # run as a script
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from fa_lookup import Dict, canon, bare
    from rules import apply_rules
HAR = re.compile('[\u064B-\u0652]')
TOKEN = re.compile(r'[\u0600-\u06FF\u064B-\u0652\u200c]+')

def vowels_only(w):
    """Comparable vowel skeleton: drop sukun, drop final kasra (ezafe) and kasra on final silent h."""
    w = canon(w).replace('\u0652', '')
    w = re.sub('\u0650$', '', w)
    w = re.sub('[\u064B-\u0652]+(?=ه(\u200c|$))', '', w)
    return w

SUF = ('هایشان', 'هایمان', 'هایتان', 'هایش', 'هایم', 'هایت', 'شان', 'مان', 'تان', 'ها', 'های', 'ند', 'ید', 'یم',
       'ش', 'م', 'ت', 'ی', 'د')
PRE = ('نمی', 'می', 'ب', 'ن')
def inflected(d, w):
    """True if w = known stem + suffix, or verb prefix + known stem. A single dictionary reading of such a word
    is often one of several (سرش sar-ash/ser-esh, کنی koni/kani, رفتند raftand/roftand): never auto-apply it."""
    b = re.sub('[^\u0621-\u064A\u067E\u0686\u0698\u06A9\u06AF\u06CC]', '', bare(w))
    for s in SUF:
        if b.endswith(s) and len(b) - len(s) >= 2 and d.entry(b[:-len(s)]): return True
    for p in PRE:
        if b.startswith(p) and len(b) - len(p) >= 2 and d.entry(b[len(p):]): return True
    return False

def check_text(text, d=None):
    d = d or Dict()
    rep = {'replaced': Counter(), 'dict_disagree': Counter(), 'dict_agree': Counter(), 'morph_keep': Counter(), 'homograph_ok': Counter(), 'homograph_flag': Counter(), 'unknown': Counter(), 'rule_disagree': Counter()}
    def fix(m):
        llm = m.group(0)
        if not HAR.search(llm) and len(bare(llm)) <= 1: return llm
        r = d.lookup(llm)
        ez = llm.endswith('\u0650')
        st = r['status']
        if st == 'dict' and len(r['options']) > 0 and vowels_only(llm) in {vowels_only(o) for o in r['options']}:
            rep['dict_agree'][llm] += 1; return llm      # LLM chose a reading the dictionary also lists
        if st == 'morph' and HAR.search(llm) and not r.get('user_stem'):
            rep['morph_keep'][llm] += 1; return llm      # morphology guess is weaker than an LLM that saw the sentence
        if st in ('dict', 'llm') and HAR.search(llm) and inflected(d, llm):
            if vowels_only(r['form']) != vowels_only(llm):
                rep['dict_disagree'][f"{llm} ? {r['form']}"] += 1
            return llm                                   # keep the LLM, which saw the sentence; listener decides
        if st in ('user', 'dict', 'llm') or (st == 'morph' and r.get('user_stem')):
            new = r['form']
            if ez and not new.endswith('\u0650') and not new.endswith('ه'): new += '\u0650'
            if not ez and new.endswith('\u0650') and st != 'user': new = new[:-1]
            if vowels_only(new) != vowels_only(llm): rep['replaced'][f'{llm} -> {new}'] += 1
            return new
        if st == 'homograph':
            if vowels_only(llm) in {vowels_only(o) for o in r['options']}:
                rep['homograph_ok'][llm] += 1; return llm
            rep['homograph_flag'][f"{llm} ? {' / '.join(r['options'])}"] += 1; return llm
        rep['unknown'][llm] += 1
        return llm
    parts = re.split(r'(\[[^\]]+\])', text)
    out = ''.join(p if p.startswith('[') else TOKEN.sub(fix, p) for p in parts)
    # context rules (نه، یک، ده، سرِ ده) used to be applied here. Code cannot read meaning: «سرِ دهِ نیزار» (head of the
    # village) was turned into «سَرِ دَه». The LLM decides by context (prompted); the rules now only REPORT disagreements.
    ruled = apply_rules(out)
    for a, b in zip(TOKEN.findall(out), TOKEN.findall(ruled)):
        if a != b: rep['rule_disagree'][f'{a} ? {b}'] += 1
    return out, {k: dict(v.most_common()) for k, v in rep.items()}

if __name__ == '__main__':
    src, dst, rp = sys.argv[1:4]
    out, rep = check_text(open(src, encoding='utf8').read())
    open(dst, 'w', encoding='utf8', newline='\n').write(out)
    json.dump(rep, open(rp, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print(json.dumps({k: (sum(v.values()), len(v)) for k, v in rep.items()}))
