"""
Feature engineering: turning raw sensor readings into model inputs.
"""
import pandas as pd

STEPS_PER_HOUR = 12      # one reading every 5 minutes
DAY = 24 * STEPS_PER_HOUR  # 288 readings. A full day smooths out the shift pattern.

SENSORS = ["diff_pressure", "airflow", "vibration", "temperature", "pm25_out"]

# The ONLY columns the model may use. Notice what is missing: clog_true, fault, rul_hours.
FEATURE_COLUMNS = (
    [f"{s}_mean_24h" for s in SENSORS]
    + [f"{s}_slope_24h" for s in ["diff_pressure", "airflow", "vibration", "temperature"]]
    + ["diff_pressure", "airflow", "vibration", "temperature", "pm25_out"]
)


def _features_for_one_filter(g: pd.DataFrame) -> pd.DataFrame:
    g = g.copy()
    for s in SENSORS:
        g[f"{s}_mean_24h"] = g[s].rolling(DAY).mean()
    # Slope = how much the 24h average changed over the last 24h (units per day).
    for s in ["diff_pressure", "airflow", "vibration", "temperature"]:
        avg = g[f"{s}_mean_24h"]
        g[f"{s}_slope_24h"] = avg - avg.shift(DAY)
    return g


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add features to a dataset that has a `filter_id` column. Drops rows without enough history."""
    # Explicit loop (instead of groupby.apply): clearer to read, and it keeps `filter_id`
    # in the output across pandas versions.
    parts = [_features_for_one_filter(g) for _, g in df.groupby("filter_id")]
    out = pd.concat(parts)
    # The first ~2 days of each filter lack a full history window, so their features are NaN.
    return out.dropna(subset=FEATURE_COLUMNS).reset_index(drop=True)