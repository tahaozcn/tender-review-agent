"""Read tenders and quotes, and do the checks that need no model."""

import csv
import io
import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CLAUSE = re.compile(r"^(\d+(?:\.\d+)+)\s+(.+)$")
CENT = Decimal("0.01")


class DocumentError(ValueError):
    """The input file cannot be read as a tender or a quote."""


@dataclass(frozen=True)
class QuoteLine:
    id: str  # Q1, Q2, ... for priced lines and N1, N2, ... for notes
    text: str
    qty: Decimal | None = None
    unit: str = ""
    unit_price: Decimal | None = None
    total: Decimal | None = None

    def render(self):
        if self.qty is None:
            return f"{self.id} | {self.text}"
        return f"{self.id} | {self.text} | {self.qty} {self.unit}"


@dataclass(frozen=True)
class Quote:
    lines: tuple[QuoteLine, ...]
    stated_total: Decimal | None

    def line(self, line_id):
        return next((x for x in self.lines if x.id == line_id), None)


def parse_spec(text):
    """Return {clause id: clause text} in document order."""
    clauses = {}
    current = None
    for raw in text.splitlines():
        line = raw.strip()
        match = CLAUSE.match(line)
        if match:
            current = match.group(1)
            if current in clauses:
                raise DocumentError(f"clause {current} appears twice")
            clauses[current] = match.group(2)
        elif not line or line.startswith("#"):
            current = None
        elif current:
            clauses[current] += " " + line
    if not clauses:
        raise DocumentError("no numbered clauses found, expected lines such as '2.1 Supply ...'")
    return clauses


def _number(value, where):
    try:
        number = Decimal(value.strip())
    except (InvalidOperation, AttributeError):
        raise DocumentError(f"{where}: '{value}' is not a number") from None
    if not number.is_finite():
        raise DocumentError(f"{where}: '{value}' is not a number")
    return number


def parse_quote(csv_text, notes_text=""):
    rows = csv.DictReader(io.StringIO(csv_text))
    needed = {"description", "qty", "unit", "unit_price", "total"}
    if not needed <= set(rows.fieldnames or []):
        raise DocumentError(f"quote needs the columns {', '.join(sorted(needed))}")
    lines, stated = [], None
    for row in rows:
        description = (row["description"] or "").strip()
        if description.upper() == "TOTAL":
            stated = _number(row["total"], "TOTAL")
            continue
        if not description:
            continue
        line_id = f"Q{len(lines) + 1}"
        lines.append(
            QuoteLine(
                line_id,
                description,
                _number(row["qty"], line_id),
                (row["unit"] or "").strip(),
                _number(row["unit_price"], line_id),
                _number(row["total"], line_id),
            )
        )
    if not lines:
        raise DocumentError("quote has no priced lines")
    notes = [n.strip() for n in notes_text.splitlines() if n.strip()]
    lines += [QuoteLine(f"N{i}", note) for i, note in enumerate(notes, 1)]
    return Quote(tuple(lines), stated)


def revision_changes(before, after):
    """List what changed between two revisions, clause by clause."""
    changes = []
    for clause_id, text in after.items():
        if clause_id not in before:
            changes.append({"clause": clause_id, "change": "added", "before": None, "after": text})
        elif before[clause_id] != text:
            changes.append({"clause": clause_id, "change": "changed", "before": before[clause_id], "after": text})
    for clause_id, text in before.items():
        if clause_id not in after:
            changes.append({"clause": clause_id, "change": "removed", "before": text, "after": None})
    return changes


def check_arithmetic(quote):
    """Recalculate every line and the grand total."""
    errors, correct_sum = [], Decimal(0)
    for line in quote.lines:
        if line.qty is None:
            continue
        expected = (line.qty * line.unit_price).quantize(CENT, ROUND_HALF_UP)
        correct_sum += expected
        # Suppliers round unit prices, so allow a cent.
        if abs(expected - line.total) > CENT:
            errors.append({"line": line.id, "stated": str(line.total), "expected": str(expected)})
    line_sum = sum((x.total for x in quote.lines if x.total is not None), Decimal(0))
    if quote.stated_total is not None and abs(line_sum - quote.stated_total) > CENT:
        errors.append({"line": "TOTAL", "stated": str(quote.stated_total), "expected": str(line_sum)})
    return {"errors": errors, "corrected_total": str(correct_sum)}
