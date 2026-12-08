# How the airport network project works

This project turns historical flight routes into a map that Python can search. Give it two airport codes and it can find a chain of flights with the smallest total distance. Give it one code and it can tell you how many airports you can reach in one flight, two flights, and so on. It can also show which airports have the most connections and where the network splits into separate groups.

The bundled data is a historical snapshot. The answers describe the routes in those files and the distances estimated from airport locations.

## From files to an answer

| Step | What happens |
| --- | --- |
| Read the data | [airports.dat](data/airports.dat) gives the program airport IDs, names, codes, and locations. [routes.dat](data/routes.dat) tells it which airport IDs are linked by flights. |
| Clean and connect | `load_openflights` in [main.py](main.py) matches route IDs to airport codes. It skips unusable airport rows and routes with unknown endpoints or intermediate stops. |
| Build the graph | `haversine` estimates the distance along Earth's surface for each nonstop leg. `AdjacencyListGraph` keeps one entry for each direction of a route, even if multiple airlines fly it. Airports with zero routes are kept. |
| Answer a command | `main` loads the data once. `NetworkShell` reads a command, calls the appropriate function, and prints the result. |

A **graph** is a collection of things and the links between them. Here, a **node** is an airport, an **edge** is a nonstop flight leg, and its **weight** is the estimated distance in kilometers. Edges have direction. A link from A to B says you can fly from A to B, and a return leg requires its own link. The program uses an **adjacency list**, which in this project is a Python dictionary that gives each airport's outgoing destinations and their distances. For example, `{"A": {"B": 2}}` records a 2 km leg from A to B.

## What the commands do

| Command | Question it answers | How the code answers it |
| --- | --- | --- |
| `route SBN LHR` | What sequence of flights covers the fewest kilometers from South Bend to London Heathrow? | `dijkstra` takes the closest airport found so far from a priority queue and checks whether flying onward improves any known distances. It remembers the previous airport for each improvement. `shortest_route` follows those pointers backward and reverses them to show the trip in travel order. |
| `reach SBN` | How many other airports can I reach in one leg, two legs, and so on? | `hop_counts` uses breadth-first search (BFS). A first-in, first-out queue lets it explore every airport one leg away before those two legs away. Each airport is counted once, at its minimum number of legs. |
| `components` | How many separate groups of connected airports are there, and how large are they? | `weak_components` makes a copy of the links that can be followed in either direction and runs BFS to find each group. An isolated airport forms a group of one. |
| `hubs 5` | Which five airports have the most connections overall? | `degrees` counts incoming and outgoing links. The command adds those two counts for each airport and ranks them. |
| `degrees` | How common is each number of incoming or outgoing connections? | The command makes two frequency tables. For example, an out-degree of 3 means the airport has three distinct nonstop destinations. |
| `help` / `quit` | How do I see my options or leave? | The shell lists commands or ends the session. |

### One small example

Imagine three legs, A → B (2 km), B → C (3 km), and A → C (9 km). BFS reaches C in one leg through the direct link. Dijkstra finds that A → B → C covers only 5 km, so it returns the two-leg trip. A, B, and C are in the same weakly connected group even though C has no outgoing links. These answers come from asking three different questions about the same map.

## The rest of the project

| File | What it does |
| --- | --- |
| [README.md](README.md) | Gives setup instructions and more detail on the algorithms and performance. |
| [data/README.md](data/README.md) | Records the source and licensing of the OpenFlights data. |
| [hw10a_graph.py](hw10a_graph.py) | Shows how the homework reads a simple list of connections and stores the neighbors of each node. The airport project adds direction and distance to those connections. |
| [hw10a_groups.py](hw10a_groups.py) | Uses a stack to walk through connected nodes and a visited set to avoid counting them twice. The airport project uses a queue to count minimum flight legs and reuses that search to find weakly connected groups. |
| [hw10b.py](hw10b.py) | Contains the earlier homework implementation that provided the starting idea for the distance search and path reconstruction. |
| [test_main.py](test_main.py) | Checks the loader and algorithms using small examples with known answers, including duplicate routes, isolated airports, and unreachable destinations. |
| [benchmark.py](benchmark.py) | Compares the project's distances, leg counts, and connected groups with NetworkX on progressively larger parts of the dataset. It then times both implementations and reports the middle of seven runs per measurement. |
| [requirements.txt](requirements.txt) | Lists the benchmark's extra libraries. NetworkX provides comparison results and Matplotlib draws the plots. The main program and tests use Python's built-in libraries. |
| [results/](results/) | Holds the benchmark outputs. `timings.csv` contains the measurements and `runtime.png` plots median runtime against graph size, measured as airports plus routes. |
| [demo.mp4](demo.mp4) | Contains the recorded project demo. |
| [proposal.txt](proposal.txt) and [guidelines.txt](guidelines.txt) | Record the original project plan and the course assignment instructions. |

## Try it from the project folder

```sh
python main.py data/airports.dat data/routes.dat
```

At the `network>` prompt, type `route SBN LHR`. With the bundled data, the result is SBN → DTW → LHR at 6,295.9 km over two legs. Then type `reach SBN` to see how far the same starting airport can get in terms of flight legs, or `quit` to exit. Use `python3` or `py` if that's how you normally start Python on your computer.
