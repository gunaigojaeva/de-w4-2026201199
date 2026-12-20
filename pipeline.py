"""CLI: python -m src.pipeline --date 2026-11-03   və ya   --start 2026-11-01 --end 2026-11-07"""
import argparse
import datetime as dt

from .extract import extract
from .load import load
from .log_setup import get_logger
from .transform import transform

log = get_logger()


def run_day(day: str) -> None:
    log.info("RUN_START date=%s", day)
    extract(day)
    gold = transform(day)
    load(gold)
    log.info("RUN_END date=%s", day)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date")
    ap.add_argument("--start")
    ap.add_argument("--end")
    a = ap.parse_args()
    if a.date:
        days = [a.date]
    else:
        s, e = dt.date.fromisoformat(a.start), dt.date.fromisoformat(a.end)
        days = [(s + dt.timedelta(d)).isoformat() for d in range((e - s).days + 1)]
    for d in days:
        run_day(d)


if __name__ == "__main__":
    main()
