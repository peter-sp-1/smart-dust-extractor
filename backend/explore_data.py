"""
Step 1 of the ML workflow: LOOK AT YOUR DATA before modelling it.
Run from backend/:  python explore_data.py
It saves two pictures you can open: one filter's whole life, and the pressure curves of many filters.
"""
import matplotlib
matplotlib.use("Agg")  # draw to a file instead of opening a window
import matplotlib.pyplot as plt

from app.simulator import ExtractorConfig, simulate_filter_life, build_dataset, DP_LIMIT

cfg = ExtractorConfig()

# --- Picture 1: one filter, all sensors, from new to replacement -------------------------
df = simulate_filter_life(cfg, seed=3)
hours = df["step"] * cfg.sample_minutes / 60

sensors = [("diff_pressure", "Pressure drop (Pa)"), ("airflow", "Airflow (m3/h)"),
           ("pm25_out", "PM2.5 outlet (ug/m3)"), ("vibration", "Vibration (mm/s)"),
           ("temperature", "Motor temp (C)")]

fig, axes = plt.subplots(len(sensors), 1, figsize=(10, 11), sharex=True)
for ax, (col, label) in zip(axes, sensors):
    ax.plot(hours, df[col], lw=0.8)
    ax.set_ylabel(label)
    if col == "diff_pressure":
        ax.axhline(DP_LIMIT, color="red", ls="--", label="replace limit")
        ax.legend()
    faulty = df["fault"] > 0
    if faulty.any():  # shade the period where a fault was injected
        ax.axvspan(hours[faulty].iloc[0], hours.iloc[-1], color="orange", alpha=0.15)
axes[-1].set_xlabel("Hours since new filter")
fig.suptitle("One filter's life (orange = injected fault)")
fig.tight_layout()
fig.savefig("plot_one_filter.png", dpi=110)

# --- Picture 2: many filters, pressure vs REMAINING life ---------------------------------
data = build_dataset(n_filters=15)
fig2, ax2 = plt.subplots(figsize=(10, 5))
for fid, g in data.groupby("filter_id"):
    ax2.plot(g["rul_hours"], g["diff_pressure"], lw=0.7, alpha=0.7)
ax2.invert_xaxis()  # time flows left -> right: far from failure ... failure at 0
ax2.set_xlabel("Hours remaining until replacement (the label we will predict)")
ax2.set_ylabel("Pressure drop (Pa)")
ax2.set_title("15 filters: same curve shape, different noise")
fig2.tight_layout()
fig2.savefig("plot_many_filters.png", dpi=110)
print("Saved plot_one_filter.png and plot_many_filters.png")