"""Single source of truth for repository paths."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(os.environ.get("BIS_ROOT", Path(__file__).resolve().parents[2]))
CONFIG = ROOT / "config"
DECISIONS = CONFIG / "decisions"
AUTHORIZATION = CONFIG / "authorization" / "AUTHORIZATION.json"
VALIDATION = ROOT / "validation"
DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
MANIFESTS = DATA / "manifests"
REPORTS = ROOT / "reports"
FRN_REPORT = REPORTS / "frn_full"
OUTPUTS = ROOT / "outputs"
RESEARCH_OUT = OUTPUTS / "research"
SYNTHETIC_OUT = OUTPUTS / "synthetic_demo"
EXPLORATORY_OUT = OUTPUTS / "exploratory_quick"
STATE = OUTPUTS / "state" / "stages.json"
DELIVERABLES = ROOT / "deliverables"
SQL = ROOT / "sql"
FRONTEND_SRC = ROOT / "frontend" / "src"
SCHEMAS = ROOT / "frontend" / "schemas"
SITE = ROOT / "site"


def ensure(*dirs: Path) -> None:
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
