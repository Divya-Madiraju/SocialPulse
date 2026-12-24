"""End-to-end ETL pipeline: collect -> validate -> raw store -> preprocess -> lineage."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.data_ingestion import (
    CollectionJob,
    ContentMetadata,
    DataSource,
    ProcessedContent,
    RawContent,
)
from data_engine.connectors.base import CollectedRecord
from data_engine.preprocessing.nlp_prep import preprocess_text
from data_engine.validation.validator import RecordValidator, score_record_quality

PIPELINE_VERSION = "1.0.0"


@dataclass(slots=True)
class PipelineResult:
    job_id: str
    status: str
    received: int = 0
    accepted: int = 0
    duplicates: int = 0
    rejected: int = 0
    raw_content_ids: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


class IngestionPipeline:
    """Processes normalized records into tenant-isolated raw and processed storage."""

    def __init__(self, db: Session, *, batch_size: int = 500) -> None:
        self.db = db
        self.batch_size = batch_size

    def _existing_hashes(self, organization_id: str) -> set[str]:
        stmt = select(RawContent.content_hash).where(
            RawContent.organization_id == organization_id,
            RawContent.is_deleted.is_(False),
        )
        return set(self.db.scalars(stmt).all())

    def ingest_records(
        self,
        *,
        organization_id: str,
        source: DataSource,
        records: list[CollectedRecord],
        job_type: str = "dataset_import",
        force_synthetic: bool = False,
        existing_job: CollectionJob | None = None,
    ) -> PipelineResult:
        """Run validation, deduplication, raw storage, preprocessing, and lineage tracking."""
        now = datetime.now(UTC)
        job = existing_job or CollectionJob(
            organization_id=organization_id,
            source_id=source.id,
            job_type=job_type,
            status="running",
            started_at=now,
            logs_json=[],
        )
        if existing_job is None:
            self.db.add(job)
            self.db.flush()
        else:
            job.status = "running"
            job.started_at = now

        logs: list[dict[str, Any]] = list(job.logs_json or [])
        logs.append({"ts": now.isoformat(), "stage": "start", "received": len(records)})

        validator = RecordValidator(existing_hashes=self._existing_hashes(organization_id))
        outcome = validator.validate_batch(records)

        raw_ids: list[str] = []
        errors: list[str] = []
        for idx, record in enumerate(outcome.valid_records):
            digest = outcome.hashes_by_index[idx]
            try:
                is_synth = force_synthetic or source.is_synthetic or record.is_synthetic
                metadata_payload = dict(record.metadata or {})
                metadata_payload["engagement"] = record.engagement
                raw = RawContent(
                    organization_id=organization_id,
                    source_id=source.id,
                    job_id=job.id,
                    external_id=record.external_id,
                    source_type=record.source_type or source.source_type,
                    source_url=record.source_url,
                    author_label=record.author_label,
                    title=record.title,
                    original_text=record.text,
                    content_hash=digest,
                    region=record.region,
                    category=record.category,
                    is_synthetic=is_synth,
                    published_at=record.published_at,
                    collected_at=datetime.now(UTC),
                    metadata_json=metadata_payload,
                )
                self.db.add(raw)
                self.db.flush()

                prep = preprocess_text(record.text)
                quality = score_record_quality(
                    prep.cleaned.cleaned_text,
                    has_source_url=bool(record.source_url),
                    has_category=bool(record.category),
                    is_spam_candidate=prep.is_spam_candidate,
                )
                processed = ProcessedContent(
                    organization_id=organization_id,
                    raw_content_id=raw.id,
                    cleaned_text=prep.cleaned.cleaned_text,
                    normalized_text=prep.cleaned.normalized_text,
                    tokens_json=prep.tokens,
                    hashtags_json=prep.cleaned.hashtags,
                    mentions_json=prep.cleaned.mentions,
                    emojis_json=prep.cleaned.emojis,
                    urls_json=prep.cleaned.urls,
                    language=prep.language,
                    language_confidence=prep.language_confidence,
                    word_count=prep.word_count,
                    is_duplicate=False,
                    is_spam_candidate=prep.is_spam_candidate,
                    quality_score=quality,
                )
                self.db.add(processed)

                meta = ContentMetadata(
                    organization_id=organization_id,
                    raw_content_id=raw.id,
                    platform_name=record.source_type or source.source_type,
                    channel_or_forum=record.category,
                    attribution_text=source.attribution_note
                    or ("Synthetic sample dataset (not live data)" if is_synth else f"Source: {source.name}"),
                    pipeline_version=PIPELINE_VERSION,
                    lineage_json={
                        "job_id": job.id,
                        "source_id": source.id,
                        "is_synthetic": is_synth,
                        "stages": ["collected", "validated", "deduplicated", "preprocessed"],
                    },
                )
                self.db.add(meta)
                raw_ids.append(raw.id)
            except Exception as exc:
                errors.append(f"Record {idx}: {exc}")

        summary = outcome.summary
        job.records_received = summary["received"]
        job.records_accepted = len(raw_ids)
        job.records_duplicates = summary["duplicates"]
        job.records_rejected = summary["rejected"] + len(errors)
        job.completed_at = datetime.now(UTC)
        if errors and raw_ids:
            job.status = "partial"
            job.error_message = "; ".join(errors[:5])
        elif errors and not raw_ids:
            job.status = "failed"
            job.error_message = "; ".join(errors[:5])
        else:
            job.status = "completed"

        logs.append(
            {
                "ts": job.completed_at.isoformat(),
                "stage": "complete",
                "status": job.status,
                "accepted": job.records_accepted,
                "duplicates": job.records_duplicates,
                "rejected": job.records_rejected,
            }
        )
        job.logs_json = logs
        source.last_collected_at = job.completed_at
        self.db.commit()

        return PipelineResult(
            job_id=job.id,
            status=job.status,
            received=job.records_received,
            accepted=job.records_accepted,
            duplicates=job.records_duplicates,
            rejected=job.records_rejected,
            raw_content_ids=raw_ids,
            errors=errors,
        )
