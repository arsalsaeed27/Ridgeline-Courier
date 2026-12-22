"""Build the risk network: sample, count, check, draw and save the stamped tables (semester Task 3, step 1).

Run:  venv\\Scripts\\python.exe -m semester.risk.build
Outputs: semester/report/figures/bn_graph.png and semester/report/tables/bn_tables.md
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

from oel.stamp import stamp
from semester.risk.network import EDGES, NODES, PARENTS, build_model, count_tables
from semester.risk.simulator import N_SAMPLES, bn_seed, sample

ROOT = Path(__file__).resolve().parents[2]
GRAPH_PATH = ROOT / "semester" / "report" / "figures" / "bn_graph.png"
TABLES_PATH = ROOT / "semester" / "report" / "tables" / "bn_tables.md"

POS = {"weather": (0, 2), "rush_hour": (2, 2), "congestion": (1, 1),
       "vehicle_condition": (0, 0), "driver_fatigue": (4, 0), "delay": (2, 0)}


def draw_graph(path=GRAPH_PATH):
    """Draw the network with the stamp under it, and save it as a PNG."""
    g = nx.DiGraph()
    g.add_nodes_from(NODES)
    g.add_edges_from(EDGES)
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.set_xlim(-0.8, 4.8)
    ax.set_ylim(-0.6, 2.6)
    nx.draw_networkx(g, POS, ax=ax, node_color="#F3EEE3", edgecolors="#1B1A17", node_size=5200,
                     font_size=9, font_family="monospace",
                     labels={n: n.replace('_', '_\n', 1) if len(n) > 9 else n for n in NODES}, arrows=True, arrowsize=18, width=1.4)
    ax.set_title("Delivery risk network (6 nodes, binary)", fontsize=11)
    ax.axis("off")
    fig.text(0.5, 0.02, stamp(), ha="center", fontsize=7)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def markdown_tables(tables):
    """Render every counted table as a Markdown section, stamped at the top."""
    lines = [stamp(), "", f"Counted over {N_SAMPLES} samples (seed from h[0:16] of the '|bn' key; "
             "Laplace smoothing, pseudo-count 1). Rows are parent configurations; each row sums to 1.", ""]
    for node in NODES:
        parents = PARENTS[node]
        lines.append(f"### {node}" + (f" (parents: {', '.join(parents)})" if parents else " (no parents)"))
        lines.append("")
        header = [*parents, "n", "P(no)", "P(yes)"] if parents else ["n", "P(no)", "P(yes)"]
        lines.append("| " + " | ".join(header) + " |")
        lines.append("|" + "---|" * len(header))
        for config, row in tables[node].iterrows():
            cells = ([str(x) for x in config] if parents else []) + [
                str(int(row["n_total"])), f"{row['P_no']:.4f}", f"{row['P_yes']:.4f}"]
            lines.append("| " + " | ".join(cells) + " |")
        lines.append("")
    lines.append(stamp())
    return "\n".join(lines) + "\n"


def main():
    """Sample, count, build and check the model, then save the table file and the graph."""
    df = sample(N_SAMPLES)
    tables = count_tables(df)
    model = build_model(tables)
    draw_graph()
    TABLES_PATH.parent.mkdir(parents=True, exist_ok=True)
    TABLES_PATH.write_text(markdown_tables(tables), encoding="utf-8")
    print(stamp())
    print(f"seed {bn_seed()} from h[0:16] of sha256('<sorted CMS IDs>|bn'); samples {len(df)}")
    print(f"pgmpy model: {len(model.nodes())} nodes, {len(model.edges())} edges, check_model passed")
    print(markdown_tables(tables))
    print("saved:", GRAPH_PATH, TABLES_PATH, sep="\n  ")


if __name__ == "__main__":
    main()
