import pytest

from tenderreview import evaluate
from tenderreview.cases import case_names, load_inputs, load_truth
from tenderreview.documents import check_arithmetic, revision_changes
from tenderreview.verdicts import problems


def test_score_separates_finding_a_defect_from_naming_its_type():
    report = {"findings": [{"clause": "1", "status": "short"}, {"clause": "3", "status": "missing"}], "unsupported": []}
    assert evaluate.score(report, {"1": "outdated", "2": "missing"}) == {
        "found": 1, "typed": 0, "false_alarms": 1, "unsupported": 0,
    }  # fmt: skip


@pytest.mark.parametrize("name", case_names())
def test_planted_defects_are_consistent_with_the_documents(name):
    """A correct answer must exist for every defect, and it must pass the verifier."""
    truth = load_truth(name)
    clauses, previous, quote = load_inputs(name)
    assert not truth["defects"].keys() & truth["traps"].keys()
    changed = {c["clause"] for c in revision_changes(previous, clauses)}
    for clause, status in truth["defects"].items():
        lines = []
        if status in ("short", "outdated"):
            lines = [quote.lines[0].id]
        if status == "excluded":
            lines = [next(x.id for x in quote.lines if x.id.startswith("N"))]
        if status == "outdated":
            assert clause in changed
        answer = {"clause": clause, "status": status, "clause_evidence": clauses[clause], "quote_lines": lines}
        assert problems(answer, clauses, previous, quote) == []


@pytest.mark.parametrize("name", case_names())
def test_arithmetic_check_finds_exactly_the_planted_errors(name):
    kind = load_truth(name)["math_error"]
    errors = [e["line"] for e in check_arithmetic(load_inputs(name)[2])["errors"]]
    if kind is None:
        assert errors == []
    elif kind == "total":
        assert errors == ["TOTAL"]
    else:
        assert len(errors) == 1 and errors[0].startswith("Q")


def test_run_is_logged_and_summarised_with_sql(tmp_path):
    db = evaluate.connect(tmp_path / "runs.db")
    run_id = evaluate.run(db, method="baseline", model=None, effort=None, split="test", log=lambda _: None)
    basic, hard = evaluate.summary(db, [run_id])
    assert (basic["level"], basic["quotes"], basic["planted"], basic["errors"]) == ("basic", 8, 19, 0)
    assert (hard["level"], hard["quotes"], hard["planted"], hard["errors"]) == ("hard", 6, 34, 0)


def test_failed_review_counts_as_missed(tmp_path, monkeypatch):
    def fail(*_, **__):
        raise evaluate.ReviewError("model stopped early: refusal")

    monkeypatch.setattr(evaluate, "review", fail)
    db = evaluate.connect(tmp_path / "runs.db")
    run_id = evaluate.run(db, method="agent", model="m", effort="low", cases=["power-02"], log=lambda _: None)
    (row,) = evaluate.summary(db, [run_id])
    assert (row["found"], row["planted"], row["errors"]) == (0, 3, 1)


def test_no_new_quote_starts_after_the_spending_limit(tmp_path, monkeypatch):
    def costly(*_, **__):
        return {"findings": [], "unsupported": [], "usage": {"seconds": 1.0, "cost_usd": 0.6}}

    monkeypatch.setattr(evaluate, "review", costly)
    db = evaluate.connect(tmp_path / "runs.db")
    log = []
    evaluate.run(db, method="agent", model="m", effort="low", max_usd=1.0, workers=1, log=log.append)
    assert db.execute("SELECT COUNT(*) FROM results").fetchone()[0] == 2
    assert "30 quotes left" in log[-1]
