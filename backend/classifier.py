"""Clause-type classifier: TF-IDF features + logistic regression.

Trained on the labeled examples in data/seed_clauses.json. Clauses whose top
class probability falls below CONFIDENCE_THRESHOLD are labeled "other" so
boilerplate we have no category for doesn't get force-fitted.
"""

import json
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import FeatureUnion, Pipeline

BASE_DIR = Path(__file__).parent
SEED_PATH = BASE_DIR / "data" / "seed_clauses.json"
MODEL_PATH = BASE_DIR / "model" / "clause_classifier.joblib"

CONFIDENCE_THRESHOLD = 0.30
OTHER_LABEL = "other"


def load_seed_data(path: Path = SEED_PATH) -> tuple[list[str], list[str]]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    texts: list[str] = []
    labels: list[str] = []
    for label, examples in data.items():
        for example in examples:
            texts.append(example)
            labels.append(label)
    return texts, labels


def build_pipeline() -> Pipeline:
    # Deliberately no stop-word filtering: in legal text, function words are
    # often the signal ("may not assign", "shall not disclose", "no event").
    features = FeatureUnion(
        [
            (
                "words",
                TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1),
            ),
            (
                "chars",
                TfidfVectorizer(
                    analyzer="char_wb",
                    ngram_range=(3, 5),
                    sublinear_tf=True,
                    min_df=2,
                ),
            ),
        ]
    )
    return Pipeline(
        [
            ("tfidf", features),
            ("clf", LogisticRegression(max_iter=2000, C=10.0)),
        ]
    )


def evaluate(random_state: int = 42, folds: int = 5) -> dict:
    """Evaluate with stratified k-fold cross-validation.

    Every seed example is scored exactly once by a model that never saw it
    during training, which gives a far more stable estimate than a single
    small holdout split.
    """
    texts, labels = load_seed_data()
    cv = StratifiedKFold(n_splits=folds, shuffle=True, random_state=random_state)
    predictions = cross_val_predict(build_pipeline(), texts, labels, cv=cv)
    return {
        "macro_f1": round(f1_score(labels, predictions, average="macro"), 4),
        "report": classification_report(labels, predictions, zero_division=0),
        "test_size": len(labels),
    }


def train(model_path: Path = MODEL_PATH) -> Pipeline:
    """Train on the full seed dataset and persist the model."""
    texts, labels = load_seed_data()
    pipeline = build_pipeline()
    pipeline.fit(texts, labels)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, model_path)
    return pipeline


_cached_model: Pipeline | None = None


def get_model(model_path: Path = MODEL_PATH) -> Pipeline:
    global _cached_model
    if _cached_model is None:
        if model_path.exists():
            _cached_model = joblib.load(model_path)
        else:
            _cached_model = train(model_path)
    return _cached_model


def classify(text: str, model: Pipeline | None = None) -> tuple[str, float]:
    """Return (clause_type, confidence) for one clause."""
    pipeline = model or get_model()
    probabilities = pipeline.predict_proba([text])[0]
    best_index = probabilities.argmax()
    confidence = float(probabilities[best_index])
    if confidence < CONFIDENCE_THRESHOLD:
        return OTHER_LABEL, confidence
    label = str(pipeline.classes_[best_index])
    return label, confidence


def classify_many(texts: list[str]) -> list[tuple[str, float]]:
    if not texts:
        return []
    pipeline = get_model()
    probabilities = pipeline.predict_proba(texts)
    results: list[tuple[str, float]] = []
    for row in probabilities:
        best_index = row.argmax()
        confidence = float(row[best_index])
        if confidence < CONFIDENCE_THRESHOLD:
            results.append((OTHER_LABEL, confidence))
        else:
            results.append((str(pipeline.classes_[best_index]), confidence))
    return results
