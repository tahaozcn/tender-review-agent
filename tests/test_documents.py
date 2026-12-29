import pytest

from tenderreview.documents import DocumentError, check_arithmetic, parse_quote, parse_spec, revision_changes

QUOTE = "item,description,qty,unit,unit_price,total\n1,Pump,2,pcs,100.00,200.00\n2,Tank,1,pc,50.00,{tank}\n,TOTAL,,,,{total}\n"


def test_spec_keeps_order_and_joins_wrapped_lines():
    spec = parse_spec(
        "# Title\nTechnical specification\n\n## 2 Works\n\n2.1 Supply a pump\nwith a drive.\n\n2.2 Test it.\n"
    )
    assert spec == {"2.1": "Supply a pump with a drive.", "2.2": "Test it."}


def test_spec_rejects_duplicate_and_unnumbered_text():
    with pytest.raises(DocumentError, match="twice"):
        parse_spec("1.1 A\n\n1.1 B")
    with pytest.raises(DocumentError, match="no numbered clauses"):
        parse_spec("just a letter")


def test_quote_numbers_lines_and_notes_separately():
    quote = parse_quote(QUOTE.format(tank="50.00", total="250.00"), "No crane.\n\nValid 30 days.\n")
    assert [x.id for x in quote.lines] == ["Q1", "Q2", "N1", "N2"]
    assert quote.line("N2").text == "Valid 30 days."


@pytest.mark.parametrize("bad", ["abc", "NaN", "", "Infinity"])
def test_quote_rejects_values_that_are_not_numbers(bad):
    with pytest.raises(DocumentError, match="Q2"):
        parse_quote(QUOTE.format(tank=bad, total="250.00"))


def test_quote_rejects_missing_columns():
    with pytest.raises(DocumentError, match="columns"):
        parse_quote("name,price\npump,3\n")


def test_arithmetic_is_silent_on_a_correct_quote():
    result = check_arithmetic(parse_quote(QUOTE.format(tank="50.00", total="250.00")))
    assert result == {"errors": [], "corrected_total": "250.00"}


def test_arithmetic_finds_line_and_total_errors():
    line = check_arithmetic(parse_quote(QUOTE.format(tank="45.00", total="245.00")))
    assert [e["line"] for e in line["errors"]] == ["Q2"]
    assert line["corrected_total"] == "250.00"
    total = check_arithmetic(parse_quote(QUOTE.format(tank="50.00", total="150.00")))
    assert total["errors"] == [{"line": "TOTAL", "stated": "150.00", "expected": "250.00"}]


def test_revision_changes_lists_added_changed_and_removed():
    changes = revision_changes({"1.1": "a", "1.2": "b", "1.3": "c"}, {"1.1": "a", "1.2": "B", "1.4": "d"})
    assert [(c["clause"], c["change"]) for c in changes] == [("1.2", "changed"), ("1.4", "added"), ("1.3", "removed")]
