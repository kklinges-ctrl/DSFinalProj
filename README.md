# Network Graph Analytics & Route Optimization Engine

Explore a historical airport network with a Python command-line tool. Find
shortest routes by distance, count reachable airports by number of flight legs,
and inspect weakly connected components and airport degree distributions.

## Run the application

Use Python 3.10 or newer. The application and unit tests use the standard library.

```sh
python main.py data/airports.dat data/routes.dat
```

| Command | Result |
| --- | --- |
| `route SBN LHR` | Shortest route by distance, including the airport sequence |
| `cheapest SBN LHR` | Lowest estimated total fare in USD, including the airport sequence |
| `reach SBN` | Number of airports reachable from South Bend by minimum legs |
| `airport SBN` | Airport name for the given code |
| `components` | Distribution of weak component sizes, including isolated airports |
| `hubs 5` | Five airports with the highest combined in-degree and out-degree |
| `degrees` | Separate inbound and outbound degree distributions |
| `help`, `quit` | List commands or exit |

Pass repeated `-c` flags to run commands in a script.

```sh
python main.py data/airports.dat data/routes.dat -c "route SBN LHR" -c "cheapest SBN LHR"
```

The bundled [OpenFlights data](data/README.md) produces 6,072 airports and
36,708 directed routes. The shortest South Bend to Heathrow route in this graph is
SBN → DTW → LHR at 6,295.9 km. Route distances sum the great-circle distance of
each leg. The historical data describes a route network from 2014.

The bundled route data has no ticket prices. The app estimates a one-way fare
for each leg as $35 plus $0.12 per kilometer, rounded to the nearest cent.
`cheapest` sums those estimates across all legs, so extra connections can
make a shorter route more expensive.

## Data structures and bootstrap

The loader keeps airports with usable coordinates and three-character codes. It
joins route endpoints by OpenFlights ID, keeps nonstop legs, and collapses
parallel airline records into one directed edge. Airports with no retained edges
remain in the graph. This makes it possible to study isolated nodes.

The bootstrap builds on two homework exercises. [HW10A's graph reader](hw10a_graph.py)
stores links as neighbor lists, and [its group finder](hw10a_groups.py) uses a
stack and a visited set to find connected groups. The airport project stores
directed, weighted links and uses a queue to visit airports in order of minimum
flight legs. It reuses that search on an undirected view to find weakly
connected components.

[HW10B](hw10b.py) provides the weighted adjacency list, heap frontier, and
predecessor tracking for the distance search. The project stores best tentative
distances, skips stale heap entries, and reconstructs routes iteratively using
distances calculated from the airport coordinates.

To trace the bootstrap by hand, use edges A→B (2), A→C (9), B→C (3), and
C→D (1). Record the heap after each pop when searching from A. The key update is
C's distance from 9 to 5 through B. C's earlier entry stays in the heap and is
skipped when popped. Then trace BFS on the same graph. C is one hop from A,
and D is two hops away. Remove B→C and repeat both searches to see which outputs
change. This exercise supports the hands-on portion of the bootstrap.

## Testing and benchmarks

```sh
python3 -m unittest -v
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python benchmark.py
```

In Windows PowerShell, use `py -m venv .venv-win` and run the install and
benchmark commands with `& .\.venv-win\Scripts\python.exe` in place of
`.venv/bin/python`. Use the same interpreter for both commands so it can
find Matplotlib and NetworkX.

The benchmark checks all reachable distances, BFS hop counts, and weak component
memberships against NetworkX. It times seven runs per operation on nested induced
subgraphs of 100, 500, 1,000, 5,000, and 6,072 airports. It uses the full dataset
for the largest case and excludes graph setup and validation from timings. The
sampled subgraphs vary in both edge count and how much of the graph the starting
hub can reach.

- Adjacency lists use O(V + E) space. BFS and weak component extraction take
  O(V + E) time over the whole graph. A matrix-based traversal can scan V
  potential neighbors per visited vertex, costing O(V²).
- Dijkstra relaxes each reachable edge once. With lazy heap entries,
  O(E) pushes and pops can take O(E log E) total heap time. Here each ordered
  airport pair has at most one edge, so log E is O(log V). Including vertex
  work gives the O((V + E) log V) bound for nontrivial graphs.
- [Timing data](results/timings.csv) and the [runtime plot](results/runtime.png)
  report one run on this machine. They include Python and library overhead and
  should be read alongside the reachable vertex counts.

The [video demo](demo.mp4) walks through the application and benchmark.
