"""Compare the homework-derived algorithms with NetworkX on real subgraphs."""
import argparse
import csv
import math
import random
import sys
from pathlib import Path
from statistics import median
from time import perf_counter

try:
    import matplotlib
    import networkx as nx
except ModuleNotFoundError as error:
    if error.name not in {"matplotlib", "networkx"}:
        raise
    raise SystemExit(
        f"Missing benchmark dependency: {error.name}\n"
        "Install the dependencies with the same Python you use to run the benchmark:\n"
        f'  "{sys.executable}" -m pip install -r requirements.txt'
    ) from None

# Use a file-rendering backend so the benchmark can run without a display.
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from main import dijkstra, hop_counts, load_openflights, weak_components


def median_ms(function, repeats=7):
    # The median reduces the impact of an unusually slow individual run.
    samples = []
    for _ in range(repeats):
        start = perf_counter()
        function()
        samples.append((perf_counter() - start) * 1000)
    return median(samples)


def benchmark(edges):
    # Keep a stable hub as source. Nested samples preserve earlier vertices.
    origin = max(edges, key=lambda airport: len(edges[airport]))
    others = sorted(edges.keys() - {origin})
    random.Random(20312).shuffle(others)
    order = [origin, *others]
    sizes = {size for size in (100, 500, 1000, 5000, 10000) if size <= len(edges)}
    sizes.add(len(edges))
    for size in sorted(sizes):
        vertices = set(order[:size])
        # Keep all sampled airports and only the routes between them.
        graph = {node: {neighbor: weight for neighbor, weight in edges[node].items()
                        if neighbor in vertices} for node in order[:size]}
        reference = nx.DiGraph()
        # Add every airport explicitly so NetworkX also sees isolated vertices.
        reference.add_nodes_from(graph)
        reference.add_weighted_edges_from((node, neighbor, weight)
                                          for node, neighbors in graph.items()
                                          for neighbor, weight in neighbors.items())
        run_routes = lambda: dijkstra(graph, origin)[0]
        nx_routes = lambda: nx.single_source_dijkstra_path_length(reference, origin)
        run_bfs = lambda: hop_counts(graph, origin)
        nx_bfs = lambda: dict(nx.single_source_shortest_path_length(reference, origin))
        run_components = lambda: {frozenset(group) for group in weak_components(graph)}
        nx_components = lambda: {frozenset(group) for group in nx.weakly_connected_components(reference)}

        # Validate against NetworkX before timing the algorithms separately.
        observed, expected = run_routes(), nx_routes()
        # Compare reachable airports exactly and allow tiny floating-point
        # differences in the computed distances.
        if observed.keys() != expected.keys() or any(
                not math.isclose(distance, expected[node]) for node, distance in observed.items()):
            raise RuntimeError(f"NetworkX distance comparison failed at {size} airports")
        if run_bfs() != nx_bfs() or run_components() != nx_components():
            raise RuntimeError(f"NetworkX traversal comparison failed at {size} airports")
        yield {
            "vertices": size,
            "edges": reference.number_of_edges(),
            "origin": origin,
            "reachable": len(observed),
            "dijkstra_ms": median_ms(run_routes),
            "nx_dijkstra_ms": median_ms(nx_routes),
            "bfs_ms": median_ms(run_bfs),
            "nx_bfs_ms": median_ms(nx_bfs),
            "components_ms": median_ms(run_components),
            "nx_components_ms": median_ms(nx_components),
        }


def plot(rows, output):
    fig, axes = plt.subplots(1, 3, figsize=(12, 4), layout="constrained")
    sizes = [row["vertices"] + row["edges"] for row in rows]
    for axis, key, title in zip(axes, ("dijkstra", "bfs", "components"),
                                ("Dijkstra distances", "Directed BFS", "Weak components")):
        for prefix, label in (("", "Project"), ("nx_", "NetworkX")):
            axis.loglog(sizes, [row[f"{prefix}{key}_ms"] for row in rows], "o-", label=label)
        axis.set(title=title, xlabel="Graph size (vertices + edges)", ylabel="Median runtime (ms)")
        axis.grid(alpha=0.25)
    axes[0].legend()
    fig.suptitle("OpenFlights subgraphs · seven runs per measurement")
    fig.savefig(output, dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--airports", type=Path, default=Path("data/airports.dat"))
    parser.add_argument("--routes", type=Path, default=Path("data/routes.dat"))
    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    with args.airports.open(encoding="utf-8") as airports, args.routes.open(encoding="utf-8") as routes:
        graph, _, _ = load_openflights(airports, routes)
    if not graph.edges:
        parser.error("the dataset contains no supported airports")
    rows = list(benchmark(graph.edges))
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "timings.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    plot(rows, args.output / "runtime.png")
    print(f"NetworkX agreed on distances, hop counts, and weak components at all {len(rows)} sizes.")


if __name__ == "__main__":
    main()
