# Changelog

All notable changes to **SocialPulse** follow phased milestone releases merged via pull requests into `main`.

## [0.1.0] - 2026-12-24

### Added
- **Foundation (Phase 1, PRs #1–#12)**: Modular repository structure, Pydantic Settings v2, structured JSON/text logging, SQLAlchemy 2.x multi-tenant engine (PostgreSQL + SQLite), Alembic migrations, bcrypt hashing, JWT access/refresh token rotation, RFC 6238 TOTP MFA, Fernet credential encryption, 6-role RBAC, immutable audit logs, Docker/Nginx/Compose stack, GitHub Actions CI with live Postgres & Redis services, and auth test suite.
- **Data Engineering (Phase 2, PRs #13–#24)**: Connector framework with rate limiting & retries, CSV/JSON/manual/RSS/Atom/news connectors, authorized Reddit/YouTube connectors, SHA-256 deduplication, quality scoring, HTML/Unicode/URL/mention/hashtag/emoji cleaner, tokenization/lemmatization/language/spam pre-filter, clearly labeled synthetic & evaluation datasets, ETL orchestrator with lineage, upload/explorer/retention APIs.
- **NLP Engine (Phase 3, PRs #25–#36)**: Lexicon sentiment with negation/intensifiers/sentence scoring, TF-IDF Logistic Regression / Naive Bayes / calibrated Linear SVM, aspect-based sentiment, model comparator, 10-emotion detector, TF-IDF keyword extraction, hashtag growth & co-occurrence analytics, context-aware NER with privacy guardrails, traceable extractive discussion summarizer.
- **Trend Intelligence (Phase 4, PRs #37–#46)**: NMF/LDA topic modeling with coherence proxy & analyst renaming, K-Means/DBSCAN clustering, topic evolution tracker, composite trend scorer separating popularity vs growth, z-score emerging/spiking detector, hashtag intelligence, statistical viral content detector.
- **Brand & Campaign Analytics (Phase 5, PRs #47–#56)**: Brand monitoring & reputation score, competitor Share of Voice, null-aware engagement analytics, marketing campaigns with cost per mention, privacy-safe aggregate audience interests, automated keyword/crisis/negative-spike alert rules.
- **Advanced AI/ML & Safety (Phase 6, PRs #57–#65)**: ML model registry & evaluation history, trend forecasting, Z-score & Isolation Forest anomaly detection, spam pattern scoring, explainable toxicity cues, non-blocking background job runner with retries.
- **BI & Reporting (Phase 7, PRs #66–#74)**: Executive BI dashboard aggregator, custom KPI builder, ReportLab PDF, openpyxl Excel, CSV, and JSON report exporters, data quality monitor, Redis TTL cache w/ memory fallback, idempotent synthetic demo seeder.
- **React Enterprise Frontend (Phase 8, PRs #75–#92)**: React 18 + TypeScript + Vite + Tailwind + TanStack Query + Recharts + Lucide SaaS across 12 workspaces with Vitest unit tests and Playwright E2E spec.
- **Documentation & Tooling (Phase 9–10, PRs #93–#106)**: Optional Airflow DAG, benchmark utility, first-party LOC counter, architecture/API/ML/deployment/user/security documentation, full integration test, and transparent verification report.
