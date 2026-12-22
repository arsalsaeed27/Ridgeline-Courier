"""Bayesian network structure, counted probability tables and the pgmpy model (semester Task 3).

Structure (edges go from cause to effect):
  weather -> congestion <- rush_hour
  congestion -> delay <- vehicle_condition, driver_fatigue
The four roots have no parents. Every node is binary (0 = no, 1 = yes).

Tables are estimated by counting over the 2,000 samples from simulator.py. Laplace smoothing (add 1 to every
count) keeps every row defined and summing to 1 even if a parent configuration is rare.
"""
from __future__ import annotations

import itertools

import pandas as pd
from pgmpy.factors.discrete import TabularCPD
from pgmpy.models import DiscreteBayesianNetwork

PARENTS = {
    "weather": [],
    "rush_hour": [],
    "vehicle_condition": [],
    "driver_fatigue": [],
    "congestion": ["weather", "rush_hour"],
    "delay": ["congestion", "vehicle_condition", "driver_fatigue"],
}
NODES = list(PARENTS)
EDGES = [(p, c) for c, ps in PARENTS.items() for p in ps]
SMOOTHING = 1.0


def parent_configs(node):
    """All combinations of the node's parent states, in the order pgmpy expects (first parent varies slowest)."""
    return list(itertools.product([0, 1], repeat=len(PARENTS[node])))


def count_tables(df, smoothing=SMOOTHING):
    """Count every conditional probability table from the samples.

    @param df: DataFrame of 0/1 samples with one column per node
    @param smoothing: pseudo-count added to every cell
    @return {node: DataFrame indexed by parent configuration, columns n_total, n_no, n_yes, P_no, P_yes}
    """
    tables = {}
    for node in NODES:
        rows = []
        for config in parent_configs(node):
            mask = pd.Series(True, index=df.index)
            for parent, state in zip(PARENTS[node], config):
                mask &= df[parent] == state
            subset = df.loc[mask, node]
            n_no = int((subset == 0).sum())
            n_yes = int((subset == 1).sum())
            total = n_no + n_yes
            denom = total + 2 * smoothing
            rows.append({
                "config": config, "n_total": total, "n_no": n_no, "n_yes": n_yes,
                "P_no": (n_no + smoothing) / denom, "P_yes": (n_yes + smoothing) / denom,
            })
        tables[node] = pd.DataFrame(rows).set_index("config")
    return tables


def build_model(tables):
    """Build the pgmpy network with the counted tables as its conditional probability tables.

    @param tables: output of count_tables
    @return a pgmpy DiscreteBayesianNetwork with one TabularCPD per node
    """
    model = DiscreteBayesianNetwork(EDGES)
    model.add_nodes_from(NODES)
    for node in NODES:
        table = tables[node]
        parents = PARENTS[node]
        # pgmpy wants values[state, parent configuration] with the same configuration order as parent_configs
        # rows of the counted table are already in parent_configs order, so read them by position
        values = [[float(x) for x in table["P_no"]], [float(x) for x in table["P_yes"]]]
        if parents:
            cpd = TabularCPD(node, 2, values, evidence=parents, evidence_card=[2] * len(parents))
        else:
            cpd = TabularCPD(node, 2, [[values[0][0]], [values[1][0]]])
        model.add_cpds(cpd)
    model.check_model()
    return model
