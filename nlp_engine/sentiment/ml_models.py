"""Traditional ML sentiment classifiers: TF-IDF + LogisticRegression, Naive Bayes, and Linear SVM."""

import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

LABELS = ["negative", "neutral", "positive"]


@dataclass(slots=True)
class ModelEvaluationMetrics:
    model_name: str
    accuracy: float
    precision_macro: float
    recall_macro: float
    f1_macro: float
    confusion_matrix: list[list[int]]
    labels: list[str] = field(default_factory=lambda: list(LABELS))
    sample_count: int = 0
    evaluation_method: str = "stratified_5fold_cv"


def load_labeled_sentiment_csv(csv_path: str | Path) -> tuple[list[str], list[str]]:
    texts: list[str] = []
    labels: list[str] = []
    with Path(csv_path).open("r", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            txt = (row.get("text") or "").strip()
            lbl = (row.get("label") or "").strip().lower()
            if txt and lbl in LABELS:
                texts.append(txt)
                labels.append(lbl)
    return texts, labels


def build_sentiment_pipeline(model_key: str) -> Pipeline:
    """Create a scikit-learn TF-IDF + classifier pipeline."""
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=12000, sublinear_tf=True)
    if model_key == "logistic_regression":
        clf: Any = LogisticRegression(max_iter=1000, C=2.0, random_state=42)
    elif model_key == "naive_bayes":
        clf = MultinomialNB(alpha=0.5)
    elif model_key == "svm":
        clf = CalibratedClassifierCV(LinearSVC(C=1.0, random_state=42), cv=3)
    else:
        raise ValueError(f"Unsupported sentiment model key: {model_key}")
    return Pipeline([("tfidf", vectorizer), ("clf", clf)])


class MLSentimentTrainer:
    """Trains, cross-validates, persists, and serves TF-IDF sentiment models."""

    SUPPORTED_MODELS = ("logistic_regression", "naive_bayes", "svm")

    def __init__(self, artifacts_dir: str | Path = "ml_models/artifacts") -> None:
        self.artifacts_dir = Path(artifacts_dir)
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)
        self._loaded: dict[str, Pipeline] = {}

    def train_and_evaluate(
        self,
        texts: list[str],
        labels: list[str],
        *,
        model_key: str = "logistic_regression",
        persist: bool = True,
    ) -> tuple[Pipeline, ModelEvaluationMetrics]:
        if len(texts) < 9:
            raise ValueError("At least 9 labeled samples are required for stratified cross-validation.")
        pipeline = build_sentiment_pipeline(model_key)
        n_splits = min(5, min(labels.count(lbl) for lbl in set(labels)))
        n_splits = max(2, n_splits)
        cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
        y_arr = np.array(labels)
        oof_preds = cross_val_predict(pipeline, texts, y_arr, cv=cv)

        cm = confusion_matrix(y_arr, oof_preds, labels=LABELS).tolist()
        metrics = ModelEvaluationMetrics(
            model_name=model_key,
            accuracy=round(float(accuracy_score(y_arr, oof_preds)), 4),
            precision_macro=round(float(precision_score(y_arr, oof_preds, average="macro", zero_division=0)), 4),
            recall_macro=round(float(recall_score(y_arr, oof_preds, average="macro", zero_division=0)), 4),
            f1_macro=round(float(f1_score(y_arr, oof_preds, average="macro", zero_division=0)), 4),
            confusion_matrix=cm,
            sample_count=len(texts),
            evaluation_method=f"stratified_{n_splits}fold_cv",
        )

        # Fit final model on full dataset
        pipeline.fit(texts, y_arr)
        self._loaded[model_key] = pipeline
        if persist:
            joblib.dump(pipeline, self.artifacts_dir / f"sentiment_{model_key}.joblib")
        return pipeline, metrics

    def load_model(self, model_key: str) -> Pipeline | None:
        if model_key in self._loaded:
            return self._loaded[model_key]
        path = self.artifacts_dir / f"sentiment_{model_key}.joblib"
        if path.exists():
            model = joblib.load(path)
            self._loaded[model_key] = model
            return model
        return None

    def predict(self, text: str, *, model_key: str = "logistic_regression") -> dict[str, Any]:
        model = self.load_model(model_key)
        if model is None:
            raise FileNotFoundError(f"Trained artifact for '{model_key}' not found.")
        proba = model.predict_proba([text])[0]
        classes = list(model.classes_)
        probs = {cls: round(float(p), 4) for cls, p in zip(classes, proba, strict=False)}
        best_idx = int(np.argmax(proba))
        label = str(classes[best_idx])
        pos_p = probs.get("positive", 0.0)
        neg_p = probs.get("negative", 0.0)
        return {
            "model_name": model_key,
            "label": label,
            "confidence": round(float(proba[best_idx]), 4),
            "score": round(pos_p - neg_p, 4),
            "probabilities": probs,
        }
