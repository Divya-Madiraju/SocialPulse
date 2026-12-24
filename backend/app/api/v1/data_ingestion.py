"""Data source, dataset upload, job tracking, content explorer, and retention endpoints."""

import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from backend.app.api.deps import require_org_id, require_permission
from backend.app.core.config import get_settings
from backend.app.core.database import get_db
from backend.app.core.exceptions import ConflictError, NotFoundError, ValidationError
from backend.app.core.security import encrypt_secret
from backend.app.models.data_ingestion import (
    CollectionJob,
    ConnectorConfig,
    DataRetentionPolicy,
    DataSource,
    ImportHistory,
    ProcessedContent,
    RawContent,
)
from backend.app.models.identity import User
from backend.app.repositories.identity import IdentityRepository
from backend.app.schemas.data_ingestion import (
    CollectionJobOut,
    ContentItemOut,
    DataSourceCreate,
    DataSourceOut,
    DataSourceUpdate,
    ImportHistoryOut,
    ManualImportRequest,
    RetentionPolicyCreate,
    RetentionPolicyOut,
)
from data_engine.connectors.file_connectors import (
    CsvDatasetConnector,
    JsonDatasetConnector,
    ManualTextConnector,
)
from data_engine.pipelines.orchestrator import IngestionPipeline

sources_router = APIRouter(prefix="/sources", tags=["Data Sources"])
imports_router = APIRouter(prefix="/imports", tags=["Dataset Imports"])
jobs_router = APIRouter(prefix="/jobs", tags=["Collection Jobs"])
content_router = APIRouter(prefix="/content", tags=["Data Explorer"])
retention_router = APIRouter(prefix="/retention", tags=["Data Retention"])


def _get_or_create_source(
    db: Session,
    org_id: str,
    *,
    source_id: str | None,
    name: str,
    source_type: str,
    is_synthetic: bool,
) -> DataSource:
    if source_id:
        src = db.scalar(
            select(DataSource).where(DataSource.id == source_id, DataSource.organization_id == org_id)
        )
        if not src:
            raise NotFoundError("Data source not found.")
        return src
    existing = db.scalar(
        select(DataSource).where(DataSource.organization_id == org_id, DataSource.name == name)
    )
    if existing:
        return existing
    src = DataSource(
        organization_id=org_id,
        name=name,
        source_type=source_type,
        is_synthetic=is_synthetic,
        attribution_note="Synthetic sample dataset (not live data)" if is_synthetic else f"Uploaded {source_type.upper()} dataset",
    )
    db.add(src)
    db.flush()
    return src


@sources_router.get("", response_model=list[DataSourceOut])
def list_sources(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("sources:read")),
    db: Session = Depends(get_db),
) -> list[DataSourceOut]:
    items = db.scalars(
        select(DataSource)
        .where(DataSource.organization_id == org_id)
        .order_by(DataSource.created_at.desc())
    ).all()
    return [DataSourceOut.model_validate(s) for s in items]


@sources_router.post("", response_model=DataSourceOut, status_code=201)
def create_source(
    payload: DataSourceCreate,
    org_id: str = Depends(require_org_id),
    current_user: User = Depends(require_permission("sources:write")),
    db: Session = Depends(get_db),
) -> DataSourceOut:
    existing = db.scalar(
        select(DataSource).where(DataSource.organization_id == org_id, DataSource.name == payload.name)
    )
    if existing:
        raise ConflictError(f"Data source '{payload.name}' already exists.")
    src = DataSource(
        organization_id=org_id,
        name=payload.name,
        source_type=payload.source_type.lower(),
        description=payload.description,
        is_synthetic=payload.is_synthetic,
        schedule_cron=payload.schedule_cron,
        rate_limit_per_min=payload.rate_limit_per_min,
        attribution_note=payload.attribution_note,
    )
    db.add(src)
    db.flush()
    encrypted = encrypt_secret(json.dumps(payload.credentials)) if payload.credentials else None
    cfg = ConnectorConfig(
        source_id=src.id,
        endpoint_url=payload.endpoint_url,
        query_params_json=payload.query_params_json,
        encrypted_credentials=encrypted,
    )
    db.add(cfg)
    IdentityRepository(db).record_audit_log(
        action="source.create",
        resource_type="data_source",
        resource_id=src.id,
        organization_id=org_id,
        actor_user_id=current_user.id,
        details_json={"name": src.name, "source_type": src.source_type},
    )
    db.commit()
    return DataSourceOut.model_validate(src)


