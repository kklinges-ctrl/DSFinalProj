#!/usr/bin/env python3

import sys

from collections import defaultdict
from heapq       import heappop, heappush
from typing      import Iterator

# Types

Graph = dict[int, dict[int, int]]
Plan  = dict[int, int]

# Functions

def read_graph(stream) -> Graph:
    # TODO:
    graph = defaultdict(dict)

    for line in stream:
        line = line.strip()

        if not line:
            continue
        source, target, cost = map(int, line.split())
        graph[source][target] = cost

    return graph

def find_cheapest_flight_plan(origin: int, destination: int, graph: Graph) -> tuple[int, Plan]:
    # TODO:
    frontier = [(0, origin, origin)]
    visited = set()
    plan: Plan = {}

    while frontier:
        cost, current, previous = heappop(frontier)

        if current in visited:
            continue

        visited.add(current)
        plan[current] = previous

        if current == destination:
            return cost, plan

        for neighbor, flight_cost in graph[current].items():
            if neighbor not in visited:
                heappush(frontier, (cost + flight_cost, neighbor, current))

    return 0, plan


def generate_flight_path(origin: int, destination: int, plan: Plan) -> Iterator[int]:
    # TODO:
    if destination == origin:
        yield origin
    else:
        for f in generate_flight_path(origin, plan[destination], plan):
            yield f
        yield destination

def main(args=None) -> None:
    if args is None:
        args = sys.argv[1:]
    
    origin      = int(args[0])
    destination = int(args[1])
    graph_fname = args[2]

    with open(graph_fname) as stream:
        graph = read_graph(stream)
    
    cost, plan = find_cheapest_flight_plan(origin, destination, graph)
    stops = generate_flight_path(origin, destination, plan)
    print(f'Cost: ${cost}, Plan: {" -> ".join(map(str, stops))}')

if __name__ == '__main__':
    main()