"""Find a spelling of one word that the TTS reads correctly every time: N samples per variant, saved as mp3.
python tools/spell_probe.py N
"""
import json, os, subprocess, sys, concurrent.futures as cf
B = 'C:/Users/Admin/AppData/Local/hermes/profiles/team-leader'
sys.path.insert(0, 'G:/Projects/fa-podcast')
from fa_podcast.pipeline import Episode
GK = [l.split('=', 1)[1].strip() for l in open(B + '/.env', encoding='utf8') if l.startswith('GAPGPT_API_KEY=')][0]
W = B + '/cache/scratch/dah_probe/'; os.makedirs(W, exist_ok=True)
S = '[calm] اَرَشْک گُفت: «این، بِهتَرین دَستوری اَست کِه اَز وَقتی {X} شُدِه‌ای، دادِه‌ای.» تیرداد {X} بود. {X}، جِلو رَفت.'
V = {
    'a_harakat': 'سَرِ دَه',            # current
    'b_sukun': 'سَرِ دَهْ',              # sukun on final h: h is pronounced
    'c_alef': 'سَرِ دَهْ‌نَفَر',          # rank written as «head of ten men»
    'd_word': 'سَرِ دَه‌نَفَری',          # «سرِ ده‌نفری»
    'e_dahbashi': 'دَهْ‌باشی',            # historical rank word «دَه‌باشی» (head of ten)
}
N = int(sys.argv[1]) if len(sys.argv) > 1 else 2
def gen(job):
    k, i = job; out = W + f'{k}_{i}.wav'; txt = S.replace('{X}', V[k])
    r = subprocess.run(['curl', '-s', '-m', '120', '-o', out, '-w', '%{http_code}', 'https://api.gapgpt.ir/v1/audio/speech',
                        '-H', 'Authorization: Bearer ' + GK, '-H', 'Content-Type: application/json',
                        '-d', json.dumps({'model': 'gemini-3.8-flash-tts', 'input': txt, 'voice': 'Puck', 'response_format': 'wav'})],
                       capture_output=True, text=True)
    if r.stdout != '200': return k, i, r.stdout
    Episode.clean_wav(out)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', out, '-b:a', '128k', '-metadata', f'title={k}_{i}', W + f'{k}_{i}.mp3'])
    return k, i, 'ok'
with cf.ThreadPoolExecutor(4) as ex:
    for r in ex.map(gen, [(k, i) for k in V for i in range(N)]): print(*r)
