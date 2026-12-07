from datetime import datetime
from app.schemas import SensorReading

good = SensorReading(
    extractor_id="extractor-01",
    timestamp=datetime.now(),
    pm25_out=0.6, pm10_out=1.1, diff_pressure=520,
    airflow=2900, vibration=2.1, temperature=36,
)
print(good.model_dump_json())

# Negative airflow is physically impossible, so this should raise ValidationError
SensorReading(
    extractor_id="x",
    timestamp=datetime.now(),
    pm25_out=0.6, pm10_out=1.1, diff_pressure=520,
    airflow=-5, vibration=2.1, temperature=36,
)