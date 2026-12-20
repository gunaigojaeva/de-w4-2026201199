# Süni intellektdən istifadə (AI_USAGE.md)

> Bu faylı öz həqiqi istifadənizə görə düzəldin. Aşağıdakı nümunədir.

| Harada | Necə | Mən nə etdim / yoxladım |
|---|---|---|
| `src/extract.py` — retry məntiqi | Claude ilə backoff + full jitter və `Retry-After` qaydasını müzakirə etdim | Logda `reason=retry_after` (429) və `reason=backoff` (503) sətirlərini yoxladım |
| `src/load.py` — DuckDB upsert | `ON CONFLICT (sensor, day) DO UPDATE` sintaksisini soruşdum | Eyni günü iki dəfə işə saldım, COUNT(*) 42 qaldı |
| `dags/week4_2026201199.py` | Airflow 2/3 import fərqini soruşdum | 1–7 noyabr backfill etdim, 7 run uğurlu oldu |
| `REPORT.md`, `DECISIONS.md` | Mətnin qaralamasını birlikdə hazırladıq | Bütün rəqəmləri öz `logs/pipeline.log` faylımdan `python -m src.log_stats` ilə yenidən saydım |

Hər funksiyanı izah edə bilirəm; şifahi müdafiədə retry parametri və ya xəta ehtimalı dəyişdiriləndə nəticəni izah edəcəyəm.
