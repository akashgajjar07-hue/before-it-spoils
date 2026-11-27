"""Independent, reproducible random streams.

External streams (shared by every policy for a given seed × store × SKU — common random numbers):
  daily_demand, intraday, lead_time, rsl, picking, inv_error
Each external stream is consumed a FIXED number of times per simulated day regardless of policy behaviour, so a
policy's decisions can never shift another stream. The internal `projection` stream is created per decision from
(seed, store, sku, policy, day) and never touches external streams.
"""
from __future__ import annotations

import zlib

import numpy as np

EXTERNAL = ("daily_demand", "intraday", "lead_time", "rsl", "picking", "inv_error")


def _crc(s: str) -> int:
    return zlib.crc32(s.encode("utf-8")) & 0xFFFFFFFF


def external_streams(seed: int, store: str, sku: str) -> dict:
    out = {}
    for i, name in enumerate(EXTERNAL):
        ss = np.random.SeedSequence(entropy=[int(seed), _crc(store), _crc(sku), 0xB15], spawn_key=(i,))
        out[name] = np.random.Generator(np.random.PCG64(ss))
    return out


def projection_stream(seed: int, store: str, sku: str, policy: str, day: int) -> np.random.Generator:
    ss = np.random.SeedSequence(entropy=[int(seed), _crc(store), _crc(sku), _crc(policy), int(day), 0x9E37])
    return np.random.Generator(np.random.PCG64(ss))
