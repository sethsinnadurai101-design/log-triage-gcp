from fastapi import FastAPI, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, generate_latest
from pydantic import BaseModel, Field

from .triage import triage

app = FastAPI(title="log-triage")

REQUESTS = Counter("triage_requests_total", "Number of /triage requests")
LINES = Counter("triage_lines_total", "Log lines classified", ["category"])


class TriageRequest(BaseModel):
    lines: list[str] = Field(max_length=1000)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/triage")
def run_triage(req: TriageRequest) -> dict:
    REQUESTS.inc()
    by_category = triage(req.lines)
    for category, count in by_category.items():
        LINES.labels(category).inc(count)
    return {"total": sum(by_category.values()), "by_category": by_category}


@app.get("/metrics")
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
