import os
import subprocess
import sys

AI_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(AI_DIR, "models", "category_model.joblib")
MIN_CONFIDENCE = 0.15

_pipeline = None


def _load_model():
    global _pipeline
    if _pipeline is not None:
        return _pipeline
    if not os.path.isfile(MODEL_PATH):
        return None
    try:
        import joblib
        _pipeline = joblib.load(MODEL_PATH)
        return _pipeline
    except Exception:
        return None


def _clear_cached_model():
    global _pipeline
    _pipeline = None


def ensure_model_exists():
    if os.path.isfile(MODEL_PATH):
        return True
    backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    try:
        result = subprocess.run(
            [sys.executable, "-m", "app.ai.train_categorizer"],
            cwd=backend_dir,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode == 0 and os.path.isfile(MODEL_PATH):
            _clear_cached_model()
            return True
    except Exception:
        pass
    return False


def categorize_with_ml(text: str) -> str | None:
    possible = predict_possible_categories(text, max_classes=1)
    return possible[0] if possible else None


def predict_possible_categories(text: str, max_classes: int = 2) -> list[str]:
    if not text or not str(text).strip():
        return []
    # Ensure we have a model (train if missing)
    if not _load_model():
        ensure_model_exists()
    pipeline = _load_model()
    if pipeline is None:
        return []
    text = text.strip()
    try:
        classes = pipeline.classes_
        # Prefer predict_proba (LogisticRegression, Naive Bayes, Random Forest)
        if hasattr(pipeline, "predict_proba"):
            probs = pipeline.predict_proba([text])[0]
            order = probs.argsort()[::-1]
            out = []
            for i in order:
                if probs[i] >= MIN_CONFIDENCE and len(out) < max_classes:
                    out.append(str(classes[i]))
            return out
        # LinearSVC: use decision_function (scores per class; not in [0,1])
        if hasattr(pipeline, "decision_function"):
            scores = pipeline.decision_function([text])
            if scores.ndim >= 1:
                row = scores[0] if scores.ndim > 1 else scores
                order = row.argsort()[::-1]
                return [str(classes[i]) for i in order[:max_classes]]
            pred = pipeline.predict([text])[0]
            return [str(pred)] if max_classes >= 1 else []
        # Fallback: single prediction
        pred = pipeline.predict([text])[0]
        return [str(pred)] if max_classes >= 1 else []
    except Exception:
        return []
