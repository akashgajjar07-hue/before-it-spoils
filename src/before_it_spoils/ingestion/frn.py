"""Stage A data inspection wrapper + snapshot authenticity checks.

Uses validation/frn_inspect_v3.py unchanged (18 gates, exit codes 0/2/1). A snapshot is accepted for research only if
it was downloaded in Hub mode for the official repository at a pinned commit and every file still matches the
manifest. A synthetic fixture or a hand-written local manifest cannot pass: the manifest repo must be the official
one, the inspection must have run in Hub mode (no --local-dir), the revision must be a 40-hex SHA equal to
frn_revision.txt, the acceptance report must be FULL scope, and EVIDENCE_SHA256.txt must match. This is integrity
checking, not cryptographic proof against deliberate local tampering; `--reverify-remote` re-fetches the Hub manifest.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from .. import paths, state

REPO = "Dingdong-Inc/FreshRetailNet-50K"
EVIDENCE_FILES = ("frn_acceptance.json", "frn_acceptance.md", "snapshot_manifest.json", "selected_series.csv",
                  "run_manifest.json")


class SnapshotNotAuthenticated(RuntimeError):
    pass


def inspector_module():
    spec = importlib.util.spec_from_file_location("frn_inspect_v3", paths.VALIDATION / "frn_inspect_v3.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def inspect_data(revision: str | None = None) -> int:
    out = paths.FRN_REPORT
    out.mkdir(parents=True, exist_ok=True)
    script = str(paths.VALIDATION / "frn_inspect_v3.py")
    if revision is None:
        r = subprocess.run([sys.executable, "-I", script, "resolve"], capture_output=True, text=True)
        if r.returncode != 0:
            print(r.stderr, file=sys.stderr)
            state.mark("inspect-data", "failed", reason="could not resolve revision")
            return 1
        revision = r.stdout.strip().splitlines()[-1]
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        print(f"Resolved revision is not a 40-hex SHA: {revision!r}", file=sys.stderr)
        return 1
    (out / "frn_revision.txt").write_text(revision + "\n")
    print(f"Pinned FreshRetailNet-50K revision: {revision}")
    code = subprocess.call([sys.executable, "-I", script, "run", "--revision", revision, "--out", str(out)])
    if code == 1 or not (out / "frn_acceptance.json").exists():
        state.mark("inspect-data", "failed", exit_code=code)
        return 1
    write_evidence(out)
    paths.MANIFESTS.mkdir(parents=True, exist_ok=True)
    for name in ("snapshot_manifest.json", "frn_acceptance.json", "frn_revision.txt", "EVIDENCE_SHA256.txt"):
        if (out / name).exists():
            shutil.copy2(out / name, paths.MANIFESTS / name)
    state.mark("inspect-data", "completed" if code == 0 else "failed", exit_code=code, revision=revision)
    return code


def write_evidence(out: Path):
    lines = [f"{sha256(paths.VALIDATION / 'frn_inspect_v3.py')}  validation/frn_inspect_v3.py"]
    for name in EVIDENCE_FILES + ("frn_revision.txt",):
        p = out / name
        if p.exists():
            lines.append(f"{sha256(p)}  {name}")
    (out / "EVIDENCE_SHA256.txt").write_text("\n".join(lines) + "\n")


def authenticated_snapshot(reverify_remote: bool = False) -> dict:
    out = paths.FRN_REPORT
    need = ["snapshot_manifest.json", "frn_acceptance.json", "run_manifest.json", "EVIDENCE_SHA256.txt", "frn_revision.txt"]
    missing = [n for n in need if not (out / n).exists()]
    if missing:
        raise SnapshotNotAuthenticated(f"missing inspection artefacts {missing} — run `./bis inspect-data`")
    man = json.loads((out / "snapshot_manifest.json").read_text())
    acc = json.loads((out / "frn_acceptance.json").read_text())
    run = json.loads((out / "run_manifest.json").read_text())
    rev = (out / "frn_revision.txt").read_text().strip()
    problems = []
    if man.get("repo") != REPO:
        problems.append(f"manifest repo is {man.get('repo')!r}, not the official {REPO}")
    if not re.fullmatch(r"[0-9a-f]{40}", str(man.get("revision"))) or man.get("revision") != rev:
        problems.append("manifest revision is not the pinned 40-hex SHA in frn_revision.txt")
    if run.get("args", {}).get("local_dir"):
        problems.append("inspection ran in --local-dir mode; research requires a Hub-mode download")
    if acc["run"]["scope"] != "FULL" or acc["run"]["revision"] != rev:
        problems.append("acceptance report is not FULL scope at the pinned revision")
    for line in (out / "EVIDENCE_SHA256.txt").read_text().splitlines():
        if not line.strip():
            continue
        digest, name = line.split("  ", 1)
        p = paths.ROOT / name if name.startswith("validation/") else out / name
        if not p.exists() or sha256(p) != digest:
            problems.append(f"evidence hash mismatch for {name}")
    data_root = out / "data"
    for f in man["files"]:
        p = data_root / f["path"]
        if not p.exists():
            problems.append(f"data file missing: {f['path']}")
        elif f.get("sha256") and sha256(p) != f["sha256"]:
            problems.append(f"data file altered: {f['path']}")
    if reverify_remote:
        mod = inspector_module()
        from huggingface_hub import HfApi
        remote = mod.remote_manifest(HfApi(), REPO, rev)
        if [(x["path"], x["size"], x["sha256"]) for x in remote["files"]] != [(x["path"], x["size"], x["sha256"]) for x in man["files"]]:
            problems.append("local manifest differs from the live Hub manifest at the pinned revision")
    if problems:
        raise SnapshotNotAuthenticated("; ".join(problems))
    return {"manifest": man, "acceptance": acc, "revision": rev, "data_root": data_root,
            "licence": man.get("licence"), "manifest_sha256": sha256(out / "snapshot_manifest.json")}
