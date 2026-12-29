FROM python:3.13-slim

WORKDIR /app
COPY pyproject.toml ./
COPY tenderreview ./tenderreview
RUN pip install --no-cache-dir -e .
COPY data ./data
COPY site ./site

RUN useradd --create-home app
USER app

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"]
CMD ["uvicorn", "tenderreview.server:app", "--host", "0.0.0.0", "--port", "8000"]
