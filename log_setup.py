import logging
from .config import LOG_FILE


def get_logger(name: str = "pipeline") -> logging.Logger:
    """Həm fayla (logs/pipeline.log), həm ekrana yazan logger. Bir dəfə qurulur."""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(module)s | %(message)s")
    fh = logging.FileHandler(LOG_FILE, encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(sh)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger
