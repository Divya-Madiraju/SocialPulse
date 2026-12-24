"""Tests for data connectors, validation, preprocessing, language detection, uploads, and retention."""

from pathlib import Path

from fastapi.testclient import TestClient

from backend.tests.conftest import auth_headers, register_and_login
from data_engine.connectors.feed_connectors import RssFeedConnector
from data_engine.connectors.file_connectors import CsvDatasetConnector, JsonDatasetConnector
from data_engine.connectors.social_connectors import RedditPublicConnector, YouTubePublicConnector
from data_engine.preprocessing.cleaner import clean_social_text
from data_engine.preprocessing.nlp_prep import detect_language, is_spam_candidate, preprocess_text
from data_engine.validation.validator import RecordValidator


def test_text_cleaning_and_metadata_extraction() -> None:
    raw = "<b>Great launch!</b> Check https://example.com #AI #Analytics @NovaCloud 🚀"
    result = clean_social_text(raw)
    assert "<b>" not in result.cleaned_text
    assert "https://example.com" not in result.cleaned_text
    assert result.hashtags == ["ai", "analytics"]
    assert result.mentions == ["novacloud"]
    assert result.urls == ["https://example.com"]
    assert len(result.emojis) >= 1


def test_preprocessing_language_and_spam_prefilter() -> None:
    en = preprocess_text("The analytics platform is fast and accurate for research teams.")
    assert en.language == "en"
    assert en.language_confidence >= 0.5
    assert "analytic" in en.tokens or "analytics" in en.tokens

    es_lang, _ = detect_language("El análisis de datos para las empresas con una plataforma muy buena")
    assert es_lang == "es"

    assert is_spam_candidate("BUY NOW! 100% free crypto giveaway click here guaranteed profit")
    assert not is_spam_candidate("Reliable uptime throughout our quarterly launch.")


def test_csv_json_rss_and_social_connectors() -> None:
    csv_text = "text,category,likes,comments\nHello #World,Tech,10,\nSecond post,SaaS,,5\n"
    csv_conn = CsvDatasetConnector(csv_text, is_synthetic=True)
    ok, _ = csv_conn.validate_config()
    assert ok
    rows = csv_conn.collect()
    assert len(rows) == 2
    assert rows[0].engagement["likes"] == 10
    assert rows[0].engagement["comments"] is None  # missing != 0
    assert rows[0].is_synthetic is True

    json_conn = JsonDatasetConnector('[{"text":"Sample JSON post #Pulse","likes":4}]')
    assert json_conn.validate_config()[0] is True
    assert len(json_conn.collect()) == 1

    rss_xml = """<rss version="2.0"><channel><item>
        <title>Cloud Launch</title>
        <description>Enterprise release notes published.</description>
        <link>https://news.example.com/1</link>
        <pubDate>Mon, 14 Dec 2026 10:00:00 GMT</pubDate>
    </item></channel></rss>"""
    rss_rows = RssFeedConnector("https://news.example.com/rss", xml_payload=rss_xml).collect()
    assert len(rss_rows) == 1
    assert rss_rows[0].title == "Cloud Launch"

    # Social connectors require authorized credentials
    assert RedditPublicConnector(subreddit="technology").validate_config()[0] is False
    assert YouTubePublicConnector(video_id="abc123").validate_config()[0] is False


def test_duplicate_and_invalid_record_filtering() -> None:
    csv_conn = CsvDatasetConnector(
        "text\nValid unique post one\nvalid unique post one\n   \n!\nAnother valid post\n"
    )
    records = csv_conn.collect()
    outcome = RecordValidator().validate_batch(records)
    assert outcome.summary["accepted"] == 2
    assert outcome.summary["duplicates"] == 1
    assert outcome.summary["rejected"] == 1


def test_csv_upload_explorer_dedup_and_retention_api(client: TestClient) -> None:
    auth = register_and_login(client, email="data@socialpulse.io")
    headers = auth_headers(auth)

    sample_csv = Path("datasets/synthetic_social_posts.csv").read_bytes()
    upload = client.post(
        "/api/v1/imports/upload",
        headers=headers,
        files={"file": ("synthetic_social_posts.csv", sample_csv, "text/csv")},
        data={"source_name": "Synthetic Sample Feed", "is_synthetic": "true"},
    )
    assert upload.status_code == 200, upload.text
    body = upload.json()
    assert body["accepted"] == 25
    assert body["status"] == "completed"

    # Re-uploading exact same file detects 25 duplicates
    dup_upload = client.post(
        "/api/v1/imports/upload",
        headers=headers,
        files={"file": ("synthetic_social_posts.csv", sample_csv, "text/csv")},
        data={"source_name": "Synthetic Sample Feed", "is_synthetic": "true"},
    )
    assert dup_upload.status_code == 200
    assert dup_upload.json()["accepted"] == 0
    assert dup_upload.json()["duplicates"] == 25

    # Reject unsupported file extension
    bad_file = client.post(
        "/api/v1/imports/upload",
        headers=headers,
        files={"file": ("malware.exe", b"mz", "application/octet-stream")},
    )
    assert bad_file.status_code == 422

    # Explorer search + hashtag filter
    explore = client.get("/api/v1/content?hashtag=WinterPulse26", headers=headers)
    assert explore.status_code == 200
    assert explore.json()["total"] >= 3
    assert all(item["is_synthetic"] is True for item in explore.json()["items"])

    # Manual import
    manual = client.post(
        "/api/v1/imports/manual",
        headers=headers,
        json={"texts": ["Fresh manual observation about #Analytics"]},
    )
    assert manual.status_code == 200
    assert manual.json()["accepted"] == 1

    # Retention policy creation
    pol = client.post(
        "/api/v1/retention/policies",
        headers=headers,
        json={"retain_days": 180, "anonymize_authors": True},
    )
    assert pol.status_code == 201
