"""Look up ONE word's pronunciation on Dehkhoda (via abadis.ir) for manual review of flagged words.

python fa_dehkhoda.py <word> [<word> ...]
Prints the bracketed Dehkhoda pronunciation hints, e.g.  دویست. [ دِ ]  ->  ['دِ']
Rate-limited (2 s between words). Do NOT bulk-scrape: use only for words flagged by fa_check.py, then put the
verified spelling in lexicon.json (the merged dictionary takes it from there).
"""
import re, subprocess, sys, time, urllib.parse

def dehkhoda(word):
    u = 'https://abadis.ir/fatofa/' + urllib.parse.quote(word) + '/'
    h = subprocess.run(['curl', '-s', '-m', '25', '-L', '-A', 'Mozilla/5.0', u],
                       capture_output=True, text=True, encoding='utf8').stdout
    s = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h))
    i = s.find('لغت نامه دهخدا')
    if i < 0: return []
    seg = s[i:i + 4000]
    # entries look like: «word. [ پ ِ ل ْ ل َ ] ( اِ )»
    return [re.sub(r'\s+', '', m) for m in re.findall(re.escape(word) + r'\s*\.\s*\[([^\]]{1,40})\]', seg)]

if __name__ == '__main__':
    for k, w in enumerate(sys.argv[1:]):
        if k: time.sleep(2)
        print(w, dehkhoda(w))
