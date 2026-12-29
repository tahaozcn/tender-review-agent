"""Build the synthetic evaluation set: python scripts/build_cases.py

Output is deterministic, so a changed file in data/ always means a changed source.
"""

import csv
import json
import random
import shutil
from pathlib import Path

from tenders import (
    CASES,
    COOLING,
    DEFECT_TYPE,
    EXTRA_LINES,
    EXTRA_NOTES,
    HARD_CASES,
    INTERIOR,
    MEP,
    POWER,
    SECURITY,
    SUPPLIERS,
    W,
)

DATA = Path(__file__).resolve().parent.parent / "data"


def spec_text(tender, revision):
    out = [f"# {tender['title']}", f"Technical specification, revision {revision}", ""]
    for number, name, clauses in tender["sections"]:
        out += [f"## {number} {name}", ""]
        for clause in clauses:
            text = clause.text
            if revision == "A" and clause.before != "same":
                text = clause.before
            if text is None:
                continue
            out += [f"{clause.id} {text}", ""]
    return "\n".join(out)


def build_quote(name, tender, defects, traps, math, hard=False):
    rng = random.Random(name)
    works = [c for _, _, cs in tender["sections"] for c in cs if isinstance(c, W)]
    extra_words = {}
    for clause in works:
        if traps.get(clause.id) == "bundle":
            host, words = clause.bundle
            if host in defects:
                raise ValueError(f"{name}: {clause.id} is bundled into defective {host}")
            extra_words[host] = words

    rows, notes = [], []
    for clause in works:
        defect, trap = defects.get(clause.id), traps.get(clause.id)
        if defect in ("missing", "excluded") or trap == "bundle":
            if defect == "excluded":
                notes.append(clause.exclusion)
            continue
        if trap:
            variant = getattr(clause, trap)
        elif defect == "undercut":
            variant = clause.line
            notes.append(clause.undercut)
        else:
            variant = getattr(clause, defect) if defect else clause.line
        if variant is None or (defect == "undercut" and not clause.undercut):
            raise ValueError(f"{name}: {clause.id} has no text for {defect or trap}")
        if isinstance(variant, str):
            notes.append(variant)
            continue
        for part in variant if isinstance(variant, list) else [variant]:
            desc, qty, unit, price = part
            if clause.id in extra_words:
                desc = f"{desc}, {extra_words.pop(clause.id)}"
            price = round(price * rng.uniform(0.94, 1.06), 2)
            rows.append([desc, qty, unit, price, round(qty * price, 2)])
    if hard:
        rows += [[*x, round(x[1] * x[3], 2)] for x in EXTRA_LINES]
        notes += EXTRA_NOTES

    # Suppliers do not follow the order of the specification.
    rng.shuffle(rows)
    true_total = round(sum(r[4] for r in rows), 2)
    stated_total = true_total
    if math == "line":
        row = max(rows, key=lambda r: r[1])
        row[4] = round(row[4] * 0.9, 2)
        stated_total = round(sum(r[4] for r in rows), 2)
    elif math == "total":
        stated_total = round(true_total - 10000, 2)

    notes += ["Prices are in EUR and exclude VAT.", "Payment: 30% advance, balance against progress."]
    rng.shuffle(notes)
    return rows, notes, stated_total


def main():
    shutil.rmtree(DATA, ignore_errors=True)
    for tender in (POWER, COOLING, SECURITY, MEP, INTERIOR):
        folder = DATA / "tenders" / tender["id"]
        folder.mkdir(parents=True)
        for revision in "AB":
            (folder / f"rev_{revision.lower()}.md").write_text(spec_text(tender, revision))

    cases = [(*c, False) for c in CASES] + [(*c, True) for c in HARD_CASES]
    for i, (name, tender, defects, traps, math, hard) in enumerate(cases):
        folder = DATA / "cases" / name
        folder.mkdir(parents=True)
        rows, notes, total = build_quote(name, tender, defects, traps, math, hard)
        with (folder / "quote.csv").open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["item", "description", "qty", "unit", "unit_price", "total"])
            for n, row in enumerate(rows, 1):
                writer.writerow([n, *row])
            writer.writerow(["", "TOTAL", "", "", "", total])
        (folder / "notes.txt").write_text("\n".join(notes) + "\n")
        truth = {
            "case": name,
            "tender": tender["id"],
            "split": tender["split"],
            "supplier": SUPPLIERS[i % len(SUPPLIERS)],
            "level": "hard" if hard else "basic",
            "defects": {c: DEFECT_TYPE.get(d, d) for c, d in defects.items()},
            "traps": traps,
            "math_error": math,
        }
        (folder / "truth.json").write_text(json.dumps(truth, indent=2) + "\n")
    for level in (CASES, HARD_CASES):
        print(f"{len(level)} quotes, {sum(len(c[2]) for c in level)} defects, {sum(len(c[3]) for c in level)} traps")


if __name__ == "__main__":
    main()
