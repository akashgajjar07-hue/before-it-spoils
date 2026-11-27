"""Frozen configuration loading. Refuses to run if a frozen file has changed since freezing."""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from functools import lru_cache

from . import paths

FROZEN_FILES = ("policies_frozen_v1.json", "experiment_frozen_v1.json")


class FrozenConfigError(RuntimeError):
    pass


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def frozen_hashes() -> dict:
    """Verify config/ against config/FROZEN_HASHES.txt and against the validation package copy."""
    want = {}
    for line in (paths.CONFIG / "FROZEN_HASHES.txt").read_text().splitlines():
        if line.strip():
            digest, name = line.split("  ", 1)
            want[name.split("/")[-1]] = digest
    got = {}
    for name in FROZEN_FILES:
        got[name] = sha256_file(paths.CONFIG / name)
        if want.get(name) != got[name]:
            raise FrozenConfigError(f"{name} hash {got[name][:12]}… does not match FROZEN_HASHES.txt — frozen config was modified")
        vcopy = paths.VALIDATION / "config" / name
        if vcopy.exists() and sha256_file(vcopy) != got[name]:
            raise FrozenConfigError(f"config/{name} differs from validation/config/{name}")
    return got


@lru_cache(maxsize=1)
def load() -> dict:
    hashes = frozen_hashes()
    pol = json.loads((paths.CONFIG / "policies_frozen_v1.json").read_text())
    exp = json.loads((paths.CONFIG / "experiment_frozen_v1.json").read_text())
    return {"policies_cfg": pol, "experiment": exp, "hashes": hashes}


@dataclass(frozen=True)
class SkuParams:
    sku: str
    mean_daily_units: float
    cv: float
    rsl_dist: tuple            # ((days, prob), ...)
    price: float
    cost: float
    case_pack: int
    moq: int
    lead_dist: tuple           # ((days, prob), ...)
    date_type: str

    @property
    def mean_rsl(self) -> float:
        return sum(d * p for d, p in self.rsl_dist)

    @property
    def max_rsl(self) -> int:
        return max(d for d, _ in self.rsl_dist)

    @property
    def mean_lead(self) -> float:
        return sum(d * p for d, p in self.lead_dist)

    @property
    def var_lead(self) -> float:
        m = self.mean_lead
        return sum(p * (d - m) ** 2 for d, p in self.lead_dist)

    def median_of(self, dist) -> int:
        acc = 0.0
        for d, p in sorted(dist):
            acc += p
            if acc >= 0.5 - 1e-12:
                return d
        return sorted(dist)[-1][0]

    @property
    def median_lead(self) -> int:
        return self.median_of(self.lead_dist)

    @property
    def median_rsl(self) -> int:
        return self.median_of(self.rsl_dist)


def skus(cfg=None) -> dict:
    cfg = cfg or load()
    out = {}
    for name, s in cfg["policies_cfg"]["common"]["skus"].items():
        out[name] = SkuParams(
            sku=name, mean_daily_units=float(s["mean_daily_units"]), cv=float(s["cv"]),
            rsl_dist=tuple(sorted((int(k), float(v)) for k, v in s["rsl_at_receipt_days"].items())),
            price=float(s["price_aed"]), cost=float(s["cost_aed"]), case_pack=int(s["case_pack"]), moq=int(s["moq"]),
            lead_dist=tuple(sorted((int(k), float(v)) for k, v in s["lead_time_days"].items())), date_type=s["date_type"])
    return out


def stores(cfg=None) -> dict:
    cfg = cfg or load()
    return {k: float(v) for k, v in cfg["policies_cfg"]["common"]["network"]["stores"].items()}


def alpha_grid(cfg=None) -> list:
    cfg = cfg or load()
    g = cfg["experiment"]["calibration"]["alpha_grid"]
    n = int(round((g["stop"] - g["start"]) / g["step"])) + 1
    return [round(g["start"] + i * g["step"], 3) for i in range(n)]


def common(cfg=None) -> dict:
    return (cfg or load())["policies_cfg"]["common"]


def experiment(cfg=None) -> dict:
    return (cfg or load())["experiment"]


def is_inf(x) -> bool:
    return isinstance(x, float) and math.isinf(x)
