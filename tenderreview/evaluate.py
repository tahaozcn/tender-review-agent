"""Score the reviewers on quotes whose defects are known, and log every run in SQLite."""

import json
import secrets
import sqlite3
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import UTC, datetime

from .cases import case_names, load_inputs, load_truth
from .llm import ReviewError
from .review import review

SCHEMA = """
CREATE TABLE IF NOT EXISTS results (
    run_id TEXT NOT NULL, created TEXT NOT NULL,
    method TEXT NOT NULL, model TEXT, effort TEXT,
    case_name TEXT NOT NULL, split TEXT NOT NULL, level TEXT NOT NULL,
    planted INTEGER NOT NULL, found INTEGER NOT NULL, typed INTEGER NOT NULL,
    false_alarms INTEGER NOT NULL, unsupported INTEGER NOT NULL,
    seconds REAL NOT NULL, cost_usd REAL NOT NULL,
    error TEXT, report TEXT
);
"""

SUMMARY = """
SELECT method, COALESCE(model, '-') AS model, COALESCE(effort, '-') AS effort, split, level,
       COUNT(DISTINCT run_id) AS runs, COUNT(DISTINCT case_name) AS quotes,
       SUM(planted) AS planted,
       SUM(found) AS found,
       ROUND(100.0 * SUM(found) / SUM(planted), 1) AS recall,
       SUM(false_alarms) AS false_alarms,
       ROUND(100.0 * SUM(found) / NULLIF(SUM(found) + SUM(false_alarms), 0), 1) AS precision,
       ROUND(100.0 * SUM(typed) / NULLIF(SUM(found), 0), 1) AS right_type,
       SUM(unsupported) AS unsupported,
       SUM(error IS NOT NULL) AS errors,
       ROUND(AVG(seconds), 1) AS avg_seconds,
       ROUND(AVG(cost_usd), 4) AS avg_cost
FROM results
WHERE run_id IN (SELECT value FROM json_each(?))
GROUP BY method, model, effort, split, level
ORDER BY level, split, method, model
"""


def score(report, defects):
    """Compare findings with the planted defects, clause by clause."""
    predicted = {f["clause"]: f["status"] for f in report["findings"]}
    hits = predicted.keys() & defects.keys()
    return {
        "found": len(hits),
        "typed": sum(predicted[c] == defects[c] for c in hits),
        "false_alarms": len(predicted.keys() - defects.keys()),
        "unsupported": len(report["unsupported"]),
    }


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def _review_case(name, method, client, model, effort):
    """Return (scores, usage, report, error) for one quote."""
    # A failed review finds nothing, so it counts against recall instead of vanishing.
    scores = {"found": 0, "typed": 0, "false_alarms": 0, "unsupported": 0}
    try:
        report = review(*load_inputs(name), method=method, client=client, model=model, effort=effort)
    except (ReviewError, json.JSONDecodeError) as e:
        return scores, {"seconds": 0.0, "cost_usd": 0.0}, None, str(e) or type(e).__name__
    return score(report, load_truth(name)["defects"]), report["usage"], report, None


def run(db, *, method, model, effort, split="all", client=None, max_usd=1.0, cases=None, workers=5, log=print):
    """Review the quotes of a split, a few at a time.

    No new quote starts once max_usd is spent; quotes already running may still go a little over.
    """
    created = datetime.now(UTC).isoformat(timespec="seconds")
    run_id = "-".join([created, method, model or "none", effort or "none", secrets.token_hex(2)])
    waiting, running, spent = list(cases or case_names(split)), {}, 0.0
    with ThreadPoolExecutor(workers) as pool:
        while waiting or running:
            while waiting and len(running) < workers and spent < max_usd:
                name = waiting.pop(0)
                running[pool.submit(_review_case, name, method, client, model, effort)] = name
            if not running:
                log(f"stopped with {len(waiting)} quotes left: ${spent:.3f} spent, limit is ${max_usd:.2f}")
                break
            for future in wait(running, return_when=FIRST_COMPLETED).done:
                name = running.pop(future)
                scores, usage, report, error = future.result()
                truth = load_truth(name)
                spent += usage["cost_usd"]
                row = (
                    run_id,
                    created,
                    method,
                    model,
                    effort,
                    name,
                    truth["split"],
                    truth["level"],
                    len(truth["defects"]),
                )
                row += (scores["found"], scores["typed"], scores["false_alarms"], scores["unsupported"])
                row += (usage["seconds"], usage["cost_usd"], error, json.dumps(report) if report else None)
                db.execute(f"INSERT INTO results VALUES ({','.join('?' * len(row))})", row)
                db.commit()
                log(
                    f"{name:12} found {scores['found']}/{len(truth['defects'])}"
                    f"  false alarms {scores['false_alarms']}  ${usage['cost_usd']:.4f}"
                    + (f"  ERROR {error}" if error else "")
                )
    return run_id


def summary(db, run_ids):
    return [dict(r) for r in db.execute(SUMMARY, (json.dumps(run_ids),))]


def mistakes(db, run_id):
    """Every planted defect that was missed and every false alarm, for reading by hand."""
    out = []
    for row in db.execute("SELECT case_name, report FROM results WHERE run_id = ?", (run_id,)):
        defects = load_truth(row["case_name"])["defects"]
        findings = {f["clause"]: f for f in json.loads(row["report"])["findings"]} if row["report"] else {}
        for clause in sorted(defects.keys() - findings.keys()):
            out.append({"case": row["case_name"], "clause": clause, "kind": "missed", "expected": defects[clause]})
        for clause in sorted(findings.keys() - defects.keys()):
            finding = findings[clause]
            out.append(
                {
                    "case": row["case_name"], "clause": clause, "kind": "false alarm",
                    "said": finding["status"], "explanation": finding["explanation"],
                }
            )  # fmt: skip
    return out
