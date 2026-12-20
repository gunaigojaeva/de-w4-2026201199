"""Extract: etibarsız API-dən bütün səhifələri retry + backoff + jitter ilə oxuyub bronze-a yazır."""
import json
import random
import shutil
import time
from typing import Iterator

import requests

from . import config as C
from .log_setup import get_logger

log = get_logger()

RETRYABLE = {429, 500, 502, 503, 504}


class ApiError(Exception):
    pass


def backoff_delay(attempt: int) -> float:
    """Eksponensial backoff + 'full jitter': [0, min(MAX, BASE * 2^attempt)] aralığında təsadüfi."""
    cap = min(C.BACKOFF_MAX, C.BACKOFF_BASE * (2 ** attempt))
    return random.uniform(0, cap)


def fetch_page(session: requests.Session, day: str, page: int) -> dict:
    """Bir səhifəni gətirir. Statusa görə qərar verir:
    200 -> qaytar; 429 -> Retry-After qədər gözlə; 5xx/timeout -> backoff+jitter; digər 4xx -> dərhal xəta."""
    params = {"date": day, "page": page, "per_page": C.PER_PAGE}
    for attempt in range(C.MAX_RETRIES + 1):
        try:
            resp = session.get(C.BASE_URL, params=params, timeout=C.TIMEOUT)
            status = resp.status_code
        except (requests.Timeout, requests.ConnectionError) as exc:
            status, resp = None, None
            log.warning("REQUEST date=%s page=%d attempt=%d status=NETWORK_ERROR err=%s",
                        day, page, attempt + 1, type(exc).__name__)
        else:
            log.info("REQUEST date=%s page=%d attempt=%d status=%d", day, page, attempt + 1, status)
            if status == 200:
                return resp.json()
            if status not in RETRYABLE:
                raise ApiError(f"{status} qaytarıldı (təkrar edilmir): date={day} page={page}")

        if attempt == C.MAX_RETRIES:
            break

        if status == 429 and resp is not None and resp.headers.get("Retry-After"):
            # Serverin dediyinə hörmət + kiçik jitter (minlərlə klient eyni anda qayıtmasın)
            wait = float(resp.headers["Retry-After"]) + random.uniform(0, 0.5)
            reason = "retry_after"
        else:
            wait = backoff_delay(attempt)
            reason = "backoff"
        log.info("RETRY date=%s page=%d next_attempt=%d status=%s wait=%.2fs reason=%s",
                 day, page, attempt + 2, status, wait, reason)
        time.sleep(wait)

    log.error("GIVE_UP date=%s page=%d after %d attempts", day, page, C.MAX_RETRIES + 1)
    raise ApiError(f"{C.MAX_RETRIES + 1} cəhddən sonra uğursuz: date={day} page={page}")


def iter_pages(day: str) -> Iterator[tuple[int, dict]]:
    """Generator: boş və ya natamam səhifə gələnə qədər bütün səhifələri ardıcıl verir."""
    page = 1
    with requests.Session() as s:
        while True:
            payload = fetch_page(s, day, page)
            items = payload.get("items", [])
            if not items:
                return
            yield page, payload
            if len(items) < C.PER_PAGE:
                return
            page += 1


def extract(day: str) -> int:
    """Günün bütün səhifələrini bronze/<day>/page_<n>.json kimi yazır. Qovluq əvvəlcə təmizlənir (idempotent)."""
    out = C.BRONZE / day
    tmp = C.BRONZE / f".{day}.tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    n_pages = n_items = 0
    for page, payload in iter_pages(day):
        (tmp / f"page_{page}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
        n_pages += 1
        n_items += len(payload["items"])
    # Hamısı uğurla gəldisə köhnə qovluğu atomik əvəz edirik (yarımçıq bronze qalmır)
    shutil.rmtree(out, ignore_errors=True)
    tmp.rename(out)
    log.info("EXTRACT_DONE date=%s pages=%d items=%d", day, n_pages, n_items)
    return n_items
