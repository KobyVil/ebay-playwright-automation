from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

import yaml

ROOT = Path(__file__).resolve().parent.parent


def load_settings() -> Dict[str, Any]:
    with open(ROOT / "config" / "settings.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_scenarios() -> List[Dict[str, Any]]:
    with open(ROOT / "data" / "search_scenarios.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)["scenarios"]
