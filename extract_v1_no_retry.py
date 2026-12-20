"""Extract (v1, retry-sız): səhifələri generatorla oxuyur, xətada dərhal dayanır."""
import json
import shutil
from typing import Iterator

import requests

from . import config as C
from .log_setup import get_logger

log = get_logger()


class ApiError(Exception):
    pass


def fetch_page(session: requests.Session, day: str, page: int) -> dict:
    params = {"date": day, "page": page, "per_page": C.PER_PAGE}
    resp = session.get(C.BASE_URL, params=params, timeout=C.TIMEOUT)
    log.info("REQUEST date=%s page=%d attempt=1 status=%d", day, page, resp.status_code)
    if resp.status_code != 200:
        raise ApiError(f"{resp.status_code}: date={day} page={page}")
    return resp.json()


def iter_pages(day: str) -> Iterator[tuple[int, dict]]:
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
    out = C.BRONZE / day
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    n = 0
    for page, payload in iter_pages(day):
        (out / f"page_{page}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
        n += len(payload["items"])
    log.info("EXTRACT_DONE date=%s items=%d", day, n)
    return n
