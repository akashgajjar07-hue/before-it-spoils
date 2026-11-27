"""Task execution with checkpointing, deterministic resumption and safe parallelism.

Each task = (kind, scenario, policy, store, sku, alpha, seeds). Results depend only on the task definition and the
context hash (frozen config + decisions + profiles), never on scheduling order. Completed tasks are written
atomically to <out>/tasks/<task_hash>.json and skipped on resume.
"""
from __future__ import annotations

import concurrent.futures as cf
import hashlib
import json
import os
import sys
import time
from pathlib import Path

from . import records, simulate

_CTX = None
_DEC_OPTS = None


def context_hash(ctx: dict, extra: dict | None = None) -> str:
    payload = {"hashes": ctx["hashes"], "opts": {k: {kk: vv for kk, vv in v.items()} for k, v in ctx["opts"].items()},
               "profiles": ctx["profiles"].get("_hash"), "mode": ctx["mode"], "extra": extra or {},
               "engine_version": ENGINE_VERSION}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


ENGINE_VERSION = "1.0.0"


def task_id(t: dict, ctx_hash: str) -> str:
    s = json.dumps({**t, "ctx": ctx_hash}, sort_keys=True)
    return hashlib.sha256(s.encode()).hexdigest()[:24]


def _init(ctx, dec_opts):
    global _CTX, _DEC_OPTS
    _CTX, _DEC_OPTS = ctx, dec_opts
    os.environ.setdefault("OMP_NUM_THREADS", "1")


def _execute(t: dict) -> dict:
    rows = []
    for seed in t["seeds"]:
        res = simulate.run(t["policy"], t["alpha"], t["store"], t["sku"], seed, t["scenario"], _CTX,
                           decision_opts=_DEC_OPTS)
        rows.append(records.compact(res))
    return {"task": t, "fields": list(records.FIELDS), "rows": rows}


def run_tasks(tasks: list, out_dir: Path, ctx: dict, dec_opts: dict, workers: int | None = None, label: str = "") -> list:
    out_dir = Path(out_dir)
    tdir = out_dir / "tasks"
    tdir.mkdir(parents=True, exist_ok=True)
    ch = context_hash(ctx)
    (out_dir / "context.json").write_text(json.dumps({"context_hash": ch, "mode": ctx["mode"],
                                                      "config_hashes": ctx["hashes"]}, indent=1))
    todo, done = [], []
    for t in tasks:
        tid = task_id(t, ch)
        p = tdir / f"{tid}.json"
        if p.exists():
            try:
                json.loads(p.read_text())
                done.append(p)
                continue
            except json.JSONDecodeError:
                p.unlink()
        todo.append((tid, t))
    total = len(tasks)
    print(f"[{label}] {total} tasks · {len(done)} already complete (resumed) · {len(todo)} to run", flush=True)
    if not todo:
        return done
    workers = workers or max(1, (os.cpu_count() or 2) - 2)
    t0 = time.time()
    n = 0

    def _write(tid, payload):
        p = tdir / f"{tid}.json"
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload))
        tmp.replace(p)
        return p

    if workers == 1:
        _init(ctx, dec_opts)
        for tid, t in todo:
            done.append(_write(tid, _execute(t)))
            n += 1
            _progress(label, n, len(todo), t0)
    else:
        with cf.ProcessPoolExecutor(max_workers=workers, initializer=_init, initargs=(ctx, dec_opts)) as ex:
            futs = {ex.submit(_execute, t): tid for tid, t in todo}
            for f in cf.as_completed(futs):
                done.append(_write(futs[f], f.result()))
                n += 1
                _progress(label, n, len(todo), t0)
    print(f"[{label}] complete in {time.time() - t0:.0f}s → {tdir}", flush=True)
    return done


def _progress(label, n, total, t0):
    if n == total or n % max(1, total // 50) == 0:
        el = time.time() - t0
        eta = el / n * (total - n)
        print(f"[{label}] {n}/{total} ({100 * n / total:.0f}%) elapsed {el:.0f}s eta {eta:.0f}s", flush=True)
        sys.stdout.flush()


def load_results(out_dir: Path) -> list:
    out = []
    for p in sorted((Path(out_dir) / "tasks").glob("*.json")):
        d = json.loads(p.read_text())
        out.append({"task": d["task"], "records": records.as_dicts(d["rows"])})
    return out
