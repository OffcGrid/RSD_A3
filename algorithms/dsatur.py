from .utils import colors_dict, compute_conflicts


def solve_dsatur(graph):
    """DSATUR heuristic adapted to k channels."""
    n = graph["n"]
    k = graph["k"]
    adj = graph["adj"]
    node_ids = graph["node_ids"]

    if n == 0:
        return {
            "algorithm": "dsatur",
            "label": "DSATUR",
            "colors": {},
            "conflicts": 0,
            "conflicting_edges": [],
            "is_optimal": True,
            "timed_out": False,
            "explored_nodes": 0,
            "pruned_nodes": 0,
        }

    colors = [-1] * n
    sat_colors = [set() for _ in range(n)]
    uncolored_deg = [len(adj[u]) for u in range(n)]
    uncolored = set(range(n))

    while uncolored:
        u = max(
            uncolored,
            key=lambda v: (len(sat_colors[v]), uncolored_deg[v], len(adj[v]), -v),
        )
        counts = [0] * k
        for w in adj[u]:
            if colors[w] != -1:
                counts[colors[w]] += 1
        best_c = min(range(k), key=lambda c: (counts[c], c))
        colors[u] = best_c
        uncolored.remove(u)

        for w in adj[u]:
            if w in uncolored:
                sat_colors[w].add(best_c)
                uncolored_deg[w] -= 1

    conflict_count, conflicting_edges = compute_conflicts(colors, graph["edges"], node_ids)
    return {
        "algorithm": "dsatur",
        "label": "DSATUR",
        "colors": colors_dict(colors, node_ids),
        "conflicts": conflict_count,
        "conflicting_edges": conflicting_edges,
        "is_optimal": conflict_count == 0,
        "timed_out": False,
        "explored_nodes": 0,
        "pruned_nodes": 0,
    }