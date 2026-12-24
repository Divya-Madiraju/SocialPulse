"""Tests for sentiment models, emotion detection, keywords, hashtags, NER, summarization, and NLP APIs."""

import csv
from pathlib import Path

from fastapi.testclient import TestClient

from backend.tests.conftest import auth_headers, register_and_login
from nlp_engine.emotion.classifier import EmotionAnalyzer
from nlp_engine.entity_recognition.ner import extract_entities
from nlp_engine.keyword_extraction.extractor import extract_keywords_corpus
from nlp_engine.keyword_extraction.hashtags import build_hashtag_analytics
from nlp_engine.sentiment.aspect import AspectSentimentAnalyzer
from nlp_engine.sentiment.comparator import compare_sentiment_models
from nlp_engine.sentiment.lexicon import LexiconSentimentAnalyzer
from nlp_engine.summarization.summarizer import summarize_discussions


def test_lexicon_sentiment_negation_and_sentences() -> None:
    engine = LexiconSentimentAnalyzer()
    pos = engine.predict("Loved the fast dashboard! Support was super helpful.")
    assert pos.label == "positive"
    assert pos.score > 0.2
    assert len(pos.sentence_scores) == 2

    neg = engine.predict("Terrible outage and awful broken exports.")
    assert neg.label == "negative"
    assert neg.score < -0.2

    negated = engine.predict("The update was not good at all.")
    assert negated.score < 0.1


def test_aspect_sentiment_and_ml_model_comparison(tmp_path: Path) -> None:
    aspects = AspectSentimentAnalyzer().analyze(
        "The dashboard charts look clean, though pricing is overpriced and support is slow.",
        target_terms=["NovaCloud"],
    )
    names = {a.aspect for a in aspects}
    assert "usability" in names
    assert "pricing" in names
    assert "support" in names

    comp = compare_sentiment_models("datasets/sentiment_eval.csv", artifacts_dir=tmp_path)
    assert comp["sample_count"] == 60
    model_names = {m["model_name"] for m in comp["models"]}
    assert {"lexicon_v1", "logistic_regression", "naive_bayes", "svm"}.issubset(model_names)
    for m in comp["models"]:
        assert 0.0 <= m["accuracy"] <= 1.0
        assert len(m["confusion_matrix"]) == 3


def test_emotion_detection_on_eval_dataset() -> None:
    analyzer = EmotionAnalyzer()
    correct = 0
    total = 0
    with Path("datasets/emotion_eval.csv").open("r", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            pred = analyzer.predict(row["text"])
            assert len(pred.scores) == 10
            if pred.primary_emotion == row["emotion"]:
                correct += 1
            total += 1
    assert total == 30
    assert correct / total >= 0.7


def test_keywords_hashtags_ner_and_summary() -> None:
    docs = [
        "NovaCloud launched #WinterPulse26 in Europe with strong analytics performance.",
        "Excited about #WinterPulse26 and #Analytics from NovaCloud in North America.",
    ]
    kws = extract_keywords_corpus(docs, top_k=5)
    assert len(kws) >= 3

    ht = build_hashtag_analytics(
        [
            {"hashtags": ["winterpulse26", "analytics"], "sentiment": "positive", "sentiment_score": 0.6, "published_at": "2026-12-10"},
            {"hashtags": ["winterpulse26", "novacloud"], "sentiment": "positive", "sentiment_score": 0.5, "published_at": "2026-12-15"},
        ]
    )
    assert ht["total_unique_hashtags"] == 3
    assert ht["network_edges"]

    ents = extract_entities("NovaCloud and European Commission met in Europe before Black Friday for AeroPhone X.")
    ent_types = {(e.text, e.entity_type) for e in ents}
    assert ("NovaCloud", "BRAND") in ent_types
    assert ("Europe", "LOC") in ent_types

    digest = summarize_discussions(
        [
            {"id": "r1", "text": "Great reliable platform with fast exports", "sentiment": "positive", "score": 0.8},
            {"id": "r2", "text": "Frustrating slow billing tickets", "sentiment": "negative", "score": -0.7},
        ]
    )
    assert set(digest["source_record_ids"]) == {"r1", "r2"}


def test_nlp_batch_and_query_endpoints(client: TestClient) -> None:
    auth = register_and_login(client, email="nlp@socialpulse.io")
    headers = auth_headers(auth)

    sample = Path("datasets/synthetic_social_posts.csv").read_bytes()
    client.post(
        "/api/v1/imports/upload",
        headers=headers,
        files={"file": ("synthetic_social_posts.csv", sample, "text/csv")},
        data={"source_name": "NLP Synthetic Feed", "is_synthetic": "true"},
    )

    batch = client.post("/api/v1/nlp/run-batch", headers=headers, json={"target_terms": ["NovaCloud"]})
    assert batch.status_code == 200
    assert batch.json()["processed_count"] == 25

    sent = client.get("/api/v1/sentiment/overview", headers=headers)
    assert sent.status_code == 200
    assert sent.json()["total_analyzed"] == 25

    emo = client.get("/api/v1/emotions/overview", headers=headers)
    assert emo.status_code == 200
    assert emo.json()["total_analyzed"] == 25

    kws = client.get("/api/v1/keywords", headers=headers)
    assert kws.status_code == 200
    assert len(kws.json()["keywords"]) > 0

    tags = client.get("/api/v1/hashtags", headers=headers)
    assert tags.status_code == 200
    assert tags.json()["total_unique_hashtags"] > 0

    ents = client.get("/api/v1/entities", headers=headers)
    assert ents.status_code == 200
    assert len(ents.json()["entities"]) > 0

    summary = client.post("/api/v1/summaries/generate", headers=headers)
    assert summary.status_code == 200
    assert summary.json()["record_count"] == 25
    assert len(summary.json()["source_record_ids"]) > 0
