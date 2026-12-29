"""Write recorded runs to site/data.json: python scripts/export_site.py RUN_ID [RUN_ID ...]

The first run is the one shown quote by quote. All runs appear in the comparison table.
"""

import argparse
import json
from pathlib import Path

from tenderreview import evaluate
from tenderreview.cases import load_inputs, load_truth
from tenderreview.documents import revision_changes

SITE = Path(__file__).resolve().parent.parent / "site"


def quote_view(name, report):
    truth = load_truth(name)
    clauses, previous, quote = load_inputs(name)
    return {
        "name": name,
        "supplier": truth["supplier"],
        "tender": truth["tender"],
        "planted": truth["defects"],
        "clauses": clauses,
        "before": {c["clause"]: c["before"] for c in revision_changes(previous, clauses) if c["change"] == "changed"},
        "lines": [
            {"id": x.id, "text": x.text, "amount": f"{x.qty} {x.unit}" if x.qty is not None else ""}
            for x in quote.lines
        ],
        "stated_total": str(quote.stated_total),
        "findings": sorted(report["findings"], key=lambda f: [int(n) for n in f["clause"].split(".")]),
        "unresolved": report["unresolved"],
        "arithmetic": report["arithmetic"],
        "rejections": len(report["rejections"]),
        "seconds": report["usage"]["seconds"],
        "cost_usd": report["usage"]["cost_usd"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+")
    parser.add_argument("--db", default="runs.db")
    args = parser.parse_args()
    db = evaluate.connect(args.db)
    rows = db.execute(
        "SELECT case_name, method, model, created, report FROM results WHERE run_id = ? AND report IS NOT NULL ORDER BY case_name",
        (args.runs[0],),
    ).fetchall()
    if not rows:
        raise SystemExit(f"no recorded reports for run {args.runs[0]}")
    data = {
        "run": {"method": rows[0]["method"], "model": rows[0]["model"], "date": rows[0]["created"][:10]},
        "quotes": [quote_view(r["case_name"], json.loads(r["report"])) for r in rows],
        "results": evaluate.summary(db, args.runs),
    }
    (SITE / "data.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    print(f"{len(rows)} quotes and {len(data['results'])} result rows written")


if __name__ == "__main__":
    main()
