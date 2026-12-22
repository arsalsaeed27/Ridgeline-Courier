"""Semester Task 3, step 1 tests: the counted tables sum to 1 per row, and the same seed gives the same tables."""
import pytest

from semester.risk.network import NODES, build_model, count_tables
from semester.risk.simulator import N_SAMPLES, bn_seed, sample


@pytest.fixture(scope="module")
def tables():
    """Counted tables from the seeded 2,000-sample run."""
    return count_tables(sample(N_SAMPLES))


def test_sample_size_and_columns():
    df = sample(N_SAMPLES)
    assert len(df) == N_SAMPLES == 2000
    assert list(df.columns) == ["weather", "rush_hour", "vehicle_condition", "driver_fatigue", "congestion", "delay"]
    assert set(df.to_numpy().ravel()) <= {0, 1}


def test_counted_rows_sum_to_one(tables):
    for node in NODES:
        for config, row in tables[node].iterrows():
            assert abs(row["P_no"] + row["P_yes"] - 1.0) < 1e-12, (node, config)
            assert row["n_no"] + row["n_yes"] == row["n_total"]


def test_same_seed_gives_identical_tables(tables):
    again = count_tables(sample(N_SAMPLES, seed=bn_seed()))
    for node in NODES:
        assert tables[node].equals(again[node]), node


def test_different_seed_changes_the_counts(tables):
    other = count_tables(sample(N_SAMPLES, seed=bn_seed() + 1))
    assert any(not tables[node].equals(other[node]) for node in NODES)


def test_pgmpy_model_passes_check(tables):
    model = build_model(tables)
    assert model.check_model()
    assert len(model.nodes()) == 6
