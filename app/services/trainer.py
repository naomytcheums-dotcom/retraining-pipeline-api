"""Trains a candidate model on one epoch's data batch and evaluates it
on the fixed validation set — real scikit-learn training and real
measured metrics, not simulated numbers."""
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.preprocessing import StandardScaler

from app.services.data import get_validation_set


def train_candidate(X_train, y_train) -> dict:
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)

    model = LogisticRegression(max_iter=1000)
    model.fit(X_train_scaled, y_train)

    X_val, y_val = get_validation_set()
    X_val_scaled = scaler.transform(X_val)
    predictions = model.predict(X_val_scaled)

    metrics = {
        "accuracy": round(float(accuracy_score(y_val, predictions)), 4),
        "f1": round(float(f1_score(y_val, predictions)), 4),
    }
    return {"model": model, "scaler": scaler, "metrics": metrics}
