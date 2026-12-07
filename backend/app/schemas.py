"""
Pydantic schemas: the CONTRACT for data moving in and out of the API.

Rule of thumb: schemas = what travels over the API. (Database tables come later in models.py.)
"""
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class SensorReading(BaseModel):
    """One snapshot from one extractor. A real device and the simulator send the same shape."""

    extractor_id: str = Field(..., examples=["extractor-01"])
    timestamp: datetime
    pm25_out: float = Field(..., ge=0, description="PM2.5 after the filter (ug/m3)")
    pm10_out: float = Field(..., ge=0, description="PM10 after the filter (ug/m3)")
    diff_pressure: float = Field(..., ge=0, description="Pressure drop across the filter (Pa)")
    airflow: float = Field(..., ge=0, description="Airflow through the extractor (m3/h)")
    vibration: float = Field(..., ge=0, description="Motor vibration, RMS (mm/s)")
    temperature: float = Field(..., ge=-20, le=150, description="Motor temperature (C)")


class HealthStatus(str, Enum):
    GOOD = "Good"
    FAIR = "Fair"
    NEEDS_MAINTENANCE = "Needs Maintenance"


class HealthReport(BaseModel):
    extractor_id: str
    timestamp: datetime
    health_score: float = Field(..., ge=0, le=100, description="100 = like new, 0 = replace now")
    status: HealthStatus
    predicted_hours_remaining: float = Field(..., ge=0, description="Regression model output")
    is_anomalous: bool = Field(..., description="Isolation Forest flagged this reading as unusual")


class AlertSeverity(str, Enum):
    WARNING = "warning"
    CRITICAL = "critical"


class Alert(BaseModel):
    extractor_id: str
    timestamp: datetime
    severity: AlertSeverity
    message: str