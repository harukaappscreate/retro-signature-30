#!/bin/bash
# 自動配線（決まりで引いた線の残り）。結果は route_best.txt と route_best.json
set -e; cd "$(dirname "$0")"; X=${TMPDIR:-/tmp}/route_sign; [ $X -nt route.cpp ] || g++ -O3 -march=native -o $X route.cpp
python3 place.py; python3 fixed.py; python3 route_prep.py | cut -c1-80; G=$(python3 -c "import json;print(json.load(open('/tmp/route.json'))['names'].index('GND'))"); B=999999
for s in ${SEEDS:-1 2 3 4}; do R=$($X /tmp/route.in /tmp/gr$s.txt 60 $s $G 2>&1 | grep -E "NOT|end" | tr '\n' ' '); echo "$s $R"; if [[ "$R" == *"end conflict 0"* && "$R" != *NOT* ]]; then L=$(echo "$R" | sed 's/.*len \([0-9]*\).*/\1/'); if [ $L -lt $B ]; then B=$L; cp /tmp/gr$s.txt route_best.txt; cp /tmp/route.json route_best.json; fi; fi; done; echo best $B; [ $B -lt 999999 ]
