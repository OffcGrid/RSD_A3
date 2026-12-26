import time
import tracemalloc

from algorithms import (
    solve_branch_and_bound,
    solve_dsatur,
    solve_smallest_last,
    solve_welsh_powell,
)
from presets import get_preset, list_presets

LARGE_NODE_THRESHOLD = 20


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