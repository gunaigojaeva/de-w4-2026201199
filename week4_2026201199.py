"""Airflow DAG: week4_2026201199 — extract -> transform -> load, hər gün üçün (ds)."""
import os
import sys
from datetime import datetime, timedelta

# Layihə kökünü import yoluna əlavə edirik ki, src/ paketi tapılsın
PROJECT_ROOT = os.getenv("PIPELINE_ROOT", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

try:  # Airflow 3
    from airflow.sdk import DAG
    from airflow.providers.standard.operators.python import PythonOperator
except ImportError:  # Airflow 2
    from airflow import DAG
    from airflow.operators.python import PythonOperator


def _extract(ds, **_):
    from src.extract import extract
    return extract(ds)


def _transform(ds, **_):
    from src.transform import to_silver
    to_silver(ds)   # silver Parquet yazılır; gold load mərhələsində silver-dən hesablanır


def _load(ds, **_):
    import pandas as pd
    from src import config as C
    from src.transform import to_gold
    from src.load import load
    df = pd.read_parquet(C.SILVER / f"day={ds}" / "readings.parquet")
    return load(to_gold(df))


default_args = {
    "owner": "2026201199",
    "retries": 3,
    "retry_delay": timedelta(seconds=30),
    "retry_exponential_backoff": True,
}

with DAG(
    dag_id="week4_2026201199",
    start_date=datetime(2026, 11, 1),
    end_date=datetime(2026, 11, 7),
    schedule="@daily",
    catchup=True,
    max_active_runs=1,      # DuckDB faylına eyni anda bir yazıcı
    default_args=default_args,
    tags=["week4", "2026201199"],
) as dag:
    t_extract = PythonOperator(task_id="extract", python_callable=_extract)
    t_transform = PythonOperator(task_id="transform", python_callable=_transform)
    t_load = PythonOperator(task_id="load", python_callable=_load)
    t_extract >> t_transform >> t_load
