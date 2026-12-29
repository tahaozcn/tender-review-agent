from fastapi.testclient import TestClient

from tenderreview.server import MAX_BYTES, app

client = TestClient(app)
SPEC = ("spec.md", "1.1 Supply a pump.")
QUOTE = ("quote.csv", "item,description,qty,unit,unit_price,total\n1,Pump,1,pc,5,5\n")


def test_health_and_page():
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/").status_code == 200


def test_unreadable_input_is_a_422_with_the_reason():
    answer = client.post("/api/review", files={"spec": ("spec.md", "hello"), "quote": QUOTE})
    assert answer.status_code == 422 and "numbered clauses" in answer.json()["detail"]
    answer = client.post("/api/review", files={"spec": SPEC, "quote": ("q.csv", b"\xff\xfe\x00")})
    assert answer.status_code == 422 and "UTF-8" in answer.json()["detail"]


def test_large_files_and_unknown_models_are_refused():
    big = ("spec.md", "x" * (MAX_BYTES + 1))
    assert client.post("/api/review", files={"spec": big, "quote": QUOTE}).status_code == 413
    assert client.post("/api/review?model=other", files={"spec": SPEC, "quote": QUOTE}).status_code == 422


def test_missing_credentials_are_a_503_not_a_crash(monkeypatch):
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        monkeypatch.delenv(name, raising=False)
    # Build the client without the sign-in that may exist on a developer's machine.
    monkeypatch.setenv("ANTHROPIC_CONFIG_DIR", "/nonexistent")
    answer = client.post("/api/review", files={"spec": SPEC, "quote": QUOTE})
    assert answer.status_code == 503 and "credentials" in answer.json()["detail"]