@sources_router.patch("/{source_id}", response_model=DataSourceOut)
def update_source(
    source_id: str,
    payload: DataSourceUpdate,
    org_id: str = Depends(require_org_id),
    current_user: User = Depends(require_permission("sources:write")),
    db: Session = Depends(get_db),
) -> DataSourceOut:
    src = db.scalar(
        select(DataSource).where(DataSource.id == source_id, DataSource.organization_id == org_id)
    )
    if not src:
        raise NotFoundError("Data source not found.")
    for field in ("name", "description", "is_active", "schedule_cron", "rate_limit_per_min", "attribution_note"):
        val = getattr(payload, field)
        if val is not None:
            setattr(src, field, val)
    IdentityRepository(db).record_audit_log(
        action="source.update",
        resource_type="data_source",
        resource_id=src.id,
        organization_id=org_id,
        actor_user_id=current_user.id,
    )
    db.commit()
    return DataSourceOut.model_validate(src)


@sources_router.delete("/{source_id}", status_code=204)
def delete_source(
    source_id: str,
    org_id: str = Depends(require_org_id),
    current_user: User = Depends(require_permission("sources:write")),
    db: Session = Depends(get_db),
) -> None:
    src = db.scalar(
        select(DataSource).where(DataSource.id == source_id, DataSource.organization_id == org_id)
    )
    if not src:
        raise NotFoundError("Data source not found.")
    db.delete(src)
    IdentityRepository(db).record_audit_log(
        action="source.delete",
        resource_type="data_source",
        resource_id=source_id,
        organization_id=org_id,
        actor_user_id=current_user.id,
    )
    db.commit()


@imports_router.post("/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    source_id: str | None = Form(default=None),
    source_name: str = Form(default="Uploaded Dataset"),
    is_synthetic: bool = Form(default=False),
    org_id: str = Depends(require_org_id),
    current_user: User = Depends(require_permission("content:write")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Upload and ingest a CSV, JSON, or TXT public dataset with strict size/extension checks."""
    settings = get_settings()
    safe_name = Path(file.filename or "upload.csv").name
    ext = Path(safe_name).suffix.lower()
    if ext not in settings.allowed_upload_extensions:
        raise ValidationError(
            f"Unsupported file extension '{ext}'. Allowed: {settings.allowed_upload_extensions}."
        )
    content = await file.read()
    if len(content) == 0:
        raise ValidationError("Uploaded file is empty.")
    if len(content) > settings.max_upload_size_bytes:
        raise ValidationError("Uploaded file exceeds the maximum allowed size.")

    checksum = hashlib.sha256(content).hexdigest()
    source_type = ext.lstrip(".")
    if source_type == "txt":
        source_type = "manual"
    src = _get_or_create_source(
        db,
        org_id,
        source_id=source_id,
        name=source_name,
        source_type=source_type,
        is_synthetic=is_synthetic,
    )

    if ext == ".csv":
        connector = CsvDatasetConnector(content, is_synthetic=is_synthetic)
    elif ext == ".json":
        connector = JsonDatasetConnector(content, is_synthetic=is_synthetic)
    else:
        lines = [line.strip() for line in content.decode("utf-8", errors="replace").splitlines() if line.strip()]
        connector = ManualTextConnector(lines, is_synthetic=is_synthetic)

    ok, msg = connector.validate_config()
    if not ok:
        raise ValidationError(msg)

    records = connector.collect(limit=10000)
    pipeline = IngestionPipeline(db)
    result = pipeline.ingest_records(
        organization_id=org_id,
        source=src,
        records=records,
        job_type=f"{source_type}_upload",
        force_synthetic=is_synthetic,
    )

    history = ImportHistory(
        organization_id=org_id,
        source_id=src.id,
        job_id=result.job_id,
        uploaded_by_user_id=current_user.id,
        filename=safe_name,
        file_format=source_type,
        file_size_bytes=len(content),
        checksum_sha256=checksum,
        is_synthetic=is_synthetic,
    )
    db.add(history)
    IdentityRepository(db).record_audit_log(
        action="dataset.upload",
        resource_type="import_history",
        resource_id=result.job_id,
        organization_id=org_id,
        actor_user_id=current_user.id,
        details_json={"filename": safe_name, "accepted": result.accepted, "is_synthetic": is_synthetic},
    )
    db.commit()

    return {
        "job_id": result.job_id,
        "source_id": src.id,
        "status": result.status,
        "received": result.received,
        "accepted": result.accepted,
        "duplicates": result.duplicates,
        "rejected": result.rejected,
        "checksum_sha256": checksum,
        "raw_content_ids": result.raw_content_ids,
    }


@imports_router.post("/manual")
def import_manual_texts(
    payload: ManualImportRequest,
    org_id: str = Depends(require_org_id),
    current_user: User = Depends(require_permission("content:write")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Ingest manually submitted public text entries."""
    src = _get_or_create_source(
        db,
        org_id,
        source_id=payload.source_id,
        name=payload.source_name,
        source_type="manual",
        is_synthetic=payload.is_synthetic,
    )
    connector = ManualTextConnector(
        payload.texts, category=payload.category, is_synthetic=payload.is_synthetic
    )
    ok, msg = connector.validate_config()
    if not ok:
        raise ValidationError(msg)
    records = connector.collect(limit=len(payload.texts))
    result = IngestionPipeline(db).ingest_records(
        organization_id=org_id,
        source=src,
        records=records,
        job_type="manual_import",
        force_synthetic=payload.is_synthetic,
    )
    return {
        "job_id": result.job_id,
        "source_id": src.id,
        "status": result.status,
        "received": result.received,
        "accepted": result.accepted,
        "duplicates": result.duplicates,
        "rejected": result.rejected,
        "raw_content_ids": result.raw_content_ids,
    }


@imports_router.get("/history", response_model=list[ImportHistoryOut])
def list_import_history(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("sources:read")),
    db: Session = Depends(get_db),
) -> list[ImportHistoryOut]:
    items = db.scalars(
        select(ImportHistory)
        .where(ImportHistory.organization_id == org_id)
        .order_by(ImportHistory.created_at.desc())
        .limit(100)
    ).all()
    return [ImportHistoryOut.model_validate(i) for i in items]


@jobs_router.get("", response_model=list[CollectionJobOut])
def list_jobs(
    status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("sources:read")),
    db: Session = Depends(get_db),
) -> list[CollectionJobOut]:
    stmt = select(CollectionJob).where(CollectionJob.organization_id == org_id)
    if status:
        stmt = stmt.where(CollectionJob.status == status)
    items = db.scalars(stmt.order_by(CollectionJob.created_at.desc()).limit(limit)).all()
    return [CollectionJobOut.model_validate(j) for j in items]


