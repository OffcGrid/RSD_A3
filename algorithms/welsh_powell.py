from .utils import colors_dict, compute_conflicts


def solve_welsh_powell(graph):
    """Welsh-Powell heuristic adapted to k channels."""
    n = graph["n"]
    k = graph["k"]
    adj = graph["adj"]
    node_ids = graph["node_ids"]

    if n == 0:
        return {
            "algorithm": "welsh_powell",
            "label": "Welsh-Powell",
            "colors": {},
            "conflicts": 0,
            "conflicting_edges": [],
            "is_optimal": True,
            "timed_out": False,
            "explored_nodes": 0,
            "pruned_nodes": 0,
        }

    order = sorted(range(n), key=lambda u: (-len(adj[u]), u))
    colors = [-1] * n

    for c in range(k):
        for u in order:
            if colors[u] == -1 and all(colors[w] != c for w in adj[u]):
                colors[u] = c

    for u in order:
        if colors[u] == -1:
            counts = [0] * k
            for w in adj[u]:
                if colors[w] != -1:
                    counts[colors[w]] += 1
            colors[u] = min(range(k), key=lambda c: (counts[c], c))

    conflict_count, conflicting_edges = compute_conflicts(colors, graph["edges"], node_ids)
    return {
        "algorithm": "welsh_powell",
        "label": "Welsh-Powell",
        "colors": colors_dict(colors, node_ids),
        "conflicts": conflict_count,
        "conflicting_edges": conflicting_edges,
        "is_optimal": conflict_count == 0,
        "timed_out": False,
        "explored_nodes": 0,
        "pruned_nodes": 0,
    }