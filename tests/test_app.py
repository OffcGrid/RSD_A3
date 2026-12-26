import itertools
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import app
from solvers import (
    get_preset,
    normalize_graph,
    run_comparison,
    solve_branch_and_bound,
    solve_dsatur,
    solve_smallest_last,
    solve_welsh_powell,
)


def brute_force_min_conflicts(nodes, edges, k):
    """Reference brute-force optimum for tiny graphs to verify Branch & Bound."""
    graph = normalize_graph(nodes, edges, k)
    n = graph["n"]
    best = len(graph["edges"])
    for assignment in itertools.product(range(k), repeat=n):
        conflicts = sum(1 for u, v in graph["edges"] if assignment[u] == assignment[v])
        if conflicts < best:
            best = conflicts
            if best == 0:
                return 0
    return best


class TestSolvers(unittest.TestCase):
    def test_k4_with_3_channels_exact_optimum(self):
        nodes = ["A", "B", "C", "D"]
        edges = [["A", "B"], ["A", "C"], ["A", "D"], ["B", "C"], ["B", "D"], ["C", "D"]]
        graph = normalize_graph(nodes, edges, 3)

        bb = solve_branch_and_bound(graph, time_limit=2.0)
        self.assertTrue(bb["is_optimal"])
        self.assertFalse(bb["timed_out"])
        self.assertEqual(bb["conflicts"], 1)
        self.assertGreater(len(bb["tree"]), 0)

    def test_branch_and_bound_matches_bruteforce_on_small_preset(self):
        preset = get_preset("small")
        graph = normalize_graph(preset["nodes"], preset["edges"], preset["k"])
        bb = solve_branch_and_bound(graph, time_limit=3.0)
        expected = brute_force_min_conflicts(preset["nodes"], preset["edges"], preset["k"])
        self.assertTrue(bb["is_optimal"])
        self.assertEqual(bb["conflicts"], expected)

    def test_bipartite_cycle_2_channels_zero_conflicts(self):
        nodes = ["A", "B", "C", "D"]
        edges = [["A", "B"], ["B", "C"], ["C", "D"], ["D", "A"]]
        graph = normalize_graph(nodes, edges, 2)

        for solver in (solve_smallest_last, solve_welsh_powell, solve_dsatur, solve_branch_and_bound):
            res = solver(graph)
            self.assertEqual(res["conflicts"], 0)
            self.assertEqual(len(res["colors"]), 4)

    def test_smallest_last_traces_all_steps(self):
        preset = get_preset("small")
        graph = normalize_graph(preset["nodes"], preset["edges"], preset["k"])
        sl = solve_smallest_last(graph)

        self.assertEqual(len(sl["removal_steps"]), graph["n"])
        self.assertEqual(len(sl["coloring_steps"]), graph["n"])
        self.assertEqual(list(reversed(sl["removal_order"])), sl["coloring_order"])

    def test_time_limit_never_claims_optimality_when_timed_out(self):
        preset = get_preset("large")
        graph = normalize_graph(preset["nodes"], preset["edges"], 2)
        # Extremely short limit triggers timeout on dense 45-node graph
        bb = solve_branch_and_bound(graph, time_limit=0.0001, record_tree=False)
        if bb["timed_out"]:
            self.assertFalse(bb["is_optimal"])

    def test_large_instance_runs_heuristics_only_in_auto_mode(self):
        preset = get_preset("large")
        graph = normalize_graph(preset["nodes"], preset["edges"], preset["k"])
        cmp_res = run_comparison(graph, include_exact="auto")

        self.assertTrue(cmp_res["is_large"])
        self.assertFalse(cmp_res["optimum_proven"])
        bb_row = cmp_res["results"][0]
        self.assertEqual(bb_row["algorithm"], "branch_and_bound")
        self.assertTrue(bb_row["skipped"])

        for row in cmp_res["results"][1:]:
            self.assertFalse(row["skipped"])
            self.assertIsInstance(row["conflicts"], int)

    def test_invalid_inputs_raise_value_error(self):
        with self.assertRaises(ValueError):
            normalize_graph(["A"], [], 0)
        with self.assertRaises(ValueError):
            normalize_graph(["A"], [["A", "MISSING"]], 3)


class TestWebRoutes(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_home_route(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("RSD_A3", resp.get_data(as_text=True))

    def test_presets_routes(self):
        resp = self.client.get("/api/presets")
        self.assertEqual(resp.status_code, 200)
        keys = [p["key"] for p in resp.get_json()["presets"]]
        self.assertEqual(keys, ["small", "medium", "large"])

        resp_small = self.client.get("/api/presets/small")
        self.assertEqual(resp_small.status_code, 200)
        self.assertEqual(len(resp_small.get_json()["nodes"]), 8)

        resp_404 = self.client.get("/api/presets/unknown")
        self.assertEqual(resp_404.status_code, 404)

    def test_solve_route(self):
        payload = {
            "algorithm": "dsatur",
            "k": 3,
            "nodes": [{"id": "A", "label": "A"}, {"id": "B", "label": "B"}],
            "edges": [["A", "B"]],
        }
        resp = self.client.post("/api/solve", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["conflicts"], 0)
        self.assertNotEqual(data["colors"]["A"], data["colors"]["B"])

    def test_compare_route_and_validation(self):
        preset = get_preset("small")
        resp = self.client.post("/api/compare", json={
            "k": preset["k"],
            "nodes": preset["nodes"],
            "edges": preset["edges"],
        })
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(data["optimum_proven"])
        self.assertEqual(len(data["results"]), 4)

        bad_resp = self.client.post("/api/compare", json={"k": 0, "nodes": [], "edges": []})
        self.assertEqual(bad_resp.status_code, 400)


if __name__ == "__main__":
    unittest.main()