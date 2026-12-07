from app.simulator import build_dataset
from app.ml.features import add_features, FEATURE_COLUMNS

raw = build_dataset(10)
f = add_features(raw)
print(len(raw), len(f), len(FEATURE_COLUMNS))
print(f[["diff_pressure", "diff_pressure_mean_24h", "diff_pressure_slope_24h", "rul_hours"]].iloc[[0, 2000, 6000]])