"""Route and analyze a directed airport network."""
import argparse
import cmd
import csv
import math
import shlex
from collections import Counter, deque
from heapq import heappop, heappush
from pathlib import Path


class AdjacencyListGraph:
    def __init__(self):
        # Map each airport to its outgoing destinations and leg distances in km.
        self.edges = {}
        self.fares = {}  # Same directed legs, weighted in US cents.
        self.airports = {}

    def add_airport(self, code, name=""):
        self.edges.setdefault(code, {})
        self.fares.setdefault(code, {})
        self.airports[code] = name

    def airport_name(self, code):
        """Return the airport name for a code. Raise KeyError if it is unknown."""
        return self.airports[code.strip().upper()]

    def add_route(self, source, target, distance):
        if not math.isfinite(distance) or distance < 0:
            raise ValueError("distance must be finite and nonnegative")
        self.edges.setdefault(source, {})
        self.edges.setdefault(target, {})
        routes = self.edges[source]
        # Multiple airline records can describe the same directed leg.
        routes[target] = min(distance, routes.get(target, distance))
        # The dataset has no fares. Estimate $35 plus $0.12 per km per leg.
        self.fares.setdefault(source, {})[target] = 3500 + round(12 * routes[target])
        self.fares.setdefault(target, {})


def haversine(start, end):
    lat1, lon1 = map(math.radians, start)
    lat2, lon2 = map(math.radians, end)
    value = (math.sin((lat2 - lat1) / 2) ** 2
             + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    # Multiply by Earth's mean radius in km and clamp rounding near opposite points.
    return 6371.0088 * 2 * math.asin(math.sqrt(min(1, value)))


def load_openflights(airports, routes):
    """Read headerless OpenFlights CSV streams and count skipped rows."""
    graph = AdjacencyListGraph()
    coordinates = {}
    ids = {}
    skipped_airports = skipped_routes = 0
    for row in csv.reader(airports):
        try:
            # The airport file stores a numeric ID at index 0 and the
            # three-character code used in the app at index 4.
            code = row[4].strip().upper()
            lat, lon = float(row[6]), float(row[7])
            if len(code) != 3 or not code.isascii() or not code.isalnum():
                raise ValueError
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError
            if code in coordinates:
                raise ValueError
        except (IndexError, ValueError):
            skipped_airports += 1
            continue
        graph.add_airport(code, row[1])
        coordinates[code] = (lat, lon)
        # Keep a lookup so the route file's numeric IDs can resolve to codes.
        ids[row[0]] = code
    for row in csv.reader(routes):
        try:
            # Route rows refer to airport IDs. Column 7 is the number of stops.
            source, target = ids[row[3]], ids[row[5]]
            if row[7] != "0":
                raise ValueError
        except (IndexError, KeyError, ValueError):
            skipped_routes += 1
            continue
        graph.add_route(source, target, haversine(coordinates[source], coordinates[target]))
    return graph, skipped_airports, skipped_routes


def hop_counts(edges, origin):
    # The queue visits airports in increasing hop count. Record each on enqueue.
    distances = {origin: 0}
    frontier = deque([origin])
    while frontier:
        current = frontier.popleft()
        for neighbor in edges[current]:
            if neighbor not in distances:
                distances[neighbor] = distances[current] + 1
                frontier.append(neighbor)
    return distances


def weak_components(edges):
    # Add reverse links to a copy so connectivity ignores route direction.
    undirected = {airport: set(neighbors) for airport, neighbors in edges.items()}
    for airport, neighbors in edges.items():
        for neighbor in neighbors:
            undirected[neighbor].add(airport)
    visited = set()
    for airport in undirected:
        if airport not in visited:
            # BFS finds the entire group. Skip its airports on later iterations.
            component = set(hop_counts(undirected, airport))
            visited.update(component)
            yield component


def dijkstra(edges, origin, destination=None):
    """Extend the heap-based homework search with best-known distances."""
    distances = {origin: 0}
    predecessors = {}
    frontier = [(0, origin)]
    while frontier:
        distance, current = heappop(frontier)
        # A shorter path can leave an old entry in the heap.
        if distance != distances[current]:
            continue
        # After the stale-entry check, the popped distance is final because
        # all leg weights are nonnegative. A point-to-point search can stop here.
        if current == destination:
            break
        for neighbor, weight in edges[current].items():
            candidate = distance + weight
            # Track the previous airport whenever a cheaper path is found.
            if candidate < distances.get(neighbor, math.inf):
                distances[neighbor] = candidate
                predecessors[neighbor] = current
                heappush(frontier, (candidate, neighbor))
    return distances, predecessors


def shortest_route(edges, origin, destination):
    distances, predecessors = dijkstra(edges, origin, destination)
    if destination not in distances:
        return None
    # Follow predecessors back to the origin, then reverse into travel order.
    path = [destination]
    while path[-1] != origin:
        path.append(predecessors[path[-1]])
    path.reverse()
    return distances[destination], path


def degrees(edges):
    # Each route contributes one arrival to its destination. Departures
    # are already grouped by source in the adjacency list.
    inbound = Counter(neighbor for neighbors in edges.values() for neighbor in neighbors)
    return {airport: (inbound[airport], len(neighbors))
            for airport, neighbors in edges.items()}


class NetworkShell(cmd.Cmd):
    prompt = "network> "

    def __init__(self, graph):
        super().__init__()
        self.graph = graph

    def onecmd(self, line):
        try:
            return super().onecmd(line)
        except (ValueError, KeyError) as error:
            print(f"Error: {error}")
            return False

    def emptyline(self):
        # cmd.Cmd normally repeats the previous command on a blank line.
        pass

    def airport(self, code):
        code = code.upper()
        if code not in self.graph.edges:
            raise ValueError(f"unknown airport {code}")
        return code

    def do_route(self, line):
        """route ORIGIN DESTINATION — Find the shortest route by distance."""
        self.show_route("route", line, self.graph.edges, lambda km: f"{km:,.1f} km")

    def do_airport(self, line):
        """airport CODE — Look up an airport by its code."""
        code = self.airport(line.strip())
        print(self.graph.airport_name(code))

    def do_cheapest(self, line):
        """cheapest ORIGIN DESTINATION — Find the lowest estimated fare in USD."""
        self.show_route("cheapest", line, self.graph.fares,
                        lambda cents: f"${cents / 100:,.2f} USD estimated")

    def show_route(self, command, line, weights, format_total):
        codes = shlex.split(line)
        if len(codes) != 2:
            raise ValueError(f"usage: {command} ORIGIN DESTINATION")
        origin, destination = map(self.airport, codes)
        result = shortest_route(weights, origin, destination)
        if result is None:
            print(f"No directed route from {origin} to {destination}.")
            return
        total, path = result
        print(f"{' -> '.join(path)} | {format_total(total)} | {len(path) - 1} legs")

    def do_reach(self, line):
        """reach ORIGIN — Count reachable airports by minimum flight legs."""
        origin = self.airport(line.strip())
        hops = hop_counts(self.graph.edges, origin)
        distribution = Counter(hops.values())
        print(f"{len(hops) - 1:,} other airports reachable from {origin}.")
        for count in sorted(distribution.keys() - {0}):
            print(f"  {count} legs: {distribution[count]:,}")

    def do_components(self, line):
        """components — Show the size distribution of weakly connected components."""
        sizes = Counter(map(len, weak_components(self.graph.edges)))
        print(f"{sum(sizes.values()):,} weakly connected components.")
        for size, count in sorted(sizes.items(), reverse=True):
            print(f"  {size:,} airports: {count:,} components")

    def do_hubs(self, line):
        """hubs [LIMIT] — Rank airports by total in-degree and out-degree."""
        limit = int(line.strip() or "10")
        if limit < 1:
            raise ValueError("limit must be positive")
        degree = degrees(self.graph.edges)
        for code in sorted(degree, key=lambda code: (-sum(degree[code]), code))[:limit]:
            inbound, outbound = degree[code]
            print(f"{code}  in={inbound:<4} out={outbound:<4} {self.graph.airports.get(code, '')}")

    def do_degrees(self, line):
        """degrees — Show distributions of in-degree and out-degree."""
        counts = list(degrees(self.graph.edges).values())
        for index, label in enumerate(("In-degree", "Out-degree")):
            print(f"{label} | airports")
            for degree, count in sorted(Counter(pair[index] for pair in counts).items()):
                print(f"{degree:>9} | {count:,}")

    def do_quit(self, line):
        """quit — Exit the application."""
        return True

    def do_EOF(self, line):
        print()
        return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("airports", type=Path)
    parser.add_argument("routes", type=Path)
    parser.add_argument("-c", "--command", action="append", help="run a command without prompting")
    args = parser.parse_args()
    try:
        with args.airports.open(encoding="utf-8", newline="") as airports:
            with args.routes.open(encoding="utf-8", newline="") as routes:
                graph, skipped_airports, skipped_routes = load_openflights(airports, routes)
    except (OSError, UnicodeError, csv.Error) as error:
        parser.exit(1, f"{error}\n")
    edges = sum(map(len, graph.edges.values()))
    print(f"{len(graph.edges):,} airports, {edges:,} directed routes. "
          f"Skipped {skipped_airports:,} airport rows and {skipped_routes:,} route rows.")
    shell = NetworkShell(graph)
    if args.command:
        for command in args.command:
            if shell.onecmd(command):
                break
    else:
        shell.cmdloop("Type help for commands.")


if __name__ == "__main__":
    main()
