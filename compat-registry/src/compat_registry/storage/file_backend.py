"""Phase 2 MVP storage: one JSON file per submission under
data/results/<model_name>/<timestamp>-<uuid>.json.

In the earliest MVP these files are written by validated GitHub PRs (see
.github/workflows/validate-submission.yml) and this class just reads them
back. Once the live POST /submissions endpoint is enabled (Phase 3), this
class also handles direct writes -- same file layout either way.

This backend is intentionally simple: no indexing, no caching. It reads the
whole result set on every aggregate query. That's fine at MVP data volumes and
is the entire point of deferring a real database until it's justified.
"""

from __future__ import annotations

import json
import logging
import uuid
from collections.abc import Iterable
from pathlib import Path

from compat_registry.schemas.submission import SubmissionIn, SubmissionRecord

logger = logging.getLogger(__name__)


def _safe_dirname(model_name: str) -> str:
    return model_name.replace("/", "_").replace(":", "_")


class FileStorageBackend:
    def __init__(self, data_dir: Path):
        self.results_dir = data_dir / "results"
        self.results_dir.mkdir(parents=True, exist_ok=True)

    async def put(self, submission: SubmissionIn) -> SubmissionRecord:
        record_id = str(uuid.uuid4())
        record = SubmissionRecord(id=record_id, **submission.model_dump())

        model_dir = self.results_dir / _safe_dirname(submission.model_name)
        model_dir.mkdir(parents=True, exist_ok=True)

        file_path = model_dir / f"{submission.timestamp:%Y-%m-%d}-{record_id}.json"
        file_path.write_text(record.model_dump_json(indent=2))
        return record

    def _read_records(self, paths: Iterable[Path]) -> list[SubmissionRecord]:
        records = []
        for file_path in paths:
            relative_path = file_path.relative_to(self.results_dir).as_posix()
            try:
                data = json.loads(file_path.read_text())
                # PR submissions have no id. Use the relative path so equal
                # filenames in different model directories remain distinct.
                if isinstance(data, dict):
                    data.setdefault("id", f"file:{relative_path}")
                records.append(SubmissionRecord.model_validate(data))
            except ValueError:
                logger.warning("Skipping malformed submission file: %s", relative_path)
        return records

    async def all(self) -> list[SubmissionRecord]:
        return self._read_records(self.results_dir.glob("*/*.json"))

    async def for_model(self, model_name: str) -> list[SubmissionRecord]:
        model_dir = self.results_dir / _safe_dirname(model_name)
        if not model_dir.exists():
            return []
        return self._read_records(model_dir.glob("*.json"))
