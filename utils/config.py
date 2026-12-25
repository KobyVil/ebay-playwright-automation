# Loads the YAML files: run settings and test scenarios.
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

import yaml

# project root folder, so paths work from any working directory
ROOT = Path(__file__).resolve().parent.parent


# browser and run options from config/settings.yaml
def load_settings() -> Dict[str, Any]:
    with open(ROOT / "config" / "settings.yaml", encoding="utf-8") as fh:  # open the file
        return yaml.safe_load(fh)  # turn YAML into a Python dictionary


# the list of search scenarios from data/search_scenarios.yaml
def load_scenarios() -> List[Dict[str, Any]]:
    with open(ROOT / "data" / "search_scenarios.yaml", encoding="utf-8") as fh: # close the file after safe_load is over
        return yaml.safe_load(fh)["scenarios"]  # return only the list under 'scenarios'
