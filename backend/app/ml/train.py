"""
Train the two models.
MODEL 1 - Regression: "how many hours until this filter must be replaced?"  (supervised)
          We have the right answer (rul_hours) for every training row, so the model learns
          from examples.
MODEL 2 - Isolation Forest: "does this reading look unusual?"  (unsupervised)
          It never sees fault labels. It learns what NORMAL looks like and flags anything
          that is easy to "isolate" from the normal crowd.
"""
from pathlib import Path

import joblib
import numpy as np
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import IsolationForest, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, precision_score, recall_score
from sklearn.model_selection import GroupShuffleSplit

from app.ml.features import FEATURE_COLUMNS, SENSORS, add_features
from app.simulator import build_dataset

MODEL_DIR = Path(__file__).parent / "models"
MODEL_DIR.mkdir(exist_ok=True)


def split_by_filter(df, test_size=0.25, seed=42):
    """Hold out WHOLE filters for testing.

    A random split by row would put minute-by-minute neighbours of the same filter in both
    train and test. The model would then 'recognise' test rows from their near-twins in
    training and look far better than it really is. 
    """
    splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=seed)
    train_idx, test_idx = next(splitter.split(df, groups=df["filter_id"]))
    return df.iloc[train_idx], df.iloc[test_idx]


def train_regression(train, test):
    X_tr, y_tr = train[FEATURE_COLUMNS], train["rul_hours"]
    X_te, y_te = test[FEATURE_COLUMNS], test["rul_hours"]

    candidates = {
        "Baseline (always guess the average)": DummyRegressor(strategy="mean"),
        "Linear regression": LinearRegression(),
        "Random forest": RandomForestRegressor(n_estimators=150, min_samples_leaf=5,
                                               n_jobs=-1, random_state=42),
    }
    print("\n=== Filter life regression: error in hours on UNSEEN filters (lower is better) ===")
    fitted = {}
    for name, model in candidates.items():
        model.fit(X_tr, y_tr)
        mae = mean_absolute_error(y_te, model.predict(X_te))
        fitted[name] = model
        print(f"  {name:<38} MAE = {mae:6.1f} h")
    return fitted["Random forest"]


def train_anomaly(train, test):
    sensors = SENSORS
    # Train on readings with no fault. In real life you would use data from a period when
    # the machine was known to be healthy. `fault` is used ONLY here and for scoring below.
    healthy = train[train["fault"] == 0][sensors]
    iso = IsolationForest(n_estimators=200, contamination=0.01, random_state=42)
    iso.fit(healthy)

    pred_anomaly = iso.predict(test[sensors]) == -1   # sklearn: -1 = anomaly, 1 = normal
    truth = test["fault"] > 0
    print("\n=== Anomaly detection on UNSEEN filters ===")
    print(f"  precision = {precision_score(truth, pred_anomaly):.2f}  "
          f"(of the alarms raised, how many were real faults)")
    print(f"  recall    = {recall_score(truth, pred_anomaly):.2f}  "
          f"(of the real faults, how many were caught)")
    return iso


def main():
    raw = build_dataset(n_filters=60, seed=0)
    data = add_features(raw)
    train, test = split_by_filter(data)
    print(f"{train['filter_id'].nunique()} filters for training, "
          f"{test['filter_id'].nunique()} held out for testing")

    reg = train_regression(train, test)
    iso = train_anomaly(train, test)

    joblib.dump(reg, MODEL_DIR / "filter_life_rf.joblib")
    joblib.dump(iso, MODEL_DIR / "anomaly_iforest.joblib")
    print(f"\nSaved models to {MODEL_DIR}")


if __name__ == "__main__":
    main()