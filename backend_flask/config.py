import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_PATH = BASE_DIR / "database" / "hotel_iot.db"

SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "replace-with-flask-secret-key")
MOBILE_API_KEY = os.getenv("HOTEL_MOBILE_API_KEY", "YOUR_MOBILE_API_KEY")

# MQTT Cloud - secure mode (TLS/SSL)
MQTT_HOST = os.getenv("MQTT_HOST", "your-broker.cloud.shiftr.io")
MQTT_PORT = int(os.getenv("MQTT_PORT", "8883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "YOUR_MQTT_USERNAME")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "YOUR_MQTT_PASSWORD")
MQTT_USE_TLS = os.getenv("MQTT_USE_TLS", "true").lower() == "true"

MQTT_CA_CERT = BASE_DIR / "certificates" / "ca.crt"
