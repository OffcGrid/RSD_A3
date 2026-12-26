import time

from .smallest_last import solve_smallest_last
from .utils import colors_dict, compute_conflicts

MAX_TREE_NODES = 250


def _min_clique_conflicts(m, k):
    """Minimum possible conflicts inside a clique of size m colored with k channels."""
    if m <= k:
        return 0
    q, r = divmod(m, k)
    return r * (q + 1) * q // 2 + (k - r) * q * (q - 1) // 2


def solve_branch_and_bound(graph, time_limit=3.0, record_tree=True):
    """Exact Branch & Bound initialized by Smallest-Last ordering and upper bound."""
    n = graph["n"]
    k = graph["k"]
    adj_sets = graph["adj_sets"]
    node_ids = graph["node_ids"]
    node_labels = graph["node_labels"]

    try:
        limit_sec = float(time_limit)
    except (TypeError, ValueError):
        limit_sec = 3.0
    limit_sec = max(0.1, min(60.0, limit_sec))

    if n == 0:
        return {
            "algorithm": "branch_and_bound",
            "label": "Branch & Bound (Exact)",
            "colors": {},
            "conflicts": 0,
            "conflicting_edges": [],
            "explored_nodes": 1,
            "pruned_nodes": 0,
            "is_optimal": True,
            "timed_out": False,
            "tree": [{
                "id": 0,
                "parent_id": None,
                "depth": 0,
                "node_id": None,
                "node_label": "Racine",
                "channel": None,
                "status": "solution",
                "is_best": True,
                "conflicts": 0,
                "reason": "Graphe vide (0 conflit)",
            }],
            "tree_truncated": False,
        }

    sl = solve_smallest_last(graph)
    order = sl["coloring_order_idx"]
    best_colors = sl["colors_idx"][:]
    best_conflicts = sl["conflicts"]

    allow_tree = bool(record_tree and n <= 12)
    tree = []
    tree_truncated = False

    def add_tree_node(parent_id, depth, u_idx, channel, status, conflicts, reason="", is_best=False):
        nonlocal tree_truncated
        if not allow_tree:
            return None
        if len(tree) >= MAX_TREE_NODES:
            tree_truncated = True
            return None
        nid = len(tree)
        tree.append({
            "id": nid,
            "parent_id": parent_id,
            "depth": depth,
            "node_id": node_ids[u_idx] if u_idx is not None else None,
            "node_label": node_labels[u_idx] if u_idx is not None else "Racine",
            "channel": channel,
            "status": status,
            "is_best": is_best,
            "conflicts": conflicts,
            "reason": reason,
        })
        return nid

    root_id = add_tree_node(
        None,
        0,
        None,
        None,
        "root",
        0,
        f"Borne sup. initiale (Smallest-Last) : {best_conflicts} conflit(s)",
    )

    if best_conflicts == 0:
        if allow_tree and tree:
            tree[0]["status"] = "solution"
            tree[0]["is_best"] = True
            tree[0]["reason"] = "Smallest-Last donne déjà 0 conflit (optimum prouvé)"
        conflict_count, conflicting_edges = compute_conflicts(best_colors, graph["edges"], node_ids)
        return {
            "algorithm": "branch_and_bound",
            "label": "Branch & Bound (Exact)",
            "colors": colors_dict(best_colors, node_ids),
            "conflicts": conflict_count,
            "conflicting_edges": conflicting_edges,
            "explored_nodes": 1,
            "pruned_nodes": 0,
            "is_optimal": True,
            "timed_out": False,
            "tree": tree,
            "tree_truncated": False,
            "order_labels": [node_labels[u] for u in order],
        }

    pos = [0] * n
    for idx, u in enumerate(order):
        pos[u] = idx

    prev_neighbors = [[] for _ in range(n)]
    for d, u in enumerate(order):
        for w in adj_sets[u]:
            if pos[w] < d:
                prev_neighbors[d].append(w)

    colors = [-1] * n
    explored_nodes = 1
    pruned_nodes = 0
    timed_out = False
    best_tree_node_id = None
    start_time = time.perf_counter()

    def lower_bound(d, base_conflicts):
        """Admissible lower bound combining colored-uncolored cross edges and disjoint cliques."""
        lb_cross = 0
        uncolored = order[d + 1:]

        for w in uncolored:
            colored_nbrs = [nbr for nbr in adj_sets[w] if colors[nbr] != -1]
            if len(colored_nbrs) >= k:
                counts = [0] * k
                for nbr in colored_nbrs:
                    counts[colors[nbr]] += 1
                lb_cross += min(counts)

        if base_conflicts + lb_cross >= best_conflicts:
            return base_conflicts + lb_cross

        lb_cliques = 0
        if len(uncolored) > k:
            uncolored_set = set(uncolored)
            candidates = [
                w for w in uncolored
                if sum(1 for nbr in adj_sets[w] if nbr in uncolored_set) >= k
            ]
            candidates.sort(
                key=lambda w: sum(1 for nbr in adj_sets[w] if nbr in uncolored_set),
                reverse=True,
            )
            used = set()
            for seed in candidates:
                if seed in used:
                    continue
                clique = [seed]
                for v in candidates:
                    if v not in used and v != seed and all(v in adj_sets[c_v] for c_v in clique):
                        clique.append(v)
                if len(clique) > k:
                    lb_cliques += _min_clique_conflicts(len(clique), k)
                    used.update(clique)

        return base_conflicts + lb_cross + lb_cliques

    def dfs(d, current_conflicts, max_used, parent_tree_id):
        nonlocal best_conflicts, best_colors, explored_nodes, pruned_nodes, timed_out, best_tree_node_id

        if time.perf_counter() - start_time >= limit_sec:
            timed_out = True
            return

        if d == n:
            if current_conflicts < best_conflicts:
                best_conflicts = current_conflicts
                best_colors = colors[:]
            return

        u = order[d]
        upper_c = min(k - 1, max_used + 1)
        candidates = []
        for c in range(upper_c + 1):
            added = sum(1 for w in prev_neighbors[d] if colors[w] == c)
            candidates.append((added, c))
        candidates.sort()

        for added, c in candidates:
            if timed_out or best_conflicts == 0:
                if best_conflicts == 0 and not timed_out:
                    pruned_nodes += 1
                    add_tree_node(
                        parent_tree_id,
                        d + 1,
                        u,
                        c,
                        "pruned",
                        current_conflicts + added,
                        "Optimum global (0) déjà atteint",
                    )
                break

            new_conflicts = current_conflicts + added
            if new_conflicts >= best_conflicts:
                pruned_nodes += 1
                add_tree_node(
                    parent_tree_id,
                    d + 1,
                    u,
                    c,
                    "pruned",
                    new_conflicts,
                    f"Conflits ({new_conflicts}) >= meilleur ({best_conflicts})",
                )
                continue

            colors[u] = c
            lb = lower_bound(d, new_conflicts)
            if lb >= best_conflicts:
                pruned_nodes += 1
                add_tree_node(
                    parent_tree_id,
                    d + 1,
                    u,
                    c,
                    "pruned",
                    new_conflicts,
                    f"Borne ({lb}) >= meilleur ({best_conflicts})",
                )
                colors[u] = -1
                continue

            explored_nodes += 1
            if d + 1 == n:
                best_conflicts = new_conflicts
                best_colors = colors[:]
                node_id_tree = add_tree_node(
                    parent_tree_id,
                    d + 1,
                    u,
                    c,
                    "solution",
                    new_conflicts,
                    f"Solution : {new_conflicts} conflit(s)",
                )
                if node_id_tree is not None:
                    best_tree_node_id = node_id_tree
            else:
                node_id_tree = add_tree_node(
                    parent_tree_id,
                    d + 1,
                    u,
                    c,
                    "visited",
                    new_conflicts,
                    f"Borne inf. : {lb} (meilleur : {best_conflicts})",
                )
                dfs(d + 1, new_conflicts, max(max_used, c), node_id_tree)

            colors[u] = -1

    dfs(0, 0, -1, root_id)

    if allow_tree and best_tree_node_id is not None and best_tree_node_id < len(tree):
        tree[best_tree_node_id]["is_best"] = True

    conflict_count, conflicting_edges = compute_conflicts(best_colors, graph["edges"], node_ids)
    return {
        "algorithm": "branch_and_bound",
        "label": "Branch & Bound (Exact)",
        "colors": colors_dict(best_colors, node_ids),
        "conflicts": conflict_count,
        "conflicting_edges": conflicting_edges,
        "explored_nodes": explored_nodes,
        "pruned_nodes": pruned_nodes,
        "is_optimal": not timed_out,
        "timed_out": timed_out,
        "tree": tree,
        "tree_truncated": tree_truncated,
        "order_labels": [node_labels[u] for u in order],
    }