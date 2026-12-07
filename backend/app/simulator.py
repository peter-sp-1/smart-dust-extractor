"""
Sensor simulator for the Smart Dust Extractor.
"""
from dataclasses import dataclass
import numpy as np
import pandas as pd

# Replace the filter when differential pressure crosses this (Pa). Typical bag/cartridge
# filters are changed somewhere around 1000-1500 Pa; 1200 is our assumed limit.
DP_LIMIT = 1200.0


@dataclass
class ExtractorConfig:
    dp_clean: float = 400.0        # pressure drop across a clean filter (Pa)
    airflow_nominal: float = 3000.0  # m3/h with a clean filter
    base_dust_rate: float = 0.00012  # how fast `clog` grows per minute at average dust load
    sample_minutes: int = 5        # one reading every 5 minutes


def simulate_filter_life(cfg: ExtractorConfig, seed: int, inject_faults: bool = True) -> pd.DataFrame:
    """Simulate ONE filter life: new filter -> DP reaches DP_LIMIT. Returns a DataFrame."""
    rng = np.random.default_rng(seed)  # seeded => reproducible; vital in ML experiments
    rows, clog, t = [], 0.0, 0
    fault_at = rng.integers(500, 3000) if inject_faults and rng.random() < 0.5 else None

    while True:
        hour = (t * cfg.sample_minutes / 60) % 24
        # Dust load follows a work-shift pattern: heavy 8:00-17:00, light otherwise.
        shift = 1.0 if 8 <= hour < 17 else 0.3
        pm_in = max(5.0, rng.normal(120 * shift, 15))          # inlet PM2.5 (ug/m3)
        clog += cfg.base_dust_rate * cfg.sample_minutes * (pm_in / 100) * rng.uniform(0.8, 1.2)
        clog = min(clog, 1.0)

        # Pressure rises NON-linearly: a dust cake builds slowly, then the drop accelerates.
        dp = cfg.dp_clean + 1100 * clog**2 + rng.normal(0, 8)
        airflow = cfg.airflow_nominal * (1 - 0.45 * clog) + rng.normal(0, 25)
        vibration = 2.0 + 1.5 * clog + rng.normal(0, 0.15)      # mm/s RMS, motor works harder
        temp = 35 + 14 * clog + 4 * shift + rng.normal(0, 0.6)  # motor temperature (C)
        efficiency = 0.995 - 0.004 * clog                       # healthy filters stop ~99.5% dust
        pm_out = pm_in * (1 - efficiency)

        fault = 0
        if fault_at is not None and t >= fault_at:
            if (fault_at % 2) == 0:   # bearing fault: vibration + temperature jump
                vibration += 4.0; temp += 8; fault = 1
            else:                     # torn filter: dust leaks through, pressure drops
                pm_out = pm_in * 0.25; dp -= 250; fault = 2

        rows.append(dict(step=t, pm25_in=pm_in, pm25_out=pm_out, pm10_out=pm_out * 1.8,
                         diff_pressure=dp, airflow=airflow, vibration=vibration,
                         temperature=temp, fault=fault, clog_true=clog))
        if dp >= DP_LIMIT or t > 200_000:
            break
        t += 1

    df = pd.DataFrame(rows)
    # LABEL for supervised learning: hours until the filter hits its limit.
    df["rul_hours"] = (df["step"].iloc[-1] - df["step"]) * cfg.sample_minutes / 60
    return df


def build_dataset(n_filters: int = 30, seed: int = 0) -> pd.DataFrame:
    cfg = ExtractorConfig()
    parts = []
    for i in range(n_filters):
        d = simulate_filter_life(cfg, seed=seed + i)
        d["filter_id"] = i
        parts.append(d)
    return pd.concat(parts, ignore_index=True)


if __name__ == "__main__":
    df = build_dataset(5)
    print(df.groupby("filter_id")["rul_hours"].max().round(0).rename("filter_life_hours"))
    print(df.describe().round(1).T[["mean", "min", "max"]])