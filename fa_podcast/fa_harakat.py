"""Persian phoneme -> harakat aligner (search-based).

Phoneme alphabet (KaamelDict / persian_word_vowels):
  short vowels a e o ; long vowels A i u ; '?' glottal stop ; 'w' in diphthong 'ow' ; others = consonants
  (b p t s j C h x d z r Z S q f k g l m n v y), plus variants G=q, c=C, '=?.
harakat('پله','pelle') -> 'پِلّه' ; harakat('غرش','qorreS') -> 'غُرِّش'
Returns None if letters and phonemes cannot be aligned (caller keeps the plain word).
Each letter consumes a phoneme pattern; a short vowel right after a consonant letter becomes a mark on it,
a doubled consonant written once becomes shadda. Memoised DFS returns the first consistent parse.
Run this file to execute the self-test.
"""
import unicodedata
from functools import lru_cache
FATHA, KASRA, DAMMA, SHADDA = '\u064E', '\u0650', '\u064F', '\u0651'
SHORT = {'a': FATHA, 'e': KASRA, 'o': DAMMA}
CONS = {
    'ب': 'b', 'پ': 'p', 'ت': 't', 'ط': 't', 'ث': 's', 'س': 's', 'ص': 's', 'ج': 'j', 'چ': 'C',
    'ح': 'h', 'ه': 'h', 'خ': 'x', 'د': 'd', 'ذ': 'z', 'ز': 'z', 'ض': 'z', 'ظ': 'z', 'ر': 'r',
    'ژ': 'Z', 'ش': 'S', 'غ': 'q', 'ق': 'q', 'ف': 'f', 'ک': 'k', 'گ': 'g', 'ل': 'l', 'م': 'm',
    'ن': 'n', 'و': 'v', 'ی': 'y', 'ع': '?', 'ء': '?', 'أ': '?', 'ئ': '?', 'ؤ': '?', 'ة': 't',
}
def canon(s):
    """Unicode canonical order (shadda before vowel marks) so equal spellings compare equal."""
    return unicodedata.normalize('NFC', s)
def norm_ph(ph):
    s = ''.join(ph) if not isinstance(ph, str) else ph
    return s.replace('G', 'q').replace("'", '?').replace('c', 'C')
def harakat(word, ph):
    ph = norm_ph(ph)
    w = word.replace('ي', 'ی').replace('ك', 'ک').replace('\u0640', '')
    n, m = len(w), len(ph)
    if n > 60 or m > 80: return None
    def last(i): return i == n - 1 or w[i+1] in '\u200c '
    @lru_cache(None)
    def go(i, j):
        if i == n: return '' if j == m else None
        ch = w[i]; cands = []
        if ch in '\u200c ':
            cands.append((ch, j))
        elif ch == 'آ':
            k = j + (j < m and ph[j] == '?')
            if k < m and ph[k] == 'A': cands.append((ch, k + 1))
        elif ch in 'اأإ':
            if i == n - 1 and ph[j:j+2] == 'an' and j + 2 == m:
                cands.append((ch + '\u064B', m))                           # final tanwin: احتمالاً
            if ch == 'ا' and 0 < i and i + 2 < n and w[i+1] == 'ل' and j < m and ph[j] in 'oae':
                sun = CONS.get(w[i+2])                                       # ـالـ + sun letter: ossaltane
                if sun and ph[j+1:j+3] == sun * 2:
                    rest = go(i + 2, j + 1)                                  # sun letter consumes the double
                    if rest is not None: return ch + SHORT[ph[j]] + 'ل' + rest if False else ch + 'ل' + rest
            k = j + (j < m and ph[j] == '?')
            if k < m and ph[k] == 'A': cands.append((ch, k + 1))
            if ph[k:k+2] in ('yA', 'vA'): cands.append((ch, k + 2))           # glide before A (hiatus)
            if k < m and ph[k] in SHORT: cands.append((ch + SHORT[ph[k]], k + 1))
            if k < m and ph[k] in 'iu': cands.append((ch, k))
            if k > j: cands.append((ch, k))
            cands.append((ch, j))
        else:
            if ch == 'و':
                if j < m and ph[j] == 'u': cands.append((ch, j + 1))
                if j < m and ph[j] == 'o' and last(i): cands.append((ch, j + 1))
                if j + 1 < m and ph[j] == 'o' and ph[j+1] == 'w': cands.append((ch, j + 2))
                if j < m and ph[j] == 'w': cands.append((ch, j + 1))
                if j < m and ph[j] == 'o': cands.append((ch, j + 1))
                if i > 0 and w[i-1] == 'خ': cands.append((ch, j))
            if ch == 'ی':
                if ph[j:j+3] == 'iyy' and j + 3 < m and ph[j+3] in SHORT:
                    cands.append((ch + SHADDA + SHORT[ph[j+3]], j + 4))          # ـیَّت (قابلیّت)
                if ph[j:j+2] == 'iy' and j + 2 < m and ph[j+2] in SHORT:
                    cands.append((ch + SHORT[ph[j+2]], j + 3))                   # ـیِم/ـیَت (لیتیُم)
                if ph[j:j+3] == 'iyy': cands.append((ch + SHADDA, j + 3))        # ـیّـ  (نشریّه)
                if j < m and ph[j] == 'A': cands.append((ch, j + 1))             # ی as alef maqsura: اعلی، حتی
                if ph[j:j+2] == 'ey': cands.append((ch, j + 2))                  # بین (beyn) after kasra
                if ph[j:j+2] == 'iy': cands.append((ch, j + 2))                  # i + glide (بیامد)
                if j < m and ph[j] == 'i': cands.append((ch, j + 1))
            if ch == 'ه':
                if j < m and ph[j] in 'ea': cands.append((ch, j + 1))
                if j >= m and last(i): cands.append((ch, j))
            c = CONS.get(ch)
            if c is not None and j < m and ph[j] == c:
                opts = [(j + 1, '')]
                if j + 1 < m and ph[j+1] == c: opts.insert(0, (j + 2, SHADDA))   # geminate written once
                for k, mark in opts:
                    vav_next = i + 1 < n and w[i+1] == 'و'
                    # the «e/a» before a final silent «ه» is spelled by the «ه»; no kasra on this letter
                    silent_h_next = i + 1 < n and w[i+1] == 'ه' and (i + 2 == n or w[i+2] in '\u200c ') and k + 1 == m
                    # «خوش‌اخلاق»: the vowel after ZWNJ+alef belongs to the alef, not to this letter
                    alef_after_zwnj = (i + 2 < n and w[i+1] == '\u200c' and w[i+2] in 'اآ'
                                       and k + 1 < m and ph[k+1] != '?')   # ezafe (…e?…) still allowed
                    if k < m and ph[k] in SHORT and not (vav_next and ph[k] == 'o') and not (silent_h_next and ph[k] in 'ea') and not alef_after_zwnj:
                        cands.append((ch + mark + SHORT[ph[k]], k + 1))
                    cands.append((ch + mark, k))
                    if k < m and ph[k] == 'o' and vav_next:
                        cands.append((ch + mark + DAMMA, k + 1))
            if ch in 'عءئأؤ': cands.append((ch, j))
        for txt, k in cands:
            rest = go(i + 1, k)
            if rest is not None: return txt + rest
        return None
    try: r = go(0, 0)
    except RecursionError: return None
    return canon(r) if r is not None else None
