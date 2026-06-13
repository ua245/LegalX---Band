"""Load config/plans.yaml — subscription limits for Band Pro, Feather Premium, AIML."""

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from backend.config import ROOT

PLANS_PATH = ROOT / "config" / "plans.yaml"


@lru_cache
def load_plans() -> dict[str, Any]:
    if not PLANS_PATH.exists():
        return {}
    return yaml.safe_load(PLANS_PATH.read_text(encoding="utf-8")) or {}


def band_limits() -> dict[str, Any]:
    return load_plans().get("band", {})


def featherless_limits() -> dict[str, Any]:
    return load_plans().get("featherless", {})


def aiml_limits() -> dict[str, Any]:
    return load_plans().get("aiml", {})


def plans_summary() -> dict[str, Any]:
    return {
        "band": band_limits(),
        "featherless": featherless_limits(),
        "aiml": aiml_limits(),
    }
