#!/bin/sh
# Run the whole benchmark: build the cases, run every unique text through
# every filter (JavaScript and Python in parallel), then write the report.
#   sh bench/run.sh
set -e
cd "$(dirname "$0")"
mkdir -p results
python3 build_cases.py
python3 -c "
import json
cases = json.load(open('data/cases.json', encoding='utf-8'))
unique = sorted({c['text'] for c in cases})
json.dump(unique, open('results/texts.json', 'w', encoding='utf-8'), ensure_ascii=False)
print(len(unique), 'unique texts')
"
node run_js.mjs results/texts.json results/verdicts-js.json 2> results/timing-js.txt &
.venv/bin/python run_py.py results/texts.json results/verdicts-py.json 2> results/timing-py.txt &
wait
cat results/timing-js.txt results/timing-py.txt
# the attack bench: some sixty disguises, every filter (a few minutes)
python3 attacks.py
node attacks.mjs standard --rivals results/attacks.json > /dev/null
python3 report.py
