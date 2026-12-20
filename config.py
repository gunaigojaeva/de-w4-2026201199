"""Ümumi parametrlər. Hamısı mühit dəyişəni ilə dəyişdirilə bilər (şifahi müdafiə üçün rahatdır)."""
import os
from pathlib import Path

STUDENT_ID = os.getenv("STUDENT_ID", "2026201199")
BASE_URL = os.getenv("API_URL", "http://localhost:8000/v1/readings")
PER_PAGE = int(os.getenv("PER_PAGE", "20"))

# Retry parametrləri
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "6"))        # ilk cəhddən sonra ən çox neçə təkrar
BACKOFF_BASE = float(os.getenv("BACKOFF_BASE", "0.5"))  # saniyə: 0.5, 1, 2, 4, 8 ...
BACKOFF_MAX = float(os.getenv("BACKOFF_MAX", "30"))     # bir gözləmənin yuxarı həddi
TIMEOUT = (3.05, 10)                                    # (connect, read) saniyə

PM25_LIMIT = 35.0

ROOT = Path(os.getenv("PIPELINE_ROOT", Path(__file__).resolve().parents[1]))
DATA = ROOT / "data"
BRONZE = DATA / "bronze"
SILVER = DATA / "silver"
GOLD_DB = DATA / "gold.duckdb"
LOG_FILE = ROOT / "logs" / "pipeline.log"
