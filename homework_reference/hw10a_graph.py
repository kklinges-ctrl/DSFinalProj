#!/usr/bin/env python3

''' graph.py - Graph Utilities

Each graph is in the following format:

    4   # Number of vertices
    3   # Number of edges
    1 2 # Edge 1
    2 3 # Edge 2
    4 2 # Edge 3
'''

import sys
from collections import defaultdict

# Types

AdjacencyMatrix = list[list[int]]
AdjacencyList   = dict[int, list[int]]

# Functions

def read_adjacency_matrix(stream=sys.stdin) -> AdjacencyMatrix:
    lines = []
    for line in stream:
        l = line.split("#", 1)[0]
        if l:
            lines.append(l)

    vert = int(lines[0])
    edges = int(lines[1])

    matrix = [[0] * vert for _ in range(vert)]

    for i in range(2 , 2 + edges):
        if i < len(lines):
            p = lines[i].split()
            if len(p) >= 2:
                u, v = int(p[0]), int(p[1])
                matrix[u][v] = 1
                matrix[v][u] = 1

    return matrix

def read_adjacency_list(stream=sys.stdin) -> AdjacencyList:
    lines = []
    for line in stream:
        l = line.split("#", 1)[0].strip()
        if l:
            lines.append(l)


    vert = int(lines[0])
    edges = int(lines[1])

    adj_list = defaultdict(list)
    

    for i in range(2, 2 + edges):
        if i < len(lines):
            parts = lines[i].split()
            if len(parts) >= 2:
                u, v = int(parts[0]), int(parts[1])
                adj_list[u].append(v)
                adj_list[v].append(u)

    return dict(adj_list)