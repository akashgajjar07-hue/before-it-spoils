"""DEC-020 zero-forecast safeguard, tested on hand-built inputs (no simulation)."""
import importlib.util
from pathlib import Path

import numpy as np

_p = Path(__file__).resolve().parents[1] / "tools" / "dec020_bread_low_alpha.py"
_spec = importlib.util.spec_from_file_location("dec020", _p)
dec020 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dec020)
guarded = dec020.guarded


def test_replaces_exact_zero_with_trailing_mean():
    values = np.array([0, 40, 42, 38, 44, 41, 39, 0, 43, 40], dtype=float)   # weekday of day 1 stuck at zero
    out, fired = guarded([0.0, 41.0], values, 10, used_prior=False)
    assert fired and out[0] == values.mean() and out[1] == 41.0


def test_never_fires_when_weekday_mean_positive():
    out, fired = guarded([3.0, 41.0], np.arange(10, dtype=float), 10, used_prior=False)
    assert not fired and list(out) == [3.0, 41.0]


def test_never_fires_when_all_history_zero_or_prior_used():
    assert guarded([0.0], np.zeros(10), 10, used_prior=False)[1] is False
    assert guarded([0.0], np.ones(10), 10, used_prior=True)[1] is False


def test_uses_only_trailing_window_up_to_decision_day():
    values = np.concatenate([np.full(30, 100.0), np.full(28, 10.0), np.full(5, 999.0)])
    out, fired = guarded([0.0], values, 58, used_prior=False)      # days after index 58 must be ignored
    assert fired and out[0] == 10.0
