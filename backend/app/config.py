"""
Central place for every threshold.

These are ASSUMPTIONS for the simulated extractor. 
"""

# --- Filter replacement ---------------------------------------------------------------
DP_LIMIT_PA = 1200.0        # replace the filter when pressure drop reaches this

# --- Health status, based on PREDICTED hours until DP_LIMIT_PA is reached -------------
# The 48 h line matches the project goal: warn 24-48 h before the filter fails.
NEEDS_MAINTENANCE_HOURS = 48.0   # at or below this -> "Needs Maintenance"
FAIR_HOURS = 72.0                # at or below this -> "Fair", above -> "Good"

# Hours of life we treat as "100% healthy". Our simulated filters last roughly 130-200 h
# once the model has enough history to predict.
NOMINAL_LIFE_HOURS = 130.0

# --- Dust alerts (outlet air, ug/m3) ---------------------------------------------------
PM25_WARNING = 5.0
PM25_CRITICAL = 15.0   # chosen to echo the WHO 24h PM2.5 guideline of 15 ug/m3

# --- Alert rules ------------------------------------------------------------------------
# Maintenance: warn at NEEDS_MAINTENANCE_HOURS (48 h), escalate to critical at this many hours.
CRITICAL_MAINTENANCE_HOURS = 24.0

# Dust: judge the AVERAGE of the last few readings, so one noisy spike does not page anyone.
PM_AVG_READINGS = 6              # 6 readings x 5 min = 30 minutes

# Anomaly persistence: alert only if at least ANOMALY_FRACTION of the last ANOMALY_WINDOW
# readings were flagged. Chosen by replaying 30 simulated filters (see alerting.py notes).
ANOMALY_WINDOW = 36              # 36 readings = 3 hours
ANOMALY_FRACTION = 0.3