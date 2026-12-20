# Həftə 4 — Hesabat (REPORT.md)

**Ad, soyad:** ______________________ · **Tələbə ID:** 2026201199 · **Qrup:** M656a

> ⚠️ Bölmə 3-dəki rəqəmlər `logs/pipeline.log`-dan götürülür. API-nin xətaları təsadüfidir, ona görə öz run-ınızdan sonra `python -m src.log_stats` işlədib rəqəmləri **öz logunuzdakı** ilə əvəz edin. Gold nəticələri (bölmə 4) ID-yə görə deterministikdir və dəyişməməlidir.

## 1. API-nin kəşfi
- `python mock_api_w4.py 2026201199` → `şəhər=Qəbələ sensor sayı=6` (sensorlar `S15-1 … S15-6`).
- Bir gün = 6 sensor × 24 saat = **144 oxunuş**. `per_page=20` ilə **8 səhifə** (7 × 20 + 4); 9-cu səhifə boş `items: []` qaytarır.
- Görülən status kodları: **200**, **503** (Service Unavailable) və **429** (Too Many Requests, `Retry-After: 2` başlığı ilə). Səhv yol üçün 404.
- Xəta ehtimalı kodda `FAIL = 0.15 + (ID % 10)/100 = 0.24`: təxminən 8% 429, 16% 503.

## 2. Pipeline
extract (bronze JSON) → transform (silver Parquet, gold aqreqat) → load (DuckDB upsert). Ətraflı: `README.md`, qərarlar: `DECISIONS.md`.

## 3. Logdan rəqəmlər (`logs/pipeline.log`, `python -m src.log_stats`)
Əhatə: Airflow backfill 2026-11-01 … 2026-11-07 (7 gün) + idempotentlik sınağı üçün 2026-11-03-ün 2 əlavə run-ı = 9 gün-run, 72 uğurlu səhifə.

| Göstərici | Dəyər |
|---|---|
| Cəmi HTTP sorğu | **95** |
| 200 | 72 |
| 429 | **4** |
| 503 | **19** |
| Təkrar cəhd (RETRY sətirləri) | **23** |
| Təslim olma (GIVE_UP) | 0 |
| Ən uzun gözləmə | **2.45 s** (429, `Retry-After` + jitter; date=2026-11-03 page=6) |

Müşahidə: xətaların payı 23/95 ≈ 24% — koddakı `FAIL=0.24` ilə üst-üstə düşür. 503-lərdə backoff qısa (0–0.5 s, sonra 0–1 s…) olduğundan ən uzun gözləmələr həmişə 429-dan gəlir.

## 4. Gold nəticələri (`gold_daily`, 7 gün × 6 sensor = 42 sətir)
**PM2.5 həddini (35) ən çox aşan sensor və gün: `S15-3`, 2026-11-07 — 9 saat** (həmin gün max PM2.5 = 52.2, orta temp 11.75 °C).

| sensor | gün | PM2.5>35 saat | max PM2.5 |
|---|---|---|---|
| S15-3 | 2026-11-07 | 9 | 52.2 |
| S15-2 | 2026-11-05 | 8 | 56.1 |
| S15-2 | 2026-11-01 | 8 | 46.6 |
| S15-6 | 2026-11-01 | 7 | 45.3 |
| S15-1 | 2026-11-04 | 7 | 43.7 |

Həftəlik cəmdə ən çox aşan sensor `S15-2` (35 saat); ən yüksək tək ölçmə `S15-5` (60.9).

Sorğu:
```sql
SELECT sensor, day, hours_pm25_over_35, max_pm25
FROM gold_daily ORDER BY hours_pm25_over_35 DESC, max_pm25 DESC LIMIT 5;
```

## 5. İdempotentlik sübutu
Eyni günü (2026-11-03) iki dəfə işə saldıqda logda:
```
LOAD_DONE upserted=6 count_before=42 count_after=42
LOAD_DONE upserted=6 count_before=42 count_after=42
```
Ekran: `screenshots/idempotency.png` (`./idempotency_demo.sh`).

## 6. Airflow
DAG `week4_2026201199`: `extract → transform → load`, `retries=3`, eksponensial retry, `ds` hər taskda gün parametri kimi. `airflow backfill create --dag-id week4_2026201199 --from-date 2026-11-01 --to-date 2026-11-07` → 7 uğurlu run. Ekranlar: `screenshots/airflow_graph.png`, `airflow_runs.png`, `airflow_task_log.png`.

## 7. Sınadığım alətlər (məsləhətlər)
- `curl -i "http://localhost:8000/v1/readings?date=2026-11-03"`: 429 cavabında `Retry-After: 2` başlığını gördüm — retry kodunun bu başlığı oxuması lazım olduğunu buradan bildim.
- `curl -s … | jq '.items[0]'`: Python yazmadan cavabın quruluşunu (`sensor, city, ts, temp_c, pm25`) gördüm.
- `airflow dags test week4_2026201199 2026-11-03`: UI açmadan DAG-ı terminalda bir dəfə işlədib import xətalarını tez tapdım.
- Jitter sualı: minlərlə klient eyni anda "2 s gözlə" desə, server 2 s sonra eyni zirvəni yenidən alır; jitter qayıdışları zamana yayır.