if __name__ == '__main__':
    import re
    tests = {
        ('پله', 'pelle'): 'پِلّه', ('غرش', 'qorreS'): 'غُرِّش', ('زبر', 'zebr'): 'زِبر', ('کنار', 'kenAr'): 'کِنار',
        ('شنیده', 'Senide'): 'شِنیده', ('برهنه', 'berahne'): 'بِرَهنه', ('خجالت', 'xejAlat'): 'خِجالَت',
        ('سپیده', 'sepide'): 'سِپیده', ('پلک', 'pelk'): 'پِلک', ('سوم', 'sevvom'): 'سِوُّم', ('درخت', 'deraxt'): 'دِرَخت',
        ('بزرگ', 'bozorg'): 'بُزُرگ', ('زندگی', 'zendegi'): 'زِندِگی', ('نشسته', 'neSaste'): 'نِشَسته',
        ('هشتاد', 'haStAd'): 'هَشتاد', ('یک', 'yek'): 'یِک', ('سکه', 'sekke'): 'سِکّه', ('بچه', 'baCCe'): 'بَچّه',
        ('آسمان', '?AsemAn'): 'آسِمان', ('اسب', '?asb'): 'اَسب', ('خواهر', 'xAhar'): 'خواهَر', ('تو', 'to'): 'تو',
        ('روشن', 'rowSan'): 'روشَن', ('عوض', '?avaz'): 'عَوَض', ('فلس', 'fals'): 'فَلس',
        ('ریسه‌داران', 'risedArAn'): 'ریسه‌داران', ('بیامدید', 'biyAmadid'): 'بیامَدید', ('متمم', 'motammem'): 'مُتَمِّم',
        ('خودمختار', 'xodmoxtAr'): 'خودمُختار', ('خوش‌اخلاق', 'xoS?axlAq'): 'خوش‌اَخلاق', ('نشریه', 'naSriyye'): 'نَشریّه', ('دارالعلم', 'dArol?elm'): 'دارُالعِلم',
    }
    fin = lambda x: re.sub('\u0650(?=[\u064B-\u0652]*ه(\u200c|$))', '', canon(x or ''))
    bad = 0
    for (wd, p), exp in tests.items():
        got = harakat(wd, p); ok = fin(got) == fin(exp); bad += not ok
        if not ok: print('BAD', wd, p, got, '| exp', exp)
    assert bad == 0, f'{bad} failures'
    print('self-test ok:', len(tests), 'words')
