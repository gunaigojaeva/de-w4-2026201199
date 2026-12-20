# Qərar jurnalı (DECISIONS.md) — ID 2026201199

## 1. Retry sayı və gecikmə
**Qərar:** hər səhifə üçün ilk cəhd + ən çox 6 təkrar (`MAX_RETRIES=6`). 503 və şəbəkə xətalarında eksponensial backoff + *full jitter*: `uniform(0, min(30, 0.5·2^n))` saniyə. 429-da serverin `Retry-After` başlığına hörmət edilir (2 s) + 0–0.5 s jitter. 404 kimi digər 4xx kodlar təkrar edilmir (sorğu səhvdir, təkrar kömək etməz). Timeout `(3.05, 10)` s.
**Rədd edilən alternativ:** sabit gecikmə ilə 3 təkrar (məs. hər dəfə 1 s), və ya `tenacity` kitabxanası.
**Səbəb:** xəta ehtimalı 24%-dir; 7 ardıcıl uğursuzluq ehtimalı 0.24⁷ ≈ 0.0005%, yəni 7 günlük backfill-də (56 səhifə) praktiki olaraq heç vaxt "təslim olmuruq", ən pis halda isə gözləmə 30 s ilə məhdudlaşır. Sabit gecikmədə minlərlə klient eyni anda qayıdıb serveri yenidən yükləyər (thundering herd); jitter onları zamanda səpələyir. Öz retry kodumu yazdım ki, hər qərarı loga yazım (`REQUEST`/`RETRY` sətirləri) və hesabatdakı rəqəmlər birbaşa logdan sayılsın.

## 2. İdempotentlik üsulu
**Qərar:** hər qat öz səviyyəsində idempotentdir:
- bronze: gün əvvəlcə müvəqqəti qovluğa yazılır, bütün səhifələr uğurla gələndən sonra `bronze/<tarix>/` qovluğu tamamilə əvəz olunur (yarımçıq data qalmır);
- silver: `silver/day=<tarix>/readings.parquet` hər run-da üzərinə yazılır, `(sensor, ts)` üzrə dublikatlar atılır;
- gold: DuckDB `INSERT … ON CONFLICT (sensor, day) DO UPDATE` (PRIMARY KEY `(sensor, day)`).
**Rədd edilən alternativ:** sadə `INSERT` (append) və ya "əvvəl `DELETE WHERE day = ?`, sonra `INSERT`".
**Səbəb:** append eyni günü iki dəfə işə salanda sətirləri ikiqat artırır. DELETE+INSERT işləyir, amma iki ayrı əmrdir və aralarında xəta olsa gün boş qala bilər; upsert tək atomik əmrdir və açarı cədvəlin özündə məcbur edir. Sübut: `logs/pipeline.log`-da `count_before=42 count_after=42`, `screenshots/` daxilində ekran.

## 3. Partisiyalama
**Qərar:** bronze və silver **gün** üzrə partisiyalanır (`bronze/2026-11-03/`, `silver/day=2026-11-03/`), Airflow-da hər run bir gündür (`ds`).
**Rədd edilən alternativ:** bütün günləri bir Parquet faylına yazmaq və ya sensor üzrə partisiyalamaq.
**Səbəb:** API sorğusu günə görədir, gold açarı `(sensor, day)`-dir və backfill gün-gün gedir; bir günü yenidən işə salanda yalnız o günün partisiyası dəyişir, qalanlarına toxunulmur. Gündə cəmi 144 sətir var, ona görə sensor üzrə əlavə bölmə çoxlu kiçik fayl yaradardı.

## 4. Baza: DuckDB
**Qərar:** gold cədvəli `data/gold.duckdb` faylında (DuckDB `ON CONFLICT` dəstəkləyir). Airflow DAG-da `max_active_runs=1`, çünki DuckDB faylına eyni anda bir proses yazır.
**Rədd edilən alternativ:** PostgreSQL.
**Səbəb:** server qurmadan Codespaces-də işləyir; həcm kiçikdir (7 gün × 6 sensor = 42 sətir).
