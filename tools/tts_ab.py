"""A/B robustness test: same text N times per method, transcribed with Whisper for a rough automatic score.
python tts_ab.py N
"""
import json, os, subprocess, sys, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fa_podcast.pipeline import Episode
GK = os.environ['TTS_API_KEY']          # export your TTS key; never read .env files here
W = os.environ.get('PROBE_DIR', 'probe_out') + '/'; os.makedirs(W, exist_ok=True)
TXT = {
    'fin': '[calm] Barzin goft: bacchehâ râ be dasht ferestâdam. Barzin be dasht negâh kard. Tirdâd sar-e dah shod. Sar-e dah, ru-ye dasht istâd.',
    'fa': '[calm] بَرزین گُفت: بَچّه‌ها را بِه دَشت فِرِستادَم. بَرزین بِه دَشت نِگاه کَرد. تیرداد سَرِ دَه شُد. سَرِ دَه، رویِ دَشت ایستاد.',
}
N = int(sys.argv[1]) if len(sys.argv) > 1 else 6

def gen(job):
    k, i = job; out = W + f'{k}_{i}.wav'
    r = subprocess.run(['curl', '-s', '-m', '120', '-o', out, '-w', '%{http_code}', os.environ.get('TTS_BASE_URL', 'https://api.openai.com/v1') + '/audio/speech',
                        '-H', 'Authorization: Bearer ' + GK, '-H', 'Content-Type: application/json',
                        '-d', json.dumps({'model': 'gemini-3.8-flash-tts', 'input': TXT[k], 'voice': 'Puck', 'response_format': 'wav'})],
                       capture_output=True, text=True)
    if r.stdout != '200': return k, i, 'HTTP ' + r.stdout
    Episode.clean_wav(out)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', out, '-b:a', '96k', '-metadata', f'title={k}_{i}', W + f'{k}_{i}.mp3'])
    a = subprocess.run(['curl', '-s', '-m', '90', os.environ.get('TTS_BASE_URL', 'https://api.openai.com/v1') + '/audio/transcriptions', '-H', 'Authorization: Bearer ' + GK,
                        '-F', 'model=whisper-1', '-F', 'language=fa', '-F', 'file=@' + out], capture_output=True, text=True, encoding='utf8').stdout
    try: return k, i, json.loads(a)['text']
    except Exception: return k, i, 'ERR ' + a[:100]

jobs = [(k, i) for k in TXT for i in range(N)]
with cf.ThreadPoolExecutor(4) as ex: res = list(ex.map(gen, jobs))
json.dump(res, open(W + 'results.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)
for k, i, t in res: print(k, i, t)
