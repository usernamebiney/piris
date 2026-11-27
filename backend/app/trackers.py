import json
from functools import lru_cache
from typing import Optional
from .config import settings


@lru_cache(maxsize=1)
def load_tracker_dataset() -> dict[str, dict[str, str]]:
    with open(settings.TRACKERS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def get_base_domain(hostname: str) -> str:
    host = hostname.lower().strip().rstrip(".")
    parts = host.split(".")
    if len(parts) <= 2:
        return host
    # Handle common 2-level public suffixes (co.uk, com.au, co.in, org.uk, etc.)
    if parts[-1] in ("uk", "au", "in", "jp", "nz", "za", "br") and parts[-2] in ("co", "com", "org", "net", "gov", "ac"):
        return ".".join(parts[-3:]) if len(parts) >= 3 else host
    return ".".join(parts[-2:])


def match_tracker(hostname: str) -> Optional[dict[str, str]]:
    dataset = load_tracker_dataset()
    host = hostname.lower().strip().rstrip(".")
    parts = host.split(".")
    for i in range(len(parts) - 1):
        candidate = ".".join(parts[i:])
        if candidate in dataset:
            return dataset[candidate]
    return None
