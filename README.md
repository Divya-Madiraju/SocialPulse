# SocialPulse – Intelligent Social Media Analytics and Trend Intelligence Platform

[![CI](https://github.com/Divya-Madiraju/SocialPulse/actions/workflows/ci.yml/badge.svg)](https://github.com/Divya-Madiraju/SocialPulse/actions/workflows/ci.yml)
![License: MIT](https://img.shields.io/badge/License-MIT-slate.svg)
![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-blue.svg)
![React 18 + TypeScript](https://img.shields.io/badge/React-18%20%2B%20TypeScript-indigo.svg)

SocialPulse is a complete, open-source, enterprise-grade social media analytics, trend intelligence, and sentiment analysis platform built with **FastAPI**, **SQLAlchemy 2.x**, **PostgreSQL**, **Redis**, **scikit-learn**, and **React 18 / TypeScript / Tailwind CSS / Recharts**.

> **Data Ethics & Synthetic Data Notice:** SocialPulse complies with platform terms of service, API rate limits, and privacy-by-design principles. Authorized credentials are required for live Reddit/YouTube connectors. Sample datasets shipped in `datasets/` are explicitly labeled **synthetic** and are never represented as live social media activity.

## Key Capabilities

- **Public Data Ingestion & ETL**: CSV, JSON, manual text, RSS/Atom, public news, and authorized Reddit/YouTube connectors with rate limiting, SHA-256 deduplication, quality scoring, and data lineage.
- **NLP Pipeline**: HTML/Unicode cleaning, URL/mention/hashtag/emoji extraction, language detection, lexicon & ML sentiment (Logistic Regression, Naive Bayes, Linear SVM), aspect-based sentiment, 10-emotion detection, TF-IDF keywords, hashtag co-occurrence, context-aware NER, and traceable extractive summarization.
- **Trend Intelligence & Topic Modeling**: NMF/LDA topic discovery with analyst renaming, K-Means/DBSCAN clustering, topic evolution tracking, composite popularity vs growth scoring, z-score spikes, trend forecasting, and statistical viral content signals.
- **Brand, Competitor & Campaign Intelligence**: Multi-brand monitoring, reputation scoring, competitor Share of Voice, null-aware engagement analytics (`null` ≠ `0`), campaign tracking, privacy-safe aggregate audience interests, and automated crisis/keyword alerts.
- **AI/ML Safety & Operations**: Model registry with cross-validation metrics & confusion matrices, Z-score & Isolation Forest anomaly detection, spam pattern scoring, explainable toxicity review cues, and background task runner.
- **BI Dashboards & Multi-Format Reporting**: 12-workspace React SaaS UI, custom KPI builder, and real **PDF**, **Excel (XLSX)**, **CSV**, and **JSON** report exports.
- **Enterprise Security**: bcrypt password hashing, JWT access + rotated refresh tokens, RFC 6238 TOTP MFA, Fernet credential encryption, 6-role RBAC, tenant isolation, rate limiting, security headers, audit logs, and data retention/erasure.

## Quick Start

### Local Development
```bash
# 1. Backend
python -m venv .venv
.venv\Scripts\activate      # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r backend/requirements.txt email-validator
python scripts/seed_demo.py # Optional: seeds clearly labeled SYNTHETIC demo workspace
uvicorn backend.app.main:app --reload --port 8000

# 2. Frontend (separate terminal)
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` (API docs at `http://localhost:8000/api/docs`).
Optional demo login (after running `seed_demo.py`): `demo@socialpulse.io` / `DemoPassword123!`

### Docker Compose (PostgreSQL 16 + Redis 7 + Nginx)
```bash
cp .env.example .env
docker compose up --build -d
docker compose exec backend alembic -c backend/alembic.ini upgrade head
```

## Documentation

- [Architecture](documentation/architecture.md)
- [REST API Reference](documentation/api-reference.md)
- [NLP & ML Methodology](documentation/ml-methodology.md)
- [Deployment & Operations](documentation/deployment.md)
- [User Guide](documentation/user-guide.md)
- [Security, Privacy & Compliance](documentation/security-and-privacy.md)
- [Final Verification Report](documentation/verification-report.md)
