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
    # the tournament and the tuning sensitivity play games at the live slip, so they rerun too
    assert changed(["--slip", "0.5"]) == {"standin_demo", "fuel_reserve", "eval_along_route", "cost_gap",
                                          "tournament", "tuning_sensitivity", "slip_analysis"}


def test_rival_depth_reruns_game_experiments_only():
    names = changed(["--rival-depth", "4"])
    assert names == {"standin_demo", "fuel_reserve", "minimax_nodes", "slip_analysis", "cost_gap",
                     "tournament", "tuning_sensitivity"}


def test_moved_stop_reruns_planning_and_everything_downstream():
    names = changed(["--stop", "2=14,23"])
    assert {"heuristic_eval", "weighted_astar", "standin_demo", "fuel_reserve", "eval_along_route",
            "minimax_nodes", "slip_analysis", "cost_gap", "tournament", "tuning_sensitivity"} == names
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


class _Capture:
    """A logger stand-in that keeps the warnings and infos it receives."""

    def __init__(self):
        self.lines = []

    def warning(self, msg, *args):
        self.lines.append(msg % args if args else msg)

    def info(self, msg, *args):
        self.lines.append(msg % args if args else msg)


def test_a_skipped_full_only_experiment_is_labelled_stale(tmp_path):
    """Every experiment skipped in quick mode must say STALE and which configuration its output is from."""
    exp = depcache.Experiment("never_quick", lambda cfg, log: None, ("slip",), ("oel/config.py",),
                              None, full_only=True)
    cfg = parse_cli(["--quick", "--no-hills"])
    log = _Capture()
    status = depcache.run_experiment(exp, cfg, log, tmp_path / "cache")
    assert status.startswith(depcache.STALE_LABEL), status
    assert "Computed for:" in status and "This run: no-hills" in status
    assert any(depcache.STALE_LABEL in line for line in log.lines), "the label must reach the run log too"


def test_the_label_names_the_configuration_of_the_last_full_run(tmp_path, results):
    cache = tmp_path / "cache"
    exp = depcache.Experiment("labelled", lambda cfg, log: st.save_table(pd.DataFrame({"x": [1]}), "labelled"),
                              ("slip",), ("oel/config.py",), None, full_only=True)
    depcache.run_experiment(exp, parse_cli(["--slip", "0.5"]), None, cache)       # full run, slip 0.5
    skipped = depcache.run_experiment(exp, parse_cli(["--quick", "--no-hills"]), _Capture(), cache)
    assert skipped.startswith(depcache.STALE_LABEL)
    assert "Computed for: slip=0.5" in skipped and "This run: no-hills" in skipped, skipped


def test_slip_analysis_full_mode_key_depends_on_slip():
    """Its full-mode rival comparison plays games at the live slip, so the key must change with --slip."""
    assert "slip_analysis" in changed(["--slip", "0.5"])


def test_slip_analysis_quick_output_does_not_depend_on_slip():
    """The quick sweep sets its own slip values, so the live slip must not change its output."""
    from oel.experiments import slip_analysis as SA
    from oel.stamp import get_logger
    log = get_logger("slip_test")

    def table(argv):
        runs = SA.sweep(parse_cli(argv), SA.REDUCED_SLIPS, SA.REDUCED_SEEDS, log)
        return runs.drop(columns=["runtime_s"]).reset_index(drop=True)

    pd.testing.assert_frame_equal(table(["--quick"]), table(["--quick", "--slip", "0.5"]))
