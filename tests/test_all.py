"""Regression tests: python tests/test_all.py   (no network; needs dict/fa_dict.json)

1. aligner self-test (31 ear-verified words)
2. context rules (نه / نُه / یک / ده)
3. lookup + check on sentences with listener-verified pronunciations
4. WAV repair: nested RIFF + trailing metadata -> clean PCM
"""
import os, re, struct, subprocess, sys, tempfile, wave
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fa_podcast.fa_check import check_text
from fa_podcast.fa_lookup import Dict
from fa_podcast.pipeline import Episode
from fa_podcast import rules

def run(mod):
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'fa_podcast', mod)], capture_output=True, text=True, encoding='utf8')
    assert r.returncode == 0, r.stdout + r.stderr
    print(r.stdout.strip().splitlines()[-1])

run('fa_harakat.py'); run('rules.py')

d = Dict(os.path.join(ROOT, 'dict', 'fa_dict.json'))
# LLM-style input with typical mistakes; expected = listener-verified forms
llm = 'دَستهایَش زَبَر بود. پیرمَردی کَنارِ دیوار. پَلِه‌ها. غُرِشِ شیر. سَوَم. سَپیده. نِه، تیرداد. خَجالَت کِشید. اَرشَک گُفت.'
out, rep = check_text(llm, d)
print(out)
import unicodedata
out = unicodedata.normalize('NFC', out)
for must in ['زِبْر', 'کِنارِ', 'پِلّه‌ها', 'غُرِّش', 'سِوُّم', 'سِپیده', 'خِجالَت', 'اَرَشْک', 'پیرمَردی']:
    assert unicodedata.normalize('NFC', must) in out, must
assert '[calm]' in check_text('[calm] نه.', d)[0]
# context rules no longer rewrite the LLM (code cannot read meaning); they only report the disagreement
assert 'نِه،' in out and any('نِه' in k for k in rep['rule_disagree']), rep['rule_disagree']
o2, r2 = check_text('سَرِ دِهِ نِیزار آمَد.', d)
assert 'سَرِ دِهِ' in o2, o2          # «head of the village» must survive (the old rule turned it into سَرِ دَه)

# WAV repair
pcm = struct.pack('<4h', 0, 100, -100, 0)
inner = b'RIFF' + struct.pack('<I', 36 + len(pcm)) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, 1, 24000, 48000, 2, 16) + b'data' + struct.pack('<I', len(pcm)) + pcm
blob = b'RIFF' + struct.pack('<I', 0) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, 1, 24000, 48000, 2, 16) + b'data' + struct.pack('<I', len(inner) + 40) + inner + b'LIST\x10\x00\x00\x00digitalsourcetype/trainedAlgorithmicMedia\x00'
p = os.path.join(tempfile.mkdtemp(), 't.wav'); open(p, 'wb').write(blob)
Episode.clean_wav(p)
with wave.open(p) as w: assert w.readframes(w.getnframes()) == pcm
print('wav repair ok')
from fa_podcast.pipeline import STAGE_ONLY
assert STAGE_ONLY.fullmatch('سکوت.') and not STAGE_ONLY.fullmatch('سکوت کرد.')
print('stage-word guard ok')
src = open(os.path.join(ROOT, 'fa_podcast', 'pipeline.py'), encoding='utf8').read()
assert 'runaway TTS' in src and 'max_sec_per_word' in src
print('runaway-chunk guard present')
from fa_podcast.pipeline import keeps_author_marks
assert keeps_author_marks('ده مرد و دِهِ نیزار', 'دَه مَرد وَ دِهِ نِیزار')
assert not keeps_author_marks('دِهِ نیزار', 'دَهِ نِیزار')            # LLM changed an author mark
assert keeps_author_marks('سرِ ده‌نفر', 'سَرِ دَه‌نَفَر')               # bare words may be vocalised
for a_, b_, exp in [('کاملاً', 'کامِلاً', True), ('دَه', 'دِه', False), ('کنارِ', 'کِنار', False),
                    ('سرِ دَه‌نَفَر', 'سَرِ دِه‌نَفَر', False), ('دِهِ نیزار', 'دِهِ نِیزار', True)]:
    assert keeps_author_marks(a_, b_) == exp, (a_, b_)
import fa_podcast.pipeline as pl
assert 'is NOT vocalised' in pl.SYS
print('author-mark guard ok')
print('ALL TESTS PASSED')
