import json

import pytest

from compat_registry.config import settings
from compat_registry.schemas.submission import SubmissionRecord
from tests.conftest import SAMPLE_SUBMISSION


@pytest.mark.asyncio
async def test_submit_creates_record(client):
    async with client as c:
        resp = await c.post("/submissions", json=SAMPLE_SUBMISSION)
    assert resp.status_code == 201
    body = resp.json()
    assert body["model_name"] == "qwen2.5-coder:7b"
    assert "id" in body


@pytest.mark.asyncio
async def test_submit_rejects_missing_required_field(client):
    bad = dict(SAMPLE_SUBMISSION)
    del bad["ollama_version"]
    async with client as c:
        resp = await c.post("/submissions", json=bad)
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_submitted_record_appears_in_model_list(client):
    async with client as c:
        await c.post("/submissions", json=SAMPLE_SUBMISSION)
        resp = await c.get("/models")
    assert resp.status_code == 200
    names = [m["model_name"] for m in resp.json()]
    assert "qwen2.5-coder:7b" in names


@pytest.mark.asyncio
async def test_unknown_model_returns_404(client):
    async with client as c:
        resp = await c.get("/models/does-not-exist")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_health_and_version(client):
    async with client as c:
        health = await c.get("/health")
        version = await c.get("/version")
    assert health.status_code == 200
    assert version.status_code == 200
    assert "current_suite_version" in version.json()


@pytest.mark.asyncio
async def test_timestamps_with_and_without_timezone_can_be_mixed(client):
    async with client as c:
        for timestamp in ("2026-08-01T10:00:00", "2026-08-01T09:00:00Z"):
            resp = await c.post("/submissions", json={**SAMPLE_SUBMISSION, "timestamp": timestamp})
            assert resp.status_code == 201
        resp = await c.get(f"/models/{SAMPLE_SUBMISSION['model_name']}")
    assert resp.status_code == 200
    assert resp.json()["last_seen"] == "2026-08-01T10:00:00Z"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "case_results",
    [{f"case_{i}": "error" for i in range(51)}, {"x" * 101: "error"}],
)
async def test_oversized_case_results_are_rejected_but_stay_readable(client, case_results):
    body = {**SAMPLE_SUBMISSION, "case_results": case_results}
    async with client as c:
        resp = await c.post("/submissions", json=body)
    assert resp.status_code == 422
    assert SubmissionRecord(id="stored-before-limit", **body).case_results


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("trusted", "header", "expected"),
    [
        (False, "10.0.0.{i}", 429),  # header ignored: changing it doesn't help
        (True, "10.0.0.{i}, 1.2.3.4", 429),  # only the proxy's own entry counts
        (True, "10.0.0.{i}", 201),  # different real clients are limited separately
    ],
)
async def test_rate_limit_client_ip(client, monkeypatch, trusted, header, expected):
    monkeypatch.setattr(settings, "trust_forwarded_for", trusted)
    async with client as c:
        for i in range(settings.rate_limit_per_minute + 1):
            resp = await c.post(
                "/submissions",
                json=SAMPLE_SUBMISSION,
                headers={"X-Forwarded-For": header.format(i=i)},
            )
    assert resp.status_code == expected


@pytest.mark.asyncio
async def test_pr_submission_appears_in_model_routes(client, tmp_data_dir):
    model_dir = tmp_data_dir / "results" / "qwen2.5-coder_7b"
    model_dir.mkdir(parents=True)
    (model_dir / "2026-08-01-report.json").write_text(
        json.dumps(SAMPLE_SUBMISSION), encoding="utf-8"
    )
    async with client as c:
        listing = await c.get("/models")
        detail = await c.get(f"/models/{SAMPLE_SUBMISSION['model_name']}")
    assert listing.status_code == 200
    assert [entry["model_name"] for entry in listing.json()] == [SAMPLE_SUBMISSION["model_name"]]
    assert detail.status_code == 200
    assert detail.json()["total_reports"] == 1
