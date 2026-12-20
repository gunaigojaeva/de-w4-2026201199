"""Transform: bronze JSON -> silver Parquet (tiplənmiş) -> gold aqreqatlar."""
import json

import pandas as pd

from . import config as C
from .log_setup import get_logger

log = get_logger()


def to_silver(day: str) -> pd.DataFrame:
    files = sorted((C.BRONZE / day).glob("page_*.json"), key=lambda p: int(p.stem.split("_")[1]))
    if not files:
        raise FileNotFoundError(f"bronze/{day} boşdur — əvvəl extract işləyin")
    rows = [it for f in files for it in json.loads(f.read_text(encoding="utf-8"))["items"]]
    df = pd.DataFrame(rows)
    df = df.astype({"sensor": "string", "city": "string", "temp_c": "float64", "pm25": "float64"})
    df["ts"] = pd.to_datetime(df["ts"], format="%Y-%m-%dT%H:%M:%S")
    df["day"] = df["ts"].dt.date
    before = len(df)
    df = df.drop_duplicates(subset=["sensor", "ts"], keep="last")
    out_dir = C.SILVER / f"day={day}"
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out_dir / "readings.parquet", index=False)   # partisiya üzərinə yazılır -> idempotent
    log.info("SILVER_DONE date=%s rows=%d duplicates_dropped=%d", day, len(df), before - len(df))
    return df


def to_gold(df: pd.DataFrame) -> pd.DataFrame:
    gold = (df.assign(over=df["pm25"] > C.PM25_LIMIT)
              .groupby(["sensor", "day"], as_index=False)
              .agg(city=("city", "first"),
                   avg_temp_c=("temp_c", "mean"),
                   max_pm25=("pm25", "max"),
                   hours_pm25_over_35=("over", "sum"),
                   n_readings=("ts", "count")))
    gold["avg_temp_c"] = gold["avg_temp_c"].round(2)
    gold["hours_pm25_over_35"] = gold["hours_pm25_over_35"].astype(int)
    log.info("GOLD_DONE days=%s rows=%d", sorted({str(d) for d in gold['day']}), len(gold))
    return gold


def transform(day: str) -> pd.DataFrame:
    return to_gold(to_silver(day))
