from flask import Flask, jsonify, render_template, request

from solvers import get_preset, list_presets, normalize_graph, run_algorithm, run_comparison

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/presets", methods=["GET"])
def api_presets():
    return jsonify({"presets": list_presets()})


@app.route("/api/presets/<name>", methods=["GET"])
def api_preset_detail(name):
    preset = get_preset(name)
    if preset is None:
        return jsonify({"error": f"Exemple inconnu : {name}"}), 404
    return jsonify(preset)


@app.route("/api/solve", methods=["POST"])
def api_solve():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Corps JSON attendu."}), 400

    algorithm = data.get("algorithm", "branch_and_bound")
    time_limit = data.get("time_limit", 60.0)

    try:
        graph = normalize_graph(
            data.get("nodes", []),
            data.get("edges", []),
            data.get("k", 3),
        )
        result = run_algorithm(graph, algorithm, time_limit=time_limit)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    result["k"] = graph["k"]
    result["node_count"] = graph["n"]
    result["edge_count"] = len(graph["edges"])
    return jsonify(result)


@app.route("/api/compare", methods=["POST"])
def api_compare():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Corps JSON attendu."}), 400

    time_limit = data.get("time_limit", 3.0)
    include_exact = data.get("include_exact", "auto")

    try:
        graph = normalize_graph(
            data.get("nodes", []),
            data.get("edges", []),
            data.get("k", 3),
        )
        summary = run_comparison(graph, time_limit=time_limit, include_exact=include_exact)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify(summary)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)