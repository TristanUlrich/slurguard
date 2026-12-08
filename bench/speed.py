"""Everyday speed of the Python engine; the twin of bench/speed.mjs (same sample, same figures).

    python3 bench/build_cases.py && python3 bench/speed.py
"""
import json, os, platform, resource, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'python'))
t0 = time.perf_counter()
from slurguard import create_guard  # noqa: E402
g = create_guard('standard', max_length=64)
first = time.perf_counter() - t0
t1 = time.perf_counter()
create_guard('strict', max_length=64)
second = time.perf_counter() - t1
# before the benchmark data is read (macOS counts bytes, Linux kilobytes)
memory = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1e6 if sys.platform == 'darwin' else 1e3)

cases = json.loads((ROOT / 'bench/data/cases.json').read_text())
def pick(pred):
    return [c['text'] for i, c in enumerate([c for c in cases if pred(c)]) if i % 40 == 0]
sets = {
    'real names and places': pick(lambda c: c['track'] == 'pass' and c['set'] not in ('neutral-phrases', 'identities')),
    'disguised slurs': pick(lambda c: c['track'] == 'disguised'),
    'short chat lines (text mode)': pick(lambda c: c['set'] == 'neutral-phrases'),
}
def q(xs, p):
    return xs[min(len(xs) - 1, int(p * len(xs)))]
def us(s):
    return '%d µs' % round(s * 1e6) if s < 1e-3 else '%.1f ms' % (s * 1e3)
print('python %s, %s, load %.1f' % (platform.python_version(), platform.processor() or platform.machine(), os.getloadavg()[0]))
print('first guard, import included: %d ms; a second guard: %.1f ms' % (first * 1e3, second * 1e3))
for name, texts in sets.items():
    mode = 'text' if 'chat' in name else 'name'
    for s in texts:
        g.check(s, mode)
    times = []
    for _ in range(3):
        for s in texts:
            a = time.perf_counter(); g.check(s, mode); times.append(time.perf_counter() - a)
    times.sort()
    print('%s (%d): median %s, 90 %% %s, 99 %% %s' % (name, len(texts), us(q(times, .5)), us(q(times, .9)), us(q(times, .99))))
print('memory with two guards, every language loaded: %d MB' % memory)
