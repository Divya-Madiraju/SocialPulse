# SocialPulse User Guide

## Workspaces

1. **Executive Dashboard (`/`)** — Review workspace KPIs, sentiment distribution/timeline, source breakdown, and top trending/emerging terms. Displays a prominent amber **Sample Data Notice** whenever synthetic records are present.
2. **Data Sources (`/sources`)** — Upload CSV, JSON, or TXT public datasets (up to 25 MB), import manual text entries, monitor collection jobs, and check data quality scores.
3. **Data Explorer (`/explorer`)** — Search and filter records by keyword, sentiment, source type, and hashtag. Click **Details** to compare original text vs cleaned NLP text and view engagement metrics (`null` indicates the source omitted that metric).
4. **Sentiment & Emotion (`/sentiment`)** — Inspect sentiment timelines, 10-emotion distributions, source stacks, and aspect-based sentiment (`pricing`, `support`, `performance`, `usability`, `quality`, `privacy_security`, `sustainability`).
5. **Trend Intelligence (`/trends`)** — Toggle between `trends`, `emerging`, `popular`, and `spiking` views. Trigger **NMF** or **LDA** topic modeling, review topic coherence, and inspect high-velocity viral signals.
6. **Keywords & Entities (`/keywords`)** — Analyze TF-IDF keywords, hashtag leaderboards with growth rates, and extracted named entities filterable by type (`BRAND`, `ORG`, `PRODUCT`, `LOC`, `EVENT`, `INSTITUTION`).
7. **Brand & Competitors (`/brands`)** — Register brands and competitors, compare Share of Voice, evaluate alert rules, and inspect reputation notifications.
8. **Campaigns (`/campaigns`)** — Track campaign mentions, sentiment shift, hashtag share, growth rate, and optional cost per mention.
9. **Audience & KPIs (`/audience`)** — Explore privacy-safe aggregate audience interest themes, engagement metrics, and create custom formula KPIs.
10. **NLP & ML Workspace (`/ml`)** — Run the live single-text NLP sandbox, train & benchmark sentiment models, inspect Z-score/Isolation Forest anomalies, view trend forecasts, and generate traceable discussion summaries.
11. **Reports & Exports (`/reports`)** — Build reproducible executive/sentiment/trend/brand/campaign reports and download directly in **PDF**, **Excel (XLSX)**, **CSV**, or **JSON**.
12. **Administration (`/admin`)** — View organization configuration, retention policy window, workspace users, RBAC roles, system health, and audit logs.
