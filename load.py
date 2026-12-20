"""Load: gold cədvəlinə (sensor, day) açarı ilə idempotent UPSERT (DuckDB ON CONFLICT)."""
import duckdb
import pandas as pd

from . import config as C
from .log_setup import get_logger

log = get_logger()

DDL = """
CREATE TABLE IF NOT EXISTS gold_daily (
    sensor              VARCHAR NOT NULL,
    day                 DATE    NOT NULL,
    city                VARCHAR,
    avg_temp_c          DOUBLE,
    max_pm25            DOUBLE,
    hours_pm25_over_35  INTEGER,
    n_readings          INTEGER,
    loaded_at           TIMESTAMP DEFAULT current_timestamp,
    PRIMARY KEY (sensor, day)
)"""

UPSERT = """
INSERT INTO gold_daily (sensor, day, city, avg_temp_c, max_pm25, hours_pm25_over_35, n_readings, loaded_at)
SELECT sensor, day, city, avg_temp_c, max_pm25, hours_pm25_over_35, n_readings, current_timestamp FROM g
ON CONFLICT (sensor, day) DO UPDATE SET
    city = excluded.city,
    avg_temp_c = excluded.avg_temp_c,
    max_pm25 = excluded.max_pm25,
    hours_pm25_over_35 = excluded.hours_pm25_over_35,
    n_readings = excluded.n_readings,
    loaded_at = excluded.loaded_at
"""


def load(gold: pd.DataFrame, db_path=None) -> int:
    con = duckdb.connect(str(db_path or C.GOLD_DB))
    try:
        con.execute(DDL).fetchall()
        before = con.execute("SELECT COUNT(*) FROM gold_daily").fetchall()[0][0]
        con.register("g", gold)
        con.execute(UPSERT).fetchall()
        after = con.execute("SELECT COUNT(*) FROM gold_daily").fetchall()[0][0]
    finally:
        con.close()
    log.info("LOAD_DONE upserted=%d count_before=%d count_after=%d", len(gold), before, after)
    return after
