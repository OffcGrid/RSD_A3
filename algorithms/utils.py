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