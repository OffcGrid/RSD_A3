from .utils import colors_dict, compute_conflicts


def solve_smallest_last(graph):
    """Static Smallest-Last ordering followed by greedy min-conflict coloring."""
    n = graph["n"]
    k = graph["k"]
    adj = graph["adj"]
    node_ids = graph["node_ids"]
    node_labels = graph["node_labels"]

    if n == 0:
        return {
            "algorithm": "smallest_last",
            "label": "Smallest-Last (Glouton)",
            "colors": {},
            "colors_idx": [],
            "coloring_order_idx": [],
            "conflicts": 0,
            "conflicting_edges": [],
            "removal_steps": [],
            "coloring_steps": [],
            "is_optimal": True,
            "timed_out": False,
            "explored_nodes": 0,
            "pruned_nodes": 0,
        }

    remaining = set(range(n))
    deg = [len(adj[i]) for i in range(n)]
    removal_order = []
    removal_steps = []

    while remaining:
        u = min(remaining, key=lambda idx: (deg[idx], idx))
        rem_degrees = {node_ids[v]: deg[v] for v in sorted(remaining)}
        removal_steps.append({
            "node_id": node_ids[u],
            "node_label": node_labels[u],
            "degree": deg[u],
            "remaining_before": len(remaining),
            "remaining_degrees": rem_degrees,
        })
        removal_order.append(u)
        remaining.remove(u)
        for w in adj[u]:
            if w in remaining:
                deg[w] -= 1

    coloring_order = list(reversed(removal_order))
    colors = [-1] * n
    coloring_steps = []

    for u in coloring_order:
        counts = [0] * k
        for w in adj[u]:
            if colors[w] != -1:
                counts[colors[w]] += 1
        best_c = min(range(k), key=lambda c: (counts[c], c))
        colors[u] = best_c
        coloring_steps.append({
            "node_id": node_ids[u],
            "node_label": node_labels[u],
            "channel": best_c,
            "conflicts_by_channel": counts[:],
            "added_conflicts": counts[best_c],
        })

    conflict_count, conflicting_edges = compute_conflicts(colors, graph["edges"], node_ids)
    return {
        "algorithm": "smallest_last",
        "label": "Smallest-Last (Glouton)",
        "colors": colors_dict(colors, node_ids),
        "colors_idx": colors,
        "coloring_order_idx": coloring_order,
        "removal_order": [node_ids[u] for u in removal_order],
        "coloring_order": [node_ids[u] for u in coloring_order],
        "conflicts": conflict_count,
        "conflicting_edges": conflicting_edges,
        "removal_steps": removal_steps,
        "coloring_steps": coloring_steps,
        "is_optimal": conflict_count == 0,
        "timed_out": False,
        "explored_nodes": 0,
        "pruned_nodes": 0,
    }