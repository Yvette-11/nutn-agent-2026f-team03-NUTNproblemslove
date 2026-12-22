"""Reproduce CLI evidence without an API key. Run from any current directory."""
from pathlib import Path
import json
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
out = root / 'runs/week08/evidence'
out.mkdir(parents=True, exist_ok=True)
scenarios = {
    'normal': ('7\n宿舍冷氣壞掉了\n學生宿舍\n2\n0\n', ['OFFLINE_PASS', '請先在本次']),
    'failure_clears_session': ('1\n宿舍冷氣壞掉了\n學生宿舍\n7\n\n學生宿舍\n2\n0\n', ['INPUT_REQUIRED', '請先在本次']),
    'new_session': ('2\n0\n', ['請先在本次']),
}
summary = {}
for name, (inputs, expected) in scenarios.items():
    run = subprocess.run([sys.executable, '-X', 'utf8', 'main.py'], cwd=root, input=inputs,
                         capture_output=True, text=True, encoding='utf-8', timeout=45)
    (out / ('cli.txt' if name == 'normal' else f'cli_{name}.txt')).write_text(run.stdout + run.stderr, encoding='utf-8')
    summary[name] = {'passed': run.returncode == 0 and all(s in run.stdout for s in expected),
                     'exit_code': run.returncode, 'checks': expected}
(out / 'cli-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(summary, ensure_ascii=False, indent=2))
raise SystemExit(0 if all(v['passed'] for v in summary.values()) else 1)
