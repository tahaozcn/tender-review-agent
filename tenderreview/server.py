"""HTTP API and demo page. The page shows recorded runs, so opening it costs nothing."""

from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles

from .documents import DocumentError, parse_quote, parse_spec
from .llm import DEFAULT_MODEL, PRICES, NoCredentials, ReviewError, connect
from .review import review

SITE = Path(__file__).resolve().parent.parent / "site"
MAX_BYTES = 200_000

app = FastAPI(title="Tender review agent")


def _read(upload):
    if upload is None:
        return ""
    data = upload.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, f"{upload.filename} is larger than {MAX_BYTES // 1000} kB")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(422, f"{upload.filename} is not UTF-8 text") from None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/review")
def review_quote(
    spec: UploadFile,
    quote: UploadFile,
    previous: UploadFile | None = None,
    notes: UploadFile | None = None,
    model: str = DEFAULT_MODEL,
):
    if model not in PRICES:
        raise HTTPException(422, f"model must be one of {', '.join(PRICES)}")
    try:
        clauses = parse_spec(_read(spec))
        before = parse_spec(_read(previous)) if previous else {}
        offer = parse_quote(_read(quote), _read(notes))
    except DocumentError as e:
        raise HTTPException(422, str(e)) from e
    try:
        return review(clauses, before, offer, client=connect(), model=model)
    except NoCredentials as e:
        raise HTTPException(503, str(e)) from e
    except ReviewError as e:
        raise HTTPException(502, str(e)) from e


app.mount("/", StaticFiles(directory=SITE, html=True), name="site")
