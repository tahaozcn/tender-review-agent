"""The agent loop, tested with scripted model answers. No test calls the API."""

from types import SimpleNamespace as NS

import pytest

from tenderreview.documents import parse_quote
from tenderreview.llm import ReviewError
from tenderreview.review import MAX_REMINDERS, review
from tenderreview.verdicts import problems

NOW = {"1.1": "Supply three (3) pumps.", "1.2": "Provide crane hire.", "1.3": "The Employer will provide power."}
BEFORE = {"1.1": "Supply two (2) pumps.", "1.2": "Provide crane hire."}
QUOTE = parse_quote(
    "item,description,qty,unit,unit_price,total\n1,Pump,2,pcs,100,200\n,TOTAL,,,,200\n", "Cranage by client.\n"
)


def verdict(clause, status, evidence, lines=()):
    return {
        "clause": clause, "status": status, "clause_evidence": evidence,
        "quote_lines": list(lines), "explanation": "x",
    }  # fmt: skip


PUMP = verdict("1.1", "outdated", "three (3) pumps", ["Q1"])
CRANE = verdict("1.2", "excluded", "crane hire", ["N1"])
POWER = verdict("1.3", "not_required", "The Employer will provide power.")


def tool(name, **arguments):
    return NS(type="tool_use", id="t1", name=name, input=arguments)


def answer(*content, stop="tool_use"):
    usage = NS(input_tokens=100, cache_creation_input_tokens=0, cache_read_input_tokens=0, output_tokens=10)
    return NS(content=list(content), stop_reason=stop, usage=usage, model="claude-haiku-5-5")


class FakeClient:
    """Plays back scripted answers and keeps the requests it received."""

    def __init__(self, *answers):
        self.answers, self.requests = list(answers), []
        self.messages = NS(create=self.create)

    def create(self, **request):
        self.requests.append({**request, "messages": list(request["messages"])})
        return self.answers.pop(0)


def run(*answers, method="agent"):
    client = FakeClient(*answers)
    return review(NOW, BEFORE, QUOTE, method=method, client=client, model="claude-haiku-5-5"), client


DONE = answer(NS(type="text", text="done"), stop="end_turn")


def test_agent_reports_defects_and_clears_the_rest():
    report, _ = run(answer(tool("record_verdicts", verdicts=[PUMP, CRANE, POWER])), DONE)
    assert {f["clause"]: f["status"] for f in report["findings"]} == {"1.1": "outdated", "1.2": "excluded"}
    assert [c["clause"] for c in report["cleared"]] == ["1.3"]
    assert report["unresolved"] == []
    assert report["usage"]["calls"] == 2


def test_rejected_verdict_goes_back_to_the_model_and_is_not_stored():
    invented = verdict("1.2", "excluded", "crane hire for six weeks", ["N1"])
    report, client = run(
        answer(tool("record_verdicts", verdicts=[PUMP, invented, POWER])),
        answer(tool("record_verdicts", verdicts=[CRANE])),
        DONE,
    )
    feedback = client.requests[1]["messages"][-1]["content"][0]["content"]
    assert "exact copy" in feedback and '"open_clauses": ["1.2"]' in feedback
    assert len(report["findings"]) == 2 and len(report["rejections"]) == 1


def test_agent_is_reminded_of_open_clauses_and_then_leaves_them_to_a_person():
    first = answer(tool("record_verdicts", verdicts=[PUMP]))
    report, client = run(first, *[DONE] * (MAX_REMINDERS + 1))
    assert "1.2, 1.3" in client.requests[2]["messages"][-1]["content"]
    assert report["unresolved"] == ["1.2", "1.3"]


def test_history_is_only_ever_appended_to():
    _, client = run(
        answer(tool("compare_revisions")), answer(tool("record_verdicts", verdicts=[PUMP, CRANE, POWER])), DONE
    )
    for earlier, later in zip(client.requests, client.requests[1:], strict=False):
        assert later["messages"][: len(earlier["messages"])] == earlier["messages"]


@pytest.mark.parametrize("stop", ["max_tokens", "refusal"])
def test_tools_of_an_interrupted_answer_never_run(stop):
    with pytest.raises(ReviewError, match=stop):
        run(answer(tool("record_verdicts", verdicts=[PUMP]), stop=stop))


def test_schema_failure_is_retried_once():
    failed = answer(stop="schema_enforcement_failed")
    report, _ = run(failed, answer(tool("record_verdicts", verdicts=[PUMP, CRANE, POWER])), DONE)
    assert report["usage"]["calls"] == 3
    with pytest.raises(ReviewError, match="schema"):
        run(failed, failed)


def test_single_call_keeps_unsupported_verdicts_visible():
    import json

    invented = verdict("1.1", "short", "five pumps", ["Q9"])
    text = NS(type="text", text=json.dumps({"verdicts": [invented, CRANE, POWER]}))
    report, _ = run(answer(text, stop="end_turn"), method="single")
    assert report["unsupported"] == ["1.1"]


@pytest.mark.parametrize(
    ("bad", "reason"),
    [
        (verdict("9.9", "missing", "x"), "does not exist"),
        (verdict("1.1", "short", "three (3) pumps", ["Q7"]), "Q7"),
        (verdict("1.1", "covered", "three (3) pumps"), "needs the quote line"),
        (verdict("1.2", "missing", "crane hire", ["N1"]), "no line covers"),
        (verdict("1.2", "excluded", "crane hire"), "needs the quote line or note"),
        (verdict("1.2", "outdated", "crane hire", ["N1"]), "clause changed"),
        (verdict("1.3", "outdated", "will provide power", ["Q1"]), "clause changed"),
        (verdict("1.1", "missing", ""), "exact copy"),
    ],
)
def test_verifier_rejects(bad, reason):
    assert reason in " ".join(problems(bad, NOW, BEFORE, QUOTE))


# Suppliers also write "not included" inside a priced line. An earlier rule accepted notes only
# and sent correct verdicts back until the model gave up on them.
EXCLUDED_IN_LINE = verdict("1.2", "excluded", "crane hire", ["Q1"])


@pytest.mark.parametrize("good", [PUMP, CRANE, POWER, EXCLUDED_IN_LINE])
def test_verifier_accepts(good):
    assert problems(good, NOW, BEFORE, QUOTE) == []
