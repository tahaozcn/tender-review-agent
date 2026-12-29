"""The verdict format and the rules a verdict must pass before it is accepted."""

import re

DEFECTS = ("missing", "short", "outdated", "excluded")
STATUSES = ("covered", *DEFECTS, "not_required")

VERDICT_SCHEMA = {
    "type": "object",
    "properties": {
        "clause": {"type": "string", "description": "Clause number in the current revision, e.g. 3.2"},
        "status": {"type": "string", "enum": list(STATUSES)},
        "clause_evidence": {
            "type": "string",
            "description": "Words copied exactly from the clause that state the requirement",
        },
        "quote_lines": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Ids of the quote lines or notes that support the verdict, e.g. Q4 or N2",
        },
        "explanation": {"type": "string", "description": "One or two plain sentences for the engineer"},
    },
    "required": ["clause", "status", "clause_evidence", "quote_lines", "explanation"],
    "additionalProperties": False,
}

VERDICT_LIST_SCHEMA = {
    "type": "object",
    "properties": {"verdicts": {"type": "array", "items": VERDICT_SCHEMA}},
    "required": ["verdicts"],
    "additionalProperties": False,
}


def _flat(text):
    return re.sub(r"\s+", " ", text).strip().casefold()


def problems(verdict, clauses, previous, quote):
    """Return the reasons to reject a verdict. An empty list means it is accepted."""
    clause, status, lines = verdict["clause"], verdict["status"], verdict["quote_lines"]
    if clause not in clauses:
        return [f"clause {clause} does not exist in the current revision"]
    found = []
    evidence = _flat(verdict["clause_evidence"])
    if not evidence or evidence not in _flat(clauses[clause]):
        found.append("clause_evidence is not an exact copy of words from the clause")
    unknown = [x for x in lines if quote.line(x) is None]
    if unknown:
        found.append(f"quote lines do not exist: {', '.join(unknown)}")
    if status in ("covered", "short", "outdated", "excluded") and not lines:
        found.append(f"status '{status}' needs the quote line or note it is based on")
    if status == "missing" and lines:
        found.append("status 'missing' means no line covers the clause, but lines were given")
    if status == "outdated" and previous.get(clause) in (None, clauses[clause]):
        found.append("status 'outdated' is only possible when the clause changed between the revisions")
    return found
