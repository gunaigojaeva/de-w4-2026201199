# de-w4-2026201199 — Etibarsız API-dən idempotent pipeline

Fərdi API: `python mock_api_w4.py 2026201199` → şəhər **Qəbələ**, **6 sensor** (S15-1 … S15-6), xəta ehtimalı 24%.

```
API (localhost:8000) → extract (retry/backoff/Retry-After, səhifələr generatorla)
   → data/bronze/<tarix>/page_<n>.json
   → transform → data/silver/day=<tarix>/readings.parquet
   → gold (sensor, gün): orta temp, max PM2.5, PM2.5>35 saat sayı
   → load: DuckDB gold_daily, ON CONFLICT (sensor, day) DO UPDATE
```

## İşə salma
```bash
pip install -r requirements.txt
python mock_api_w4.py 2026201199          # 1-ci terminal
python -m src.pipeline --date 2026-11-03  # 2-ci terminal
python -m src.pipeline --start 2026-11-01 --end 2026-11-07
./idempotency_demo.sh 2026-11-03          # COUNT(*) dəyişmir
python -m src.log_stats                   # REPORT.md üçün rəqəmlər
```
Retry parametrləri mühit dəyişəni ilə: `MAX_RETRIES=2 BACKOFF_BASE=1 python -m src.pipeline --date 2026-11-03`.

## Struktur
- `src/extract.py` — timeout, status kodu qərarı, eksponensial backoff + jitter, `Retry-After`, `iter_pages()` generatoru
- `src/transform.py` — silver Parquet (tiplər) və gold aqreqatlar
- `src/load.py` — DuckDB upsert
- `dags/week4_2026201199.py` — Airflow DAG (extract → transform → load, `ds`, `retries`)
- `logs/pipeline.log` — pipeline logu (hesabatın mənbəyi)
- `REPORT.md`, `DECISIONS.md`, `AI_USAGE.md`, `screenshots/`
