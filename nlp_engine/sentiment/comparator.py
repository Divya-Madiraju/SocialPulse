"""Compare lexicon and traditional ML sentiment models transparently on labeled datasets."""

from pathlib import Path
from typing import Any

from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

from nlp_engine.sentiment.lexicon import LexiconSentimentAnalyzer
from nlp_engine.sentiment.ml_models import (
    LABELS,
    MLSentimentTrainer,
    load_labeled_sentiment_csv,
)


def compare_sentiment_models(
    eval_csv_path: str | Path = "datasets/sentiment_eval.csv",
    artifacts_dir: str | Path = "ml_models/artifacts",
) -> dict[str, Any]:
    """Benchmark Lexicon, Logistic Regression, Naive Bayes, and Linear SVM on the same eval set."""
    texts, labels = load_labeled_sentiment_csv(eval_csv_path)
    lexicon = LexiconSentimentAnalyzer()
    lex_preds = [lexicon.predict(t).label for t in texts]

    results: list[dict[str, Any]] = [
        {
            "model_name": "lexicon_v1",
            "accuracy": round(float(accuracy_score(labels, lex_preds)), 4),
            "precision_macro": round(float(precision_score(labels, lex_preds, average="macro", zero_division=0)), 4),
            "recall_macro": round(float(recall_score(labels, lex_preds, average="macro", zero_division=0)), 4),
            "f1_macro": round(float(f1_score(labels, lex_preds, average="macro", zero_division=0)), 4),
            "confusion_matrix": confusion_matrix(labels, lex_preds, labels=LABELS).tolist(),
            "labels": LABELS,
            "sample_count": len(texts),
            "evaluation_method": "direct_rule_eval",
        }
    ]

    trainer = MLSentimentTrainer(artifacts_dir=artifacts_dir)
    for model_key in trainer.SUPPORTED_MODELS:
        _, metrics = trainer.train_and_evaluate(texts, labels, model_key=model_key, persist=True)
        results.append(
            {
                "model_name": metrics.model_name,
                "accuracy": metrics.accuracy,
                "precision_macro": metrics.precision_macro,
                "recall_macro": metrics.recall_macro,
                "f1_macro": metrics.f1_macro,
                "confusion_matrix": metrics.confusion_matrix,
                "labels": metrics.labels,
                "sample_count": metrics.sample_count,
                "evaluation_method": metrics.evaluation_method,
            }
        )

    best = max(results, key=lambda r: (r["f1_macro"], r["accuracy"]))
    return {
        "dataset": str(eval_csv_path),
        "sample_count": len(texts),
        "best_model": best["model_name"],
        "models": results,
        "limitations": (
            "Metrics reflect performance on the curated evaluation dataset and may vary on "
            "out-of-domain, multilingual, sarcastic, or very short social posts. "
            "Transformer-based models are optional and not enabled by default to avoid paid APIs or heavy GPU requirements."
        ),
    }
