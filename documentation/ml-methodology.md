# NLP & Machine Learning Methodology

## Design Principles

- **Explainability first**: Every sentiment, emotion, anomaly, spam, and toxicity output exposes supporting cues, confidence scores, and explicit limitations.
- **No fabricated performance**: Model benchmarks are executed directly against `datasets/sentiment_eval.csv` (60 curated rows) and `datasets/emotion_eval.csv` (30 rows across 10 emotions).
- **Zero mandatory paid APIs**: All core NLP/ML runs completely on open-source Python packages (`scikit-learn`, `numpy`, `pandas`).

## Sentiment Models

1. **Lexicon v1 (`nlp_engine/sentiment/lexicon.py`)**: Polarity lexicon with negation window handling, intensifiers, emoji polarity, exclamation dampening, and sentence-level breakdown.
2. **TF-IDF + Logistic Regression**: Unigram/bigram sublinear TF-IDF with L2-regularized multinomial logistic regression.
3. **TF-IDF + Multinomial Naive Bayes**: Fast probabilistic baseline suited for sparse text features.
4. **TF-IDF + Calibrated Linear SVM**: LinearSVC wrapped with `CalibratedClassifierCV` to output calibrated class probabilities.

Evaluation uses **Stratified K-Fold cross-validation** reporting Accuracy, Macro Precision, Macro Recall, Macro F1, and a 3×3 confusion matrix (`negative`, `neutral`, `positive`).

## Limitations & Responsible Use

- Sarcasm, subtle irony, regional slang, and mixed-language sentences can reduce rule-based and bag-of-words accuracy.
- Automated moderation signals (toxicity, spam) exist strictly to prioritize human review — never to definitively label individuals as harmful or automated bots.
- Audience interest analytics run strictly at the aggregate corpus level without profiling identifiable individuals.
