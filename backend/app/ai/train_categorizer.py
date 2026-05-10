import csv
import os

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC
from sklearn.ensemble import RandomForestClassifier


AI_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(AI_DIR, "training_data.csv")
MODELS_DIR = os.path.join(AI_DIR, "models")
MODEL_PATH = os.path.join(MODELS_DIR, "category_model.joblib")


def load_data():
    """Load training data"""
    texts, labels = [], []
    seen = set()

    with open(DATA_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            msg = (row.get("message") or "").strip()
            cat = (row.get("category") or "").strip().lower()

            if msg and cat and msg not in seen:
                seen.add(msg)
                texts.append(msg)
                labels.append(cat)

    return texts, labels


def train():

    texts, labels = load_data()

    if len(texts) < 20:
        raise RuntimeError("Need at least 20 labeled examples")

    X_train, X_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.2, random_state=42, stratify=labels
    )

    vectorizer = TfidfVectorizer(
        max_features=5000,
        ngram_range=(1, 2),
        lowercase=True,
        strip_accents="unicode",
    )

    models = {
        "logistic_regression": LogisticRegression(max_iter=500),
        "naive_bayes": MultinomialNB(),
        "linear_svm": LinearSVC(),
        "random_forest": RandomForestClassifier(n_estimators=200, random_state=42),
    }

    best_model = None
    best_accuracy = 0
    best_name = ""

    for name, model in models.items():

        pipeline = Pipeline([
            ("tfidf", vectorizer),
            ("clf", model),
        ])

        pipeline.fit(X_train, y_train)

        preds = pipeline.predict(X_test)

        acc = accuracy_score(y_test, preds)

        print(f"{name} accuracy: {acc:.4f}")

        if acc > best_accuracy:
            best_accuracy = acc
            best_model = pipeline
            best_name = name

    os.makedirs(MODELS_DIR, exist_ok=True)

    joblib.dump(best_model, MODEL_PATH)

    print("\nBest model:", best_name)
    print("Best accuracy:", best_accuracy)
    print("Model saved to:", MODEL_PATH)


if __name__ == "__main__":
    train()