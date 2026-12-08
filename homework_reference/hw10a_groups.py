#!/usr/bin/env python3

''' reddit_groups.py - Reddit Groups '''

import sys

from typing import Iterator
from graph  import AdjacencyList, read_adjacency_list

# Functions

def walk_graph(graph: AdjacencyList, origin: int) -> set[int]:
    visited = set()
    stack = [origin]
    while stack:
        node = stack.pop()
        if node not in visited:
            visited.add(node)
            for neighbor in graph.get(node, []):
                if neighbor not in visited:
                    stack.append(neighbor)
    return visited

def find_groups(graph: AdjacencyList) -> Iterator[list[int]]:
    visitd = set()

    verticles = set(graph.keys())

    for neighbor in graph.values():
        verticles.update()

    for v in sorted(verticles):
        if v not in visitd:
            group = walk_graph(graph, v)
            visitd.update(group)
            yield sorted(list(group))

# Main Execution

def main(stream=sys.stdin) -> None:
    graph = read_adjacency_list(stream)
    for group in find_groups(graph):
        print(*group)

if __name__ == '__main__':
    main()