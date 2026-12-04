"""The dependency cache: what is reused and what is recomputed after a live change."""
import pandas as pd
import pytest

import run_all
from oel import stamp as st
from oel.config import parse_cli
from oel.experiments import depcache


def keys(argv):
    cfg = parse_cli(argv)
    return {e.name: depcache.key_of(cfg, e) for e in run_all.EXPERIMENTS}


def changed(argv) -> set:
    base, new = keys([]), keys(argv)
    return {name for name in base if base[name] != new[name]}


def test_nothing_changed():
    assert changed(["--quick"]) == set()


def test_slip_only_reruns_simulations():
    assert changed(["--slip", "0.5"]) == {"standin_demo", "fuel_reserve", "eval_along_route", "cost_gap"}


def test_rival_depth_reruns_game_experiments_only():
    names = changed(["--rival-depth", "4"])
    assert names == {"standin_demo", "fuel_reserve", "minimax_nodes", "slip_analysis", "cost_gap"}


def test_moved_stop_reruns_planning_and_everything_downstream():
    names = changed(["--stop", "2=14,23"])
    assert {"heuristic_eval", "weighted_astar", "standin_demo", "fuel_reserve", "eval_along_route",
            "minimax_nodes", "slip_analysis", "cost_gap"} == names
    # these don't use our stops (they draw their own), so they are correctly reused
    assert {"search_small", "memory_limit", "heuristic_scenarios"}.isdisjoint(names)


def test_no_hills_reruns_everything():
    assert changed(["--no-hills"]) == {e.name for e in run_all.EXPERIMENTS}


def test_fingerprint_ignores_line_endings(tmp_path):
    (tmp_path / "pkg").mkdir()
    f = tmp_path / "pkg" / "a.py"
    f.write_bytes(b"x = 1\ny = 2\n")
    lf = depcache.code_fingerprint(["pkg"], tmp_path)
    f.write_bytes(b"x = 1\r\ny = 2\r\n")
    assert depcache.code_fingerprint(["pkg"], tmp_path) == lf
    f.write_bytes(b"x = 1\ny = 3\n")
    assert depcache.code_fingerprint(["pkg"], tmp_path) != lf


@pytest.fixture
def results(tmp_path, monkeypatch):
    root = tmp_path / "results"
    root.mkdir()
    for name, path in (("RESULTS_DIR", root), ("FIG_DIR", root / "figures"), ("TABLE_DIR", root / "tables"),
                       ("MANIFEST", root / "manifest.json")):
        monkeypatch.setattr(st, name, path)
    return root


def test_reuse_restore_and_reduced_files(tmp_path, results):
    calls = []

    def run(cfg, log, reduced=False):
        calls.append(reduced)
        st.save_table(pd.DataFrame({"slip": [cfg.slip]}), "demo")

    exp = depcache.Experiment("demo", run, ("slip",), ("oel/config.py",), "4")
    cache = tmp_path / "cache"
    full = parse_cli([])
    assert depcache.run_experiment(exp, full, None, cache).startswith("recomputed")
    text = (results / "tables" / "demo.csv").read_text()
    (results / "tables" / "demo.csv").write_text("overwritten")
    quick = parse_cli(["--quick"])
    assert depcache.run_experiment(exp, quick, None, cache) == "reused"
    assert (results / "tables" / "demo.csv").read_text() == text and calls == [False]

    # a live change: reduced, separately named and labelled, the full table untouched
    live = parse_cli(["--quick", "--slip", "0.5"])
    assert "REDUCED: QUICK, n=4" in depcache.run_experiment(exp, live, None, cache)
    reduced = (results / "tables" / "demo_quick.csv").read_text()
    assert "QUICK, n=4" in reduced.splitlines()[0]
    assert (results / "tables" / "demo.csv").read_text() == text and calls == [False, True]
    assert depcache.run_experiment(exp, live, None, cache).startswith("reused (reduced")
    assert calls == [False, True]
