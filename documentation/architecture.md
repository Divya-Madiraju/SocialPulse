# SocialPulse Architecture

## System Overview

SocialPulse follows a modular, layered enterprise architecture separating data ingestion, NLP/ML intelligence, analytics, reporting, REST API delivery, and the React TypeScript frontend.

```
DATA SOURCE (CSV / JSON / Manual / RSS / News / Authorized Reddit & YouTube APIs)
        │
        ▼
  data_engine/connectors   ──► Rate limiting, retries, normalized CollectedRecord DTO
        │
        ▼
  data_engine/validation   ──► Schema check, SHA-256 deduplication, quality scoring
        │
        ▼
  raw_content (immutable)  ──► Original text + source attribution + synthetic flag
        │
        ▼
  data_engine/preprocessing ─► HTML strip, NFKC, URLs/mentions/hashtags/emojis, lang, spam
        │
        ▼
  processed_content + lineage
        │
        ├──► nlp_engine/sentiment (Lexicon, TF-IDF LR / NB / SVM, Aspect-based)
        ├──► nlp_engine/emotion (10-emotion classifier)
        ├──► nlp_engine/keyword_extraction & hashtags
        ├──► nlp_engine/entity_recognition (ORG, BRAND, LOC, PRODUCT, EVENT, INSTITUTION)
        ├──► nlp_engine/topic_modeling (NMF, LDA, K-Means, DBSCAN)
        └──► nlp_engine/summarization (traceable extractive digests)
        │
        ▼
  intelligence/ & analytics/
        ├──► Trend Detection (popularity vs growth, z-scores, evolution)
        ├──► Trend Forecasting & Viral Content Scoring
        ├──► Anomaly Detection (Z-score + Isolation Forest)
        ├──► Spam & Explainable Toxicity Review
        ├──► Brand Monitoring, Competitor Share of Voice & Campaigns
        └──► Audience Interests (aggregate only), Engagement (null != 0) & Custom KPIs
        │
        ▼
  reporting/ (PDF, XLSX, CSV, JSON) + FastAPI (/api/v1) + React BI Frontend
```

## Multi-Tenant Isolation

Every domain table inherits `TenantMixin` (`organization_id` foreign key with cascade delete). Every FastAPI route enforces `require_org_id` and `require_permission(...)` RBAC checks derived from the verified JWT access token and live DB user role permissions.

## Database & Caching

- **Production / Docker / CI**: PostgreSQL 16 + Redis 7 via SQLAlchemy 2.x and Alembic migrations (`0001_identity` through `0007_reports`).
- **Local Zero-Setup Development & Tests**: SQLite with foreign key enforcement enabled via pragma and automatic in-memory TTL cache fallback when Redis is unavailable.
