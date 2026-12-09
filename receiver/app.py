
import os
import json
from pathlib import Path
from datetime import datetime, timezone

from flask import Flask, request, jsonify

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
LATEST = BASE_DIR / "testreport.json"
HISTORY = BASE_DIR / "reports"
TOKEN = os.getenv("REPORT_TOKEN", "")

app.config["MAX_CONTENT_LENGTH"] = 1_000_000


def validate(report):
    if not isinstance(report, dict):
        return "Report must be a JSON object"

    required = [
        "repository",
        "branch",
        "commitSha",
        "pipelineRunId",
        "executionTimestamp"
    ]

    for key in required:
        if not report.get(key):
            return f"Missing field: {key}"

    if report.get("overallStatus") not in ["passed", "failed"]:
        return 'overallStatus must be "passed" or "failed"'

    summary = report.get("summary")

    if not isinstance(summary, dict):
        return "summary must be an object"

    values = [summary.get(k) for k in ["total", "passed", "failed"]]

    if any(type(value) is not int for value in values):
        return "summary needs integer total, passed and failed"

    if not isinstance(report.get("tests"), list):
        return "tests must be an array"

    return None


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/report")
def receive_report():
    if TOKEN and request.headers.get("X-Report-Token") != TOKEN:
        return jsonify({"error": "Unauthorized"}), 401

    report = request.get_json(silent=True)

    if report is None:
        return jsonify({"error": "Invalid JSON"}), 400

    problem = validate(report)

    if problem:
        return jsonify({"error": problem}), 422

    content = json.dumps(report, indent=2)

    LATEST.write_text(content, encoding="utf-8")
    HISTORY.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now(timezone.utc).isoformat()
    stamp = stamp.replace(":", "-").replace(".", "-")

    filename = (
        f"{stamp}_{report['overallStatus']}_"
        f"{str(report['commitSha'])[:7]}.json"
    )

    (HISTORY / filename).write_text(content, encoding="utf-8")

    print(
        f"{report['overallStatus'].upper()} "
        f"{report['summary']['passed']}/"
        f"{report['summary']['total']} tests passed"
    )

    return jsonify({"saved": "testreport.json"}), 200


@app.errorhandler(413)
def too_large(error):
    return jsonify({"error": "Report too large"}), 413


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
