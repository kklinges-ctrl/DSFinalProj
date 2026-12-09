import io
import unittest
from contextlib import redirect_stdout

from main import (AdjacencyListGraph, NetworkShell, degrees, dijkstra, haversine, hop_counts,
                  load_openflights, shortest_route, weak_components)


class LoadingTests(unittest.TestCase):
    def test_empty_input(self):
        graph, bad_airports, bad_routes = load_openflights(io.StringIO(), io.StringIO())
        self.assertEqual((graph.edges, bad_airports, bad_routes), ({}, 0, 0))

    def test_routes_with_duplicates_unknown_ids_and_bad_rows(self):
        airports = io.StringIO(
            '1,"West, Airport",City,Country,AAA,KAAA,0,0\n'
            '2,East,City,Country,BBB,KBBB,0,1\n'
            '3,Bad,City,Country,CCC,KCCC,91,0\n'
        )
        routes = io.StringIO(
            "X,1,AAA,1,BBB,2,,0\nY,2,AAA,1,BBB,2,,0\n"
            "X,1,BBB,2,CCC,3,,0\nX,1,BBB,2,AAA,1,,1\ninvalid\n"
        )
        graph, bad_airports, bad_routes = load_openflights(airports, routes)
        self.assertEqual((bad_airports, bad_routes), (1, 3))
        self.assertEqual(graph.airports["AAA"], "West, Airport")
        self.assertEqual(set(graph.edges["AAA"]), {"BBB"})
        self.assertAlmostEqual(graph.edges["AAA"]["BBB"], 111.195, places=3)
        self.assertEqual(graph.edges["BBB"], {})

    def test_invalid_weights(self):
        graph = AdjacencyListGraph()
        for value in (-1, float("nan"), float("inf")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                graph.add_route("A", "B", value)

    def test_antipodal_distance(self):
        self.assertAlmostEqual(haversine((0, 0), (0, 180)), 20015.114, places=3)


class SearchTests(unittest.TestCase):
    def setUp(self):
        # A reaches C in one hop, but the route through B is cheaper.
        # E reaches D from outside A's reachable set, and F is isolated.
        self.edges = {"A": {"B": 2, "C": 9}, "B": {"C": 3, "D": 1},
                      "C": {"D": 10}, "D": {}, "E": {"D": 1}, "F": {}}

    def test_bfs_is_directed_and_minimizes_hops(self):
        self.assertEqual(hop_counts(self.edges, "A"), {"A": 0, "B": 1, "C": 1, "D": 2})
        self.assertEqual(hop_counts(self.edges, "D"), {"D": 0})

    def test_weak_components_include_isolated_airports(self):
        self.assertCountEqual(weak_components(self.edges), [set("ABCDE"), {"F"}])

    def test_degrees_include_zero_degree(self):
        self.assertEqual(degrees(self.edges)["D"], (3, 0))
        self.assertEqual(degrees(self.edges)["F"], (0, 0))

    def test_weighted_path_and_stale_heap_items(self):
        self.assertEqual(shortest_route(self.edges, "A", "C"), (5, ["A", "B", "C"]))
        self.assertEqual(dijkstra(self.edges, "A")[0], {"A": 0, "B": 2, "C": 5, "D": 3})

    def test_cheapest_route_can_differ_from_shortest_route(self):
        graph = AdjacencyListGraph()
        graph.add_route("AAA", "BBB", 200)
        graph.add_route("BBB", "CCC", 200)
        graph.add_route("AAA", "CCC", 500)
        shell = NetworkShell(graph)
        output = io.StringIO()
        with redirect_stdout(output):
            shell.onecmd("route AAA CCC")
            shell.onecmd("cheapest AAA CCC")
        self.assertEqual(output.getvalue().splitlines(), [
            "AAA -> BBB -> CCC | 400.0 km | 2 legs",
            "AAA -> CCC | $95.00 USD estimated | 1 legs",
        ])

    def test_same_airport_and_unreachable(self):
        self.assertEqual(shortest_route(self.edges, "F", "F"), (0, ["F"]))
        self.assertIsNone(shortest_route(self.edges, "D", "A"))

    def test_long_path_uses_iterative_reconstruction(self):
        edges = {node: {node + 1: 1} for node in range(1200)}
        edges[1200] = {}
        self.assertEqual(shortest_route(edges, 0, 1200), (1200, list(range(1201))))


if __name__ == "__main__":
    unittest.main()
