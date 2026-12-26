import math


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