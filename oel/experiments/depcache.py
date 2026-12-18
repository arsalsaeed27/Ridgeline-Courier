"""Dependency-aware caching of whole experiments, so that --quick only recomputes what a live
change really affects.

Each experiment declares (in run_all.py) the config values and the code it depends on:

    Experiment("heuristic_eval", run, fields=MAP + STOPS, code=SEARCH + (...), reduced_n=1)

The key is a hash of those config values and of the code files (CRLF normalised to LF, so a
Windows checkout gives the same key). After a run, the tables and figures it saved are copied to
cache/outputs/<name>/<key>/<mode>/ (cache/local/ after a live change; that one is not committed).
--quick: key found -> the files are copied back ("reused"); otherwise the experiment runs, in its
REDUCED form if it has one (files named *_quick, stamped "QUICK, n=..."); a full_only experiment
is skipped instead. A full run always
recomputes and stores.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import shutil
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np

from oel import stamp as stamps
from oel.config import ROOT

CACHE_ROOT = Path(__file__).resolve().parent / "cache"


@dataclass(frozen=True)
class Experiment:
    name: str
    run: Callable                    # run(cfg, log), or run(cfg, log, reduced=True)
    fields: tuple                    # Config attributes the results depend on
    code: tuple                      # files / folders (relative to the repo) they depend on
    reduced_n: str | None = None     # label of the reduced --quick form, e.g. "8"; None = no form
    full_only: bool = False          # too slow for --quick: reused if unchanged, else skipped


def code_fingerprint(paths, root: Path = ROOT) -> str:
    """Hash of every .py file in `paths`, with line endings normalised (CRLF -> LF)."""
    files = set()
    for p in paths:
        full = Path(root) / p
        files |= set(full.rglob("*.py")) if full.is_dir() else {full}
    h = hashlib.sha256()
    for f in sorted(files, key=lambda f: f.relative_to(root).as_posix()):
        h.update(f.relative_to(root).as_posix().encode())
        h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def _value(v):
    if isinstance(v, np.ndarray):
        return hashlib.sha256(np.ascontiguousarray(v).tobytes()).hexdigest()
    return v


def key_of(cfg, exp: Experiment, root: Path = ROOT) -> str:
    blob = {"fields": {f: _value(getattr(cfg, f)) for f in exp.fields},
            "code": code_fingerprint(exp.code, root)}
    return hashlib.sha256(json.dumps(blob, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _restore(folder: Path) -> None:
    meta = json.loads((folder / "meta.json").read_text())
    manifest = json.loads(stamps.MANIFEST.read_text()) if stamps.MANIFEST.exists() else {}
    for rel, line in meta["files"].items():
        target = stamps.MANIFEST.parent / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(folder / rel, target)
        manifest[rel] = line
    stamps.MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True))


STALE_LABEL = "STALE: from committed full run, not recomputed for this configuration"


def _last_full_record(cache_root: Path, name: str):
    """The configuration of the last FULL run of this experiment (what results/ still holds), or None."""
    path = cache_root / "outputs" / name / "last_full.json"
    return json.loads(path.read_text()) if path.exists() else None


def config_hash(cfg) -> str:
    """A hash of EVERY configuration value (arrays by content), so two configurations can be compared."""
    blob = {f.name: _value(getattr(cfg, f.name)) for f in dataclasses.fields(cfg)
            if f.name not in ("quick", "overrides", "overrides_text")}
    return hashlib.sha256(json.dumps(blob, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _write_last_full(cache_root: Path, name: str, cfg) -> None:
    """Written by the FULL run itself: which options it had, and a hash of the whole configuration."""
    folder = cache_root / "outputs" / name
    folder.mkdir(parents=True, exist_ok=True)
    record = {"computed_for": list(cfg.overrides), "config_hash": config_hash(cfg)}
    (folder / "last_full.json").write_text(json.dumps(record, indent=1))


def _store(folder: Path, paths, overrides=()) -> None:
    results = stamps.MANIFEST.parent
    manifest = json.loads(stamps.MANIFEST.read_text())
    if folder.exists():
        shutil.rmtree(folder)
    files = {}
    for path in dict.fromkeys(paths):
        rel = path.relative_to(results).as_posix()
        (folder / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, folder / rel)
        files[rel] = manifest[rel]
    (folder / "meta.json").write_text(json.dumps({"files": files, "computed_for": list(overrides)}, indent=1))


def run_experiment(exp: Experiment, cfg, log, cache_root: Path = CACHE_ROOT) -> str:
    """Run or restore one experiment. Returns what happened, for the summary."""
    t0 = time.perf_counter()
    key = key_of(cfg, exp)
    committed = cache_root / "outputs" / exp.name / key
    local = cache_root / "local" / "outputs" / exp.name / key
    if cfg.quick:
        for folder in (committed / "full", local / "full", committed / "quick", local / "quick"):
            if (folder / "meta.json").exists():
                _restore(folder)
                reduced = " (reduced QUICK files)" if folder.name == "quick" and exp.reduced_n else ""
                return f"reused{reduced}"
        if exp.full_only:
            # not recomputed in quick mode: say so, and say which configuration the output is from
            record = _last_full_record(cache_root, exp.name)
            computed = " ".join(record["computed_for"]) if record and record["computed_for"] else (
                "default configuration" if record else "no full run recorded")
            label = f"{STALE_LABEL}. Computed for: {computed}. This run: {' '.join(cfg.overrides) or 'default configuration'}"
            if log is not None:
                log.warning("%s: %s", exp.name, label)
            return label
    reduced = cfg.quick and exp.reduced_n is not None
    start = len(stamps.RECORDED)
    with stamps.quick_label(f"QUICK, n={exp.reduced_n}" if reduced else None):
        if exp.reduced_n is None:
            exp.run(cfg, log)
        else:
            exp.run(cfg, log, reduced=reduced)
    home = local if cfg.overrides else committed
    if not cfg.overrides and home.parent.exists():            # keep one committed copy per experiment
        for old in home.parent.iterdir():
            if old.name != key:
                shutil.rmtree(old)
    _store(home / ("quick" if cfg.quick else "full"), stamps.RECORDED[start:], cfg.overrides)
    if not cfg.quick:
        _write_last_full(cache_root, exp.name, cfg)
    what = f"recomputed (REDUCED: QUICK, n={exp.reduced_n})" if reduced else "recomputed"
    return f"{what} in {time.perf_counter() - t0:.0f} s"
