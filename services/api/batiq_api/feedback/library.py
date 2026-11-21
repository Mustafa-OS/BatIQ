from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from ..schemas import DrillOut

_PATH = Path(__file__).with_name("drills.json")


@lru_cache
def _raw() -> dict:
    return json.loads(_PATH.read_text())


def library_source() -> str:
    return _raw()["source"]


@lru_cache
def drills() -> dict[str, DrillOut]:
    out = {}
    for d in _raw()["drills"]:
        out[d["id"]] = DrillOut(**d, source=_raw()["source"], review_status="pending_expert_review")
    return out


def drills_for(action: str) -> list[DrillOut]:
    return [d for d in drills().values() if d.action == action]


def drill_for_metric(action: str, metric_key: str) -> DrillOut | None:
    for d in drills_for(action):
        if metric_key in d.targets:
            return d
    return None
