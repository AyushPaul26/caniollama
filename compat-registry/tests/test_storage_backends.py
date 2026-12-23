import json
import logging
import os
from datetime import UTC, datetime
from pathlib import Path

import pytest

from compat_registry.schemas.submission import SubmissionIn
from compat_registry.storage.db_backend import PostgresStorageBackend, SQLiteStorageBackend
from compat_registry.storage.file_backend import FileStorageBackend

SAMPLE = SubmissionIn(
    model_name="qwen2.5-coder:7b",
    model_quantization="q4_K_M",
    ollama_version="0.6.2",
    suite_version="1.0.0",
    os="linux",
    case_results={"single_tool_basic": "structured_pass"},
    timestamp=datetime(2026, 8, 1, tzinfo=UTC),
)


@pytest.fixture(params=["file", "db", "postgres"])
def backend(request, tmp_path: Path):
    if request.param == "file":
        return FileStorageBackend(tmp_path)
    if request.param == "postgres":
        url = os.environ.get("TEST_DATABASE_URL")
        if not url:
            pytest.skip("TEST_DATABASE_URL not set")
        b = PostgresStorageBackend(url)
        with b._connect() as conn:
            conn.execute("TRUNCATE submissions")
        return b
    return SQLiteStorageBackend(tmp_path / "registry.sqlite3")


@pytest.mark.asyncio
async def test_put_then_all_roundtrips(backend):
    record = await backend.put(SAMPLE)
    assert record.model_name == "qwen2.5-coder:7b"

    all_records = await backend.all()
    assert len(all_records) == 1
    assert all_records[0].id == record.id


@pytest.mark.asyncio
async def test_for_model_filters_correctly(backend):
    await backend.put(SAMPLE)
    other = SAMPLE.model_copy(update={"model_name": "llama3:8b"})
    await backend.put(other)

    matches = await backend.for_model("qwen2.5-coder:7b")
    assert len(matches) == 1
    assert matches[0].model_name == "qwen2.5-coder:7b"

    empty = await backend.for_model("nonexistent:1b")
    assert empty == []


def _write_pr_submission(backend: FileStorageBackend, submission: SubmissionIn) -> Path:
    model_dir = backend.results_dir / submission.model_name.replace(":", "_").replace("/", "_")
    model_dir.mkdir(parents=True, exist_ok=True)
    path = model_dir / "2026-08-01-report.json"
    # PR submissions follow data/schema.json and deliberately have no record id.
    path.write_text(submission.model_dump_json(), encoding="utf-8")
    return path


@pytest.mark.asyncio
async def test_pr_submissions_are_read_with_stable_ids(tmp_path):
    backend = FileStorageBackend(tmp_path)
    first = _write_pr_submission(backend, SAMPLE)
    other = SAMPLE.model_copy(update={"model_name": "llama3:8b"})
    _write_pr_submission(backend, other)
    before = first.read_bytes()

    records = await backend.all()
    assert len(records) == 2
    by_model = {r.model_name: r for r in records}
    assert by_model[SAMPLE.model_name].id != by_model[other.model_name].id
    assert by_model[SAMPLE.model_name].model_dump(exclude={"id"}) == SAMPLE.model_dump()
    assert await backend.for_model(SAMPLE.model_name) == [by_model[SAMPLE.model_name]]
    assert await backend.for_model(other.model_name) == [by_model[other.model_name]]
    assert {r.id for r in await FileStorageBackend(tmp_path).all()} == {r.id for r in records}
    assert first.read_bytes() == before
    assert "id" not in json.loads(before)


@pytest.mark.asyncio
@pytest.mark.parametrize("query", ["all", "for_model"])
async def test_invalid_files_warn_and_do_not_hide_valid_records(tmp_path, caplog, query):
    backend = FileStorageBackend(tmp_path)
    stored = await backend.put(SAMPLE)
    model_dir = next(backend.results_dir.iterdir())
    (model_dir / "broken.json").write_text("{", encoding="utf-8")
    bad = SAMPLE.model_dump(mode="json")
    bad["id"] = None
    (model_dir / "invalid-id.json").write_text(json.dumps(bad), encoding="utf-8")
    with caplog.at_level(logging.WARNING):
        records = (
            await backend.all() if query == "all" else await backend.for_model(SAMPLE.model_name)
        )
    assert records == [stored]
    assert "broken.json" in caplog.text
    assert "invalid-id.json" in caplog.text
