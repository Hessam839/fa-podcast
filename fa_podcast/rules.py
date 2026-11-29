"""Context rules for frequent homographs the dictionary cannot settle alone (verified by ear).

  «نه» (no)            -> نَه      except «نُه» (nine) already marked by the LLM
  «یک» (one)           -> یِک
  «ده»  before a counted noun (سال تا ماه روز هزار دقیقه ساعت قدم نفر) -> دَه (ten), else دِه (village)
Add new rules here only after a listener confirms them.
"""
import re
H = '[\u064B-\u0652]*'
L = '\u0621-\u064A\u067E\u0686\u0698\u06A9\u06AF\u06CC'   # Persian LETTERS only (not ، ؛ ؟ which live in U+06xx too)
DIA = re.compile('[\u064B-\u0652]')
COUNTED = ('سال', 'تا', 'ماه', 'روز', 'هزار', 'دقیقه', 'ساعت', 'قدم', 'نفر', 'زن', 'پسر', 'دختر', 'تیر', 'اسب', 'بار',
           'برابر', 'شب', 'هفته', 'فرسنگ', 'سکه', 'گرگ', 'کیسه', 'قایق')
COUNTED_PREFIX = ('مرد', 'سرباز', 'دهقان', 'سوار', 'جوان')   # «ده مرد / مردِ / مردی»

def apply_rules(s):
    s = re.sub('(?<![' + L + '\u200c])ن[\u064E\u0650]?ه(?![' + L + '\u200c\u064B-\u0652])', 'نَه', s)
    s = re.sub('(?<![' + L + '])ی' + H + 'ک' + H + '(?![' + L + '])', 'یِک', s)
    # «سرِ ده» alone is ambiguous for TTS; the serial now writes the rank as «سرِ ده‌نفر» (see lexicon _context)
    s = re.sub('(?<![' + L + '])س' + H + 'ر' + H + r'\s+د' + H + 'ه' + H + '(?![' + L + '\u200c\u064B-\u0652])', 'سَرِ دَه', s)
    def de(m):
        nxt = re.match(r'\s+([\u0600-\u06FF\u064B-\u0652]+)', s[m.end():])
        b = DIA.sub('', nxt.group(1)).rstrip('،.؟!»') if nxt else ''
        return 'دَه' if b in COUNTED or b.startswith(COUNTED_PREFIX) else 'دِه'
    # already fixed «دَه» (with fatha) is left alone
    return re.sub('(?<![' + L + '])د(?!\u064E)' + H + 'ه(?![' + L + '\u200c\u064B-\u0652])', de, s)

if __name__ == '__main__':
    t = 'نه، او نُه سال در این ده بود. ده سال. یک بز. ده مرد. ده مردِ من. کدخدای ده نیزار. سرِ ده شدم. پسرِ دهقان.'
    o = apply_rules(t); print(o)
    assert 'نَه،' in o and 'نُه' in o and 'دِه بود' in o and 'دَه سال' in o and 'یِک' in o
    assert 'سَرِ دَه شدم' in o and 'دَهقان' not in o and 'دَه مرد.' in o and 'دَه مردِ' in o and 'دِه نیزار' in o
    print('rules self-test ok')
