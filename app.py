from __future__ import annotations

from flask import Flask, request, jsonify, send_from_directory

from core.pfd import find_candidate_keys
from core.bcnf import decompose_bcnf, check_lossless, check_dependency_preserving
from core.three_nf import decompose_3nf

app = Flask(__name__, static_folder="static", static_url_path="")


@app.route("/")
def index():
    """Serve the main page."""
    return send_from_directory("static", "index.html")


@app.route("/api/decompose", methods=["POST"])
def decompose():
    """Accept schema, scale, and PFDs; return BCNF and/or 3NF decomposition."""
    data = request.get_json(force=True)

    # Parse input
    attributes = frozenset(data["attributes"])
    scale = sorted((float(v) for v in data["scale"]), reverse=True)
    pfds: list[tuple[frozenset[str], frozenset[str], float]] = []
    for fd in data["pfds"]:
        pfds.append((
            frozenset(fd["lhs"]),
            frozenset(fd["rhs"]),
            float(fd["degree"]),
        ))
    method = data.get("method", "both")

    # Minimum threshold from the scale
    min_threshold = min(scale) if scale else 0.0

    # Candidate keys
    keys = find_candidate_keys(attributes, pfds, min_threshold)

    response: dict = {
        "attributes": sorted(attributes),
        "scale": scale,
        "pfds": [
            {"lhs": sorted(lhs), "rhs": sorted(rhs), "degree": deg}
            for lhs, rhs, deg in pfds
        ],
        "candidate_keys": [sorted(k) for k in keys],
    }

    # BCNF
    if method in ("bcnf", "both"):
        bcnf_result, bcnf_steps = decompose_bcnf(attributes, pfds)
        response["bcnf"] = {
            "relations": [
                {
                    "attributes": sorted(attrs),
                    "pfds": [
                        {"lhs": sorted(l), "rhs": sorted(r), "degree": d}
                        for l, r, d in rpfds
                    ],
                }
                for attrs, rpfds in bcnf_result
            ],
            "steps": bcnf_steps,
            "is_lossless": check_lossless(attributes, bcnf_result, pfds),
            "is_dependency_preserving": check_dependency_preserving(
                pfds, bcnf_result
            ),
        }

    # 3NF
    if method in ("3nf", "both"):
        tnf_result, tnf_steps = decompose_3nf(attributes, pfds)
        response["three_nf"] = {
            "relations": [
                {
                    "attributes": sorted(attrs),
                    "pfds": [
                        {"lhs": sorted(l), "rhs": sorted(r), "degree": d}
                        for l, r, d in rpfds
                    ],
                }
                for attrs, rpfds in tnf_result
            ],
            "steps": tnf_steps,
            "is_lossless": check_lossless(attributes, tnf_result, pfds),
            "is_dependency_preserving": check_dependency_preserving(
                pfds, tnf_result
            ),
        }

    return jsonify(response)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
