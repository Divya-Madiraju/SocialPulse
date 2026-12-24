"""Benchmark utility measuring preprocessing throughput, sentiment inference, and ML comparison latency."""

import time

from data_engine.preprocessing.nlp_prep import preprocess_text
from intelligence.trend_detection.detector import detect_trends
from nlp_engine.emotion.classifier import EmotionAnalyzer
from nlp_engine.sentiment.comparator import compare_sentiment_models
from nlp_engine.sentiment.lexicon import LexiconSentimentAnalyzer


def main() -> None:
    sample_text = (
        "Loved how fast NovaCloud processed our analytics dashboards today! "
        "Support responded immediately and zero errors occurred. #NovaCloud #Analytics #CloudTech"
    )
    corpus = [sample_text] * 500

    t0 = time.perf_counter()
    for t in corpus:
        preprocess_text(t)
    prep_ms = (time.perf_counter() - t0) * 1000

    sent = LexiconSentimentAnalyzer()
    t0 = time.perf_counter()
    for t in corpus:
        sent.predict(t)
    sent_ms = (time.perf_counter() - t0) * 1000

    emo = EmotionAnalyzer()
    t0 = time.perf_counter()
    for t in corpus:
        emo.predict(t)
    emo_ms = (time.perf_counter() - t0) * 1000

    records = [
        {"text": sample_text, "source_type": "reviews", "published_at": f"2026-12-{(i % 15) + 1:02d}", "hashtags": ["novacloud", "analytics"], "engagement": {"likes": i}}
        for i in range(500)
    ]
    t0 = time.perf_counter()
    detect_trends(records)
    trend_ms = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    comp = compare_sentiment_models()
    ml_ms = (time.perf_counter() - t0) * 1000

    print(f"Preprocessing 500 docs:  {prep_ms:.1f} ms ({500 / (prep_ms / 1000):.0f} docs/sec)")
    print(f"Sentiment 500 docs:      {sent_ms:.1f} ms ({500 / (sent_ms / 1000):.0f} docs/sec)")
    print(f"Emotion 500 docs:        {emo_ms:.1f} ms ({500 / (emo_ms / 1000):.0f} docs/sec)")
    print(f"Trend detection 500 docs:{trend_ms:.1f} ms")
    print(f"ML CV benchmark (4 mdls):{ml_ms:.1f} ms (best: {comp['best_model']})")
    for m in comp["models"]:
        print(f"  - {m['model_name']:20s} acc={m['accuracy']:.4f} prec={m['precision_macro']:.4f} rec={m['recall_macro']:.4f} f1={m['f1_macro']:.4f}")


if __name__ == "__main__":
    main()
