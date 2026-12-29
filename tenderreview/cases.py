"""Load the evaluation quotes. The truth file is kept apart from what a reviewer sees."""

import json
from pathlib import Path

from .documents import parse_quote, parse_spec

DATA = Path(__file__).resolve().parent.parent / "data"


def case_names(split="all"):
    names = sorted(p.name for p in (DATA / "cases").iterdir() if p.is_dir())
    return [n for n in names if split == "all" or load_truth(n)["split"] == split]


def load_truth(name):
    return json.loads((DATA / "cases" / name / "truth.json").read_text())


def load_inputs(name):
    tender = DATA / "tenders" / load_truth(name)["tender"]
    folder = DATA / "cases" / name
    return (
        parse_spec((tender / "rev_b.md").read_text()),
        parse_spec((tender / "rev_a.md").read_text()),
        parse_quote((folder / "quote.csv").read_text(), (folder / "notes.txt").read_text()),
    )
