#!/usr/bin/env bash
# Ekran görüntüsü üçün: eyni günü iki dəfə işə salır, COUNT(*) dəyişmir.
set -e
DAY=${1:-2026-11-03}
whoami; date; echo "ID: 2026201199"
count() { python -c "import duckdb;c=duckdb.connect('data/gold.duckdb',read_only=True);print('COUNT(*) =',c.execute('select count(*) from gold_daily').fetchall()[0][0])"; }
echo "--- 1-ci run ($DAY)"; python -m src.pipeline --date "$DAY" 2>&1 | grep LOAD_DONE; count
echo "--- 2-ci run ($DAY)"; python -m src.pipeline --date "$DAY" 2>&1 | grep LOAD_DONE; count
