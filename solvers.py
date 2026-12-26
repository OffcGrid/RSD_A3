import math
import time
import tracemalloc

LARGE_NODE_THRESHOLD = 20
MAX_TREE_NODES = 250


def normalize_graph(nodes, edges, k):
    """Validate and convert graph inputs into indexed adjacency structures."""
    try:
        k_val = int(k)
    except (TypeError, ValueError):
        raise ValueError("Le nombre de canaux k doit être un entier.")
    if k_val < 1 or k_val > 20:
        raise ValueError("Le nombre de canaux k doit être compris entre 1 et 20.")

    if not isinstance(nodes, list):
        raise ValueError("La liste des points d'accès est invalide.")
    if not isinstance(edges, list):
        raise ValueError("La liste des liens est invalide.")

    clean_nodes = []
    id_to_idx = {}
    for i, raw in enumerate(nodes):
        if isinstance(raw, str):
            nid = raw.strip()
            label = nid
            x = 120 + (i % 6) * 110
            y = 100 + (i // 6) * 110
        elif isinstance(raw, dict):
            nid = str(raw.get("id", "")).strip()
            label = str(raw.get("label", nid)).strip() or nid
            x = float(raw.get("x", 120 + (i % 6) * 110))
            y = float(raw.get("y", 100 + (i // 6) * 110))
        else:
            raise ValueError("Format de point d'accès invalide.")

        if not nid:
            raise ValueError("Chaque point d'accès doit avoir un identifiant.")
        if nid in id_to_idx:
            raise ValueError(f"Identifiant dupliqué : {nid}")

        id_to_idx[nid] = len(clean_nodes)
        clean_nodes.append({"id": nid, "label": label, "x": x, "y": y})

    n = len(clean_nodes)
    adj = [set() for _ in range(n)]
    edge_pairs = set()

    for raw_edge in edges:
        if isinstance(raw_edge, (list, tuple)) and len(raw_edge) == 2:
            u_id, v_id = str(raw_edge[0]).strip(), str(raw_edge[1]).strip()
        elif isinstance(raw_edge, dict):
            u_id = str(raw_edge.get("source", "")).strip()
            v_id = str(raw_edge.get("target", "")).strip()
        else:
            raise ValueError("Format de lien invalide.")

        if u_id not in id_to_idx or v_id not in id_to_idx:
            raise ValueError(f"Lien vers un point d'accès inconnu : {u_id} - {v_id}")

        u, v = id_to_idx[u_id], id_to_idx[v_id]
        if u == v:
            continue
        pair = (min(u, v), max(u, v))
        if pair not in edge_pairs:
            edge_pairs.add(pair)
            adj[u].add(v)
            adj[v].add(u)

    adj_lists = [sorted(neighbors) for neighbors in adj]
    sorted_edges = sorted(edge_pairs)
    return {
        "k": k_val,
        "n": n,
        "nodes": clean_nodes,
        "node_ids": [node["id"] for node in clean_nodes],
        "node_labels": [node["label"] for node in clean_nodes],
        "id_to_idx": id_to_idx,
        "adj": adj_lists,
        "adj_sets": adj,
        "edges": sorted_edges,
    }


def compute_conflicts(colors, edges, node_ids):
    """Count conflicts and return conflicting edge ID pairs."""
    conflicting = []
    for u, v in edges:
        if colors[u] != -1 and colors[u] == colors[v]:
            conflicting.append([node_ids[u], node_ids[v]])
    return len(conflicting), conflicting


def colors_dict(colors, node_ids):
    """Convert index-based channel list to {node_id: channel} dict."""
    return {node_ids[i]: colors[i] for i in range(len(node_ids))}


def _measure_run(fn):
    """Measure execution time (ms) and peak traced memory (KB)."""
    was_tracing = tracemalloc.is_tracing()
    if not was_tracing:
        tracemalloc.start()
    else:
        tracemalloc.reset_peak()

    t0 = time.perf_counter()
    result = fn()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    _, peak_bytes = tracemalloc.get_traced_memory()

    if not was_tracing:
        tracemalloc.stop()

    return result, round(elapsed_ms, 3), round(peak_bytes / 1024.0, 2)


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
            "tree": [{"id": 0, "parent_id": None, "depth": 0, "node_id": None, "node_label": "Racine", "channel": None, "status": "solution", "is_best": True, "conflicts": 0, "reason": "Graphe vide (0 conflit)"}],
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


def run_algorithm(graph, algorithm, time_limit=3.0):
    """Run a single solver with timing and memory tracking."""
    if algorithm == "smallest_last":
        res, ms, kb = _measure_run(lambda: solve_smallest_last(graph))
    elif algorithm == "welsh_powell":
        res, ms, kb = _measure_run(lambda: solve_welsh_powell(graph))
    elif algorithm == "dsatur":
        res, ms, kb = _measure_run(lambda: solve_dsatur(graph))
    elif algorithm == "branch_and_bound":
        res, ms, kb = _measure_run(lambda: solve_branch_and_bound(graph, time_limit=time_limit))
    else:
        raise ValueError(f"Algorithme inconnu : {algorithm}")

    res["time_ms"] = ms
    res["memory_kb"] = kb
    return res


def run_comparison(graph, time_limit=3.0, include_exact="auto"):
    """Run Branch & Bound (unless skipped on large instances) and all 3 heuristics."""
    n = graph["n"]
    is_large = n > LARGE_NODE_THRESHOLD

    if include_exact == "auto":
        run_exact = not is_large
    else:
        run_exact = bool(include_exact)

    results = []
    exact_detail = None

    if run_exact:
        exact_res = run_algorithm(graph, "branch_and_bound", time_limit=time_limit)
        optimum = exact_res["conflicts"] if exact_res["is_optimal"] else None
        optimum_proven = exact_res["is_optimal"]
        exact_detail = {
            "tree": exact_res.get("tree", []),
            "tree_truncated": exact_res.get("tree_truncated", False),
            "order_labels": exact_res.get("order_labels", []),
            "is_optimal": exact_res["is_optimal"],
            "timed_out": exact_res["timed_out"],
            "conflicts": exact_res["conflicts"],
            "colors": exact_res["colors"],
        }
        results.append({
            "algorithm": "branch_and_bound",
            "label": exact_res["label"],
            "skipped": False,
            "skip_reason": None,
            "conflicts": exact_res["conflicts"],
            "gap": 0 if optimum_proven else None,
            "time_ms": exact_res["time_ms"],
            "memory_kb": exact_res["memory_kb"],
            "explored_nodes": exact_res["explored_nodes"],
            "pruned_nodes": exact_res["pruned_nodes"],
            "is_optimal": exact_res["is_optimal"],
            "timed_out": exact_res["timed_out"],
            "colors": exact_res["colors"],
            "conflicting_edges": exact_res["conflicting_edges"],
        })
    else:
        optimum = None
        optimum_proven = False
        results.append({
            "algorithm": "branch_and_bound",
            "label": "Branch & Bound (Exact)",
            "skipped": True,
            "skip_reason": f"Grande instance (> {LARGE_NODE_THRESHOLD} PA) : heuristiques uniquement",
            "conflicts": None,
            "gap": None,
            "time_ms": None,
            "memory_kb": None,
            "explored_nodes": None,
            "pruned_nodes": None,
            "is_optimal": False,
            "timed_out": False,
            "colors": {},
            "conflicting_edges": [],
        })

    sl_detail = None
    for algo in ("smallest_last", "welsh_powell", "dsatur"):
        h_res = run_algorithm(graph, algo)
        if algo == "smallest_last":
            sl_detail = {
                "removal_steps": h_res["removal_steps"],
                "coloring_steps": h_res["coloring_steps"],
                "removal_order": h_res["removal_order"],
                "coloring_order": h_res["coloring_order"],
                "conflicts": h_res["conflicts"],
            }
        gap = (h_res["conflicts"] - optimum) if optimum_proven else None
        results.append({
            "algorithm": algo,
            "label": h_res["label"],
            "skipped": False,
            "skip_reason": None,
            "conflicts": h_res["conflicts"],
            "gap": gap,
            "time_ms": h_res["time_ms"],
            "memory_kb": h_res["memory_kb"],
            "explored_nodes": 0,
            "pruned_nodes": 0,
            "is_optimal": h_res["is_optimal"] and not optimum_proven if h_res["conflicts"] == 0 else False,
            "timed_out": False,
            "colors": h_res["colors"],
            "conflicting_edges": h_res["conflicting_edges"],
        })

    return {
        "k": graph["k"],
        "node_count": n,
        "edge_count": len(graph["edges"]),
        "is_large": is_large,
        "optimum": optimum,
        "optimum_proven": optimum_proven,
        "results": results,
        "exact_detail": exact_detail,
        "sl_detail": sl_detail,
    }


def _build_large_campus():
    """Deterministic 45-AP university campus interference graph."""
    zones = [
        ("RES", "Résidence", 130, 120, 9),
        ("AMP", "Amphis", 390, 105, 9),
        ("BIB", "Biblio", 650, 130, 9),
        ("LAB", "Labos", 240, 360, 9),
        ("ADM", "Admin", 560, 360, 9),
    ]
    nodes = []
    idx = 1
    for prefix, title, cx, cy, count in zones:
        for j in range(count):
            angle = (2 * math.pi * j) / count
            radius = 65 + (j % 2) * 32
            x = round(cx + radius * math.cos(angle), 1)
            y = round(cy + radius * math.sin(angle), 1)
            nodes.append({"id": f"PA{idx}", "label": f"{prefix}-{j + 1}", "x": x, "y": y})
            idx += 1

    edges = []
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            dx = nodes[i]["x"] - nodes[j]["x"]
            dy = nodes[i]["y"] - nodes[j]["y"]
            dist = math.hypot(dx, dy)
            if dist <= 165:
                edges.append([nodes[i]["id"], nodes[j]["id"]])

    return {
        "key": "large",
        "name": "Grand campus — Université complète (45 PA)",
        "k": 4,
        "nodes": nodes,
        "edges": edges,
    }


PRESETS = {
    "small": {
        "key": "small",
        "name": "Petit campus — Bâtiment Sciences (8 PA)",
        "k": 3,
        "nodes": [
            {"id": "PA1", "label": "PA1 (Hall)", "x": 150, "y": 140},
            {"id": "PA2", "label": "PA2 (Amphi)", "x": 310, "y": 90},
            {"id": "PA3", "label": "PA3 (Labo 1)", "x": 150, "y": 320},
            {"id": "PA4", "label": "PA4 (Labo 2)", "x": 330, "y": 260},
            {"id": "PA5", "label": "PA5 (Couloir)", "x": 490, "y": 170},
            {"id": "PA6", "label": "PA6 (TD 1)", "x": 510, "y": 360},
            {"id": "PA7", "label": "PA7 (TD 2)", "x": 660, "y": 250},
            {"id": "PA8", "label": "PA8 (Biblio)", "x": 640, "y": 100},
        ],
        "edges": [
            ["PA1", "PA2"], ["PA1", "PA3"], ["PA1", "PA5"], ["PA1", "PA6"], ["PA1", "PA8"],
            ["PA2", "PA3"], ["PA2", "PA5"], ["PA2", "PA8"],
            ["PA3", "PA4"], ["PA3", "PA5"], ["PA3", "PA7"],
            ["PA4", "PA6"], ["PA4", "PA7"],
            ["PA5", "PA8"], ["PA7", "PA8"],
        ],
    },
    "medium": {
        "key": "medium",
        "name": "Campus moyen — Pôle Ingénierie (15 PA)",
        "k": 3,
        "nodes": [
            {"id": "PA1", "label": "PA1", "x": 110, "y": 110},
            {"id": "PA2", "label": "PA2", "x": 220, "y": 80},
            {"id": "PA3", "label": "PA3", "x": 250, "y": 190},
            {"id": "PA4", "label": "PA4", "x": 130, "y": 230},
            {"id": "PA5", "label": "PA5", "x": 180, "y": 340},
            {"id": "PA6", "label": "PA6", "x": 380, "y": 110},
            {"id": "PA7", "label": "PA7", "x": 450, "y": 210},
            {"id": "PA8", "label": "PA8", "x": 370, "y": 300},
            {"id": "PA9", "label": "PA9", "x": 460, "y": 390},
            {"id": "PA10", "label": "PA10", "x": 310, "y": 410},
            {"id": "PA11", "label": "PA11", "x": 600, "y": 110},
            {"id": "PA12", "label": "PA12", "x": 690, "y": 190},
            {"id": "PA13", "label": "PA13", "x": 610, "y": 290},
            {"id": "PA14", "label": "PA14", "x": 700, "y": 370},
            {"id": "PA15", "label": "PA15", "x": 560, "y": 420},
        ],
        "edges": [
            ["PA1", "PA2"], ["PA1", "PA3"], ["PA1", "PA4"], ["PA2", "PA3"], ["PA3", "PA4"],
            ["PA3", "PA5"], ["PA4", "PA5"], ["PA2", "PA6"], ["PA3", "PA6"], ["PA3", "PA7"],
            ["PA5", "PA8"], ["PA5", "PA10"], ["PA6", "PA7"], ["PA6", "PA8"], ["PA7", "PA8"],
            ["PA7", "PA9"], ["PA8", "PA9"], ["PA8", "PA10"], ["PA9", "PA10"], ["PA6", "PA11"],
            ["PA7", "PA11"], ["PA7", "PA13"], ["PA9", "PA13"], ["PA9", "PA15"], ["PA11", "PA12"],
            ["PA11", "PA13"], ["PA12", "PA13"], ["PA12", "PA14"], ["PA13", "PA14"], ["PA13", "PA15"],
            ["PA14", "PA15"],
        ],
    },
    "large": _build_large_campus(),
}


def list_presets():
    """Return preset summaries for the UI."""
    return [
        {
            "key": p["key"],
            "name": p["name"],
            "k": p["k"],
            "node_count": len(p["nodes"]),
            "edge_count": len(p["edges"]),
        }
        for p in PRESETS.values()
    ]


def get_preset(name):
    """Return a preset dictionary or None if missing."""
    return PRESETS.get(name)