@jobs_router.get("/{job_id}", response_model=CollectionJobOut)
def get_job(
    job_id: str,
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("sources:read")),
    db: Session = Depends(get_db),
) -> CollectionJobOut:
    job = db.scalar(
        select(CollectionJob).where(CollectionJob.id == job_id, CollectionJob.organization_id == org_id)
    )
    if not job:
        raise NotFoundError("Collection job not found.")
    return CollectionJobOut.model_validate(job)


@content_router.get("")
def explore_content(
    q: str | None = Query(default=None),
    source_type: str | None = Query(default=None),
    category: str | None = Query(default=None),
    language: str | None = Query(default=None),
    sentiment: str | None = Query(default=None),
    hashtag: str | None = Query(default=None),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    is_synthetic: bool | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("content:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Search, filter, and paginate collected public content with original & processed views."""
    conditions: list[Any] = [
        RawContent.organization_id == org_id,
        RawContent.is_deleted.is_(False),
    ]
    if q:
        like_pat = f"%{q}%"
        conditions.append(or_(RawContent.original_text.ilike(like_pat), RawContent.title.ilike(like_pat)))
    if source_type:
        conditions.append(RawContent.source_type == source_type.lower())
    if category:
        conditions.append(RawContent.category.ilike(f"%{category}%"))
    if date_from:
        conditions.append(RawContent.published_at >= date_from)
    if date_to:
        conditions.append(RawContent.published_at <= date_to)
    if is_synthetic is not None:
        conditions.append(RawContent.is_synthetic.is_(is_synthetic))

    stmt = (
        select(RawContent)
        .options(selectinload(RawContent.processed))
        .where(*conditions)
        .order_by(RawContent.published_at.desc())
    )
    if language:
        stmt = stmt.join(ProcessedContent, ProcessedContent.raw_content_id == RawContent.id).where(
            ProcessedContent.language == language.lower()
        )
    all_rows = list(db.scalars(stmt).all())

    # Optional enrichment join for sentiment/emotion when NLP tables are populated
    sentiment_map: dict[str, tuple[str, float]] = {}
    emotion_map: dict[str, str] = {}
    try:
        from backend.app.models.nlp import EmotionResult, SentimentResult

        ids = [r.id for r in all_rows]
        if ids:
            for sr in db.scalars(
                select(SentimentResult).where(
                    SentimentResult.organization_id == org_id,
                    SentimentResult.raw_content_id.in_(ids),
                )
            ).all():
                sentiment_map[sr.raw_content_id] = (sr.label, sr.confidence)
            for er in db.scalars(
                select(EmotionResult).where(
                    EmotionResult.organization_id == org_id,
                    EmotionResult.raw_content_id.in_(ids),
                )
            ).all():
                emotion_map[er.raw_content_id] = er.primary_emotion
    except Exception:
        pass

    filtered: list[RawContent] = []
    for row in all_rows:
        if sentiment and sentiment_map.get(row.id, (None, 0.0))[0] != sentiment.lower():
            continue
        if hashtag:
            tags = row.processed.hashtags_json if row.processed else []
            if hashtag.lstrip("#").lower() not in [t.lower() for t in tags]:
                continue
        filtered.append(row)

    total = len(filtered)
    page = filtered[offset : offset + limit]
    items = [
        ContentItemOut(
            id=r.id,
            source_id=r.source_id,
            source_type=r.source_type,
            source_url=r.source_url,
            title=r.title,
            original_text=r.original_text,
            cleaned_text=r.processed.cleaned_text if r.processed else None,
            normalized_text=r.processed.normalized_text if r.processed else None,
            hashtags=r.processed.hashtags_json if r.processed else [],
            mentions=r.processed.mentions_json if r.processed else [],
            language=r.processed.language if r.processed else None,
            quality_score=r.processed.quality_score if r.processed else None,
            is_spam_candidate=r.processed.is_spam_candidate if r.processed else False,
            is_synthetic=r.is_synthetic,
            category=r.category,
            region=r.region,
            sentiment=sentiment_map.get(r.id, (None, 0.0))[0],
            sentiment_confidence=sentiment_map.get(r.id, (None, 0.0))[1] if r.id in sentiment_map else None,
            emotion=emotion_map.get(r.id),
            engagement=(r.metadata_json or {}).get("engagement", {}),
            published_at=r.published_at,
            collected_at=r.collected_at,
        )
        for r in page
    ]
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@content_router.delete("/{content_id}", status_code=204)
def delete_content_record(
    content_id: str,
    org_id: str = Depends(require_org_id),
    current_user: User = Depends(require_permission("retention:write")),
    db: Session = Depends(get_db),
) -> None:
    """Soft-delete a specific record to honor data deletion requests."""
    rec = db.scalar(
        select(RawContent).where(RawContent.id == content_id, RawContent.organization_id == org_id)
    )
    if not rec:
        raise NotFoundError("Content record not found.")
    rec.is_deleted = True
    rec.deleted_at = datetime.now(UTC)
    IdentityRepository(db).record_audit_log(
        action="content.delete",
        resource_type="raw_content",
        resource_id=content_id,
        organization_id=org_id,
        actor_user_id=current_user.id,
    )
    db.commit()


@retention_router.get("/policies", response_model=list[RetentionPolicyOut])
def list_retention_policies(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("org:read")),
    db: Session = Depends(get_db),
) -> list[RetentionPolicyOut]:
    policies = db.scalars(
        select(DataRetentionPolicy).where(DataRetentionPolicy.organization_id == org_id)
    ).all()
    return [RetentionPolicyOut.model_validate(p) for p in policies]


@retention_router.post("/policies", response_model=RetentionPolicyOut, status_code=201)
def create_retention_policy(
    payload: RetentionPolicyCreate,
    org_id: str = Depends(require_org_id),
    current_user: User = Depends(require_permission("retention:write")),
    db: Session = Depends(get_db),
) -> RetentionPolicyOut:
    policy = DataRetentionPolicy(
        organization_id=org_id,
        source_type=payload.source_type,
        retain_days=payload.retain_days,
        anonymize_authors=payload.anonymize_authors,
        auto_purge_enabled=payload.auto_purge_enabled,
    )
    db.add(policy)
    IdentityRepository(db).record_audit_log(
        action="retention.policy_create",
        resource_type="data_retention_policy",
        organization_id=org_id,
        actor_user_id=current_user.id,
        details_json={"retain_days": payload.retain_days, "source_type": payload.source_type},
    )
    db.commit()
    return RetentionPolicyOut.model_validate(policy)


@retention_router.post("/execute")
def execute_retention_purge(
    retain_days: int = Query(default=365, ge=1, le=3650),
    org_id: str = Depends(require_org_id),
    current_user: User = Depends(require_permission("retention:write")),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    """Soft-delete expired records older than ``retain_days`` and anonymize author labels."""
    cutoff = datetime.now(UTC) - timedelta(days=retain_days)
    expired = list(
        db.scalars(
            select(RawContent).where(
                RawContent.organization_id == org_id,
                RawContent.is_deleted.is_(False),
                RawContent.published_at < cutoff,
            )
        ).all()
    )
    for row in expired:
        row.is_deleted = True
        row.deleted_at = datetime.now(UTC)
        row.author_label = None
    IdentityRepository(db).record_audit_log(
        action="retention.execute",
        resource_type="raw_content",
        organization_id=org_id,
        actor_user_id=current_user.id,
        details_json={"retain_days": retain_days, "purged_count": len(expired)},
    )
    db.commit()
    return {"purged_count": len(expired)}
