"""Command line: review one quote, or score a reviewer on the evaluation set."""

import argparse
import json
import sys
from pathlib import Path

from .documents import DocumentError, parse_quote, parse_spec
from .llm import DEFAULT_MODEL, PRICES, ReviewError, connect


def _table(rows):
    if not rows:
        return "no results"
    header = list(rows[0])
    body = [["-" if r[h] is None else str(r[h]) for h in header] for r in rows]
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return "\n".join(lines + ["| " + " | ".join(r) + " |" for r in body])


def _print_report(report, clauses):
    print(f"{len(report['findings'])} findings, to be confirmed by an engineer\n")
    for f in report["findings"]:
        print(f"[{f['status'].upper()}] clause {f['clause']}: {clauses.get(f['clause'], '')}")
        print(f"    quote: {', '.join(f['quote_lines']) or 'no matching line'}")
        print(f"    {f['explanation']}\n")
    if report["unresolved"]:
        print(f"No verdict for clauses {', '.join(report['unresolved'])}: check these by hand.")
    for e in report["arithmetic"]["errors"]:
        print(f"[ARITHMETIC] {e['line']}: stated {e['stated']}, expected {e['expected']}")
    u = report["usage"]
    print(f"\n{u['calls']} model calls, {u['seconds']:.1f} s, ${u['cost_usd']:.4f}")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="tenderreview", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--method", choices=["agent", "single", "baseline"], default="agent")
    shared.add_argument("--model", choices=list(PRICES), default=DEFAULT_MODEL)
    shared.add_argument("--effort", choices=["low", "medium", "high"], default="medium")

    one = commands.add_parser("review", parents=[shared], help="review one quote")
    one.add_argument("--spec", type=Path, required=True, help="current tender revision (.md or .txt)")
    one.add_argument("--previous", type=Path, help="previous tender revision")
    one.add_argument("--quote", type=Path, required=True, help="quote as CSV")
    one.add_argument("--notes", type=Path, help="notes and exclusions, one per line")
    one.add_argument("--json", action="store_true", help="print the full report as JSON")

    many = commands.add_parser("eval", parents=[shared], help="score a reviewer on the evaluation set")
    many.add_argument("--split", choices=["dev", "test", "all"], default="dev")
    many.add_argument("--cases", nargs="+", help="run only these quotes")
    many.add_argument("--max-usd", type=float, default=1.0, help="stop when this much is spent")
    many.add_argument("--workers", type=int, default=4, help="quotes reviewed at the same time")
    many.add_argument("--db", type=Path, default=Path("runs.db"))
    args = parser.parse_args(argv)

    try:
        client = None if args.method == "baseline" else connect()
        if args.command == "review":
            from .review import review

            clauses = parse_spec(args.spec.read_text())
            previous = parse_spec(args.previous.read_text()) if args.previous else {}
            quote = parse_quote(args.quote.read_text(), args.notes.read_text() if args.notes else "")
            report = review(
                clauses, previous, quote, method=args.method, client=client, model=args.model, effort=args.effort
            )
            print(json.dumps(report, indent=2)) if args.json else _print_report(report, clauses)
        else:
            from . import evaluate

            db = evaluate.connect(args.db)
            baseline = args.method == "baseline"
            run_id = evaluate.run(
                db,
                method=args.method,
                model=None if baseline else args.model,
                effort=None if baseline else args.effort,
                split=args.split,
                cases=args.cases,
                client=client,
                max_usd=args.max_usd,
                workers=args.workers,
            )
            print("\n" + _table(evaluate.summary(db, [run_id])) + "\n")
            for m in evaluate.mistakes(db, run_id):
                print(json.dumps(m))
            print(f"\nrun id: {run_id}")
    except (DocumentError, ReviewError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
