import json
import random
import ssl
import sys
import time
from pathlib import Path

import paho.mqtt.client as mqtt


# =========================================================
# Import config from backend_flask/config.py
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend_flask"

sys.path.append(str(BACKEND_DIR))

from config import (  # noqa: E402
    MQTT_HOST,
    MQTT_PORT,
    MQTT_USERNAME,
    MQTT_PASSWORD,
    MQTT_USE_TLS,
    MQTT_CA_CERT,
)


# =========================================================
# Simulator Settings
# =========================================================

CLIENT_ID = "hotel_virtual_room_simulator"

# 10 floors, 20 rooms each = 200 rooms
# Room 101 is physical prototype, so simulator skips room 101.
PHYSICAL_ROOM = "101"

PUBLISH_INTERVAL = 30  # seconds

SENSOR_TYPES = [
    "temperature",
    "humidity",
    "light",
    "motion",
    "smoke",
    "door",
]

ACTUATOR_POWER_RATING = {
    "led1": 0.1,
    "led2": 0.1,
    "ac": 12.0,
    "smart_lock": 2.5,
}

# Store virtual actuator status in memory
actuator_states = {}


# =========================================================
# Room Helpers
# =========================================================

def generate_room_numbers():
    """
    Floor 1: 101 - 120
    Floor 2: 201 - 220
    ...
    Floor 10: 1001 - 1020
    """
    rooms = []

    for floor in range(1, 11):
        for room_index in range(1, 21):
            room_number = f"{floor}{room_index:02d}"

            if room_number == PHYSICAL_ROOM:
                continue

            rooms.append(room_number)

    return rooms


def get_floor_from_room(room_number):
    """
    101 -> 1
    201 -> 2
    1001 -> 10
    """
    return room_number[:-2]


def sensor_topic(room_number, sensor_type):
    floor = get_floor_from_room(room_number)
    return f"hotel/floor{floor}/room{room_number}/sensors/{sensor_type}"


def actuator_status_topic(room_number, actuator_type):
    floor = get_floor_from_room(room_number)
    return f"hotel/floor{floor}/room{room_number}/actuators/{actuator_type}/status"


# =========================================================
# Fake Sensor Data
# =========================================================

def generate_sensor_payload(sensor_type):
    if sensor_type == "temperature":
        return {
            "value": round(random.uniform(22.0, 32.0), 2),
            "unit": "°C"
        }

    if sensor_type == "humidity":
        return {
            "value": round(random.uniform(45.0, 85.0), 2),
            "unit": "%"
        }

    if sensor_type == "light":
        return {
            "value": round(random.uniform(100.0, 900.0), 2),
            "unit": "lux"
        }

    if sensor_type == "motion":
        return {
            "value": random.choice([0, 1]),
            "unit": "state"
        }

    if sensor_type == "smoke":
        # Mostly safe values, sometimes high smoke for alert testing
        if random.random() < 0.02:
            smoke_value = random.uniform(120.0, 250.0)
        else:
            smoke_value = random.uniform(0.0, 80.0)

        return {
            "value": round(smoke_value, 2),
            "unit": "ppm"
        }

    if sensor_type == "door":
        return {
            "value": random.choice([0, 1]),
            "unit": "state"
        }

    return {
        "value": 0,
        "unit": "unknown"
    }


# =========================================================
# MQTT Callbacks
# =========================================================

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("[SIM MQTT] Connected successfully")

        command_topic = "hotel/+/+/actuators/+/cmd"
        client.subscribe(command_topic)

        print(f"[SIM MQTT] Subscribed: {command_topic}")
    else:
        print(f"[SIM MQTT] Connection failed. rc={rc}")


def on_disconnect(client, userdata, rc):
    print(f"[SIM MQTT] Disconnected. rc={rc}")


def on_message(client, userdata, msg):
    topic = msg.topic
    payload_text = msg.payload.decode("utf-8")

    print(f"[SIM MQTT] Command received: {topic} {payload_text}")

    try:
        payload = json.loads(payload_text)
    except json.JSONDecodeError:
        print("[SIM MQTT] Invalid JSON command")
        return

    topic_parts = topic.split("/")

    # Expected:
    # hotel/floor1/room101/actuators/led1/cmd
    if len(topic_parts) != 6:
        return

    if topic_parts[3] != "actuators" or topic_parts[5] != "cmd":
        return

    room_part = topic_parts[2]
    actuator_type = topic_parts[4]

    room_number = room_part.replace("room", "")
    command = payload.get("command", "OFF").upper()

    actuator_states[(room_number, actuator_type)] = command

    publish_actuator_status(client, room_number, actuator_type, command)


# =========================================================
# MQTT Client
# =========================================================

def create_client():
    try:
        client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION1,
            client_id=CLIENT_ID
        )
    except AttributeError:
        client = mqtt.Client(client_id=CLIENT_ID)

    client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)

    if MQTT_USE_TLS:
        client.tls_set(
            ca_certs=str(MQTT_CA_CERT),
            cert_reqs=ssl.CERT_REQUIRED,
            tls_version=ssl.PROTOCOL_TLS_CLIENT
        )
        client.tls_insecure_set(False)

    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message

    return client


def connect_mqtt(client):
    port = MQTT_PORT

    print(f"[SIM MQTT] Connecting to {MQTT_HOST}:{port}")
    client.connect(MQTT_HOST, port, keepalive=60)


# =========================================================
# Publish Functions
# =========================================================

def publish_sensor_data(client, room_number):
    for sensor_type in SENSOR_TYPES:
        topic = sensor_topic(room_number, sensor_type)
        payload = generate_sensor_payload(sensor_type)

        client.publish(topic, json.dumps(payload))

        print(f"[SIM SENSOR] {topic} -> {payload}")


def publish_actuator_status(client, room_number, actuator_type, status):
    status = status.upper()

    power_rating = ACTUATOR_POWER_RATING.get(actuator_type, 0)

    if status in ["ON", "OPEN", "UNLOCK"]:
        power = power_rating
        on_time = random.randint(1, 20)
    else:
        power = 0
        on_time = 0

    payload = {
        "status": status,
        "power": power,
        "on_time": on_time
    }

    topic = actuator_status_topic(room_number, actuator_type)

    client.publish(topic, json.dumps(payload))

    print(f"[SIM ACTUATOR] {topic} -> {payload}")


def publish_initial_actuator_status(client, room_number):
    for actuator_type in ACTUATOR_POWER_RATING.keys():
        status = actuator_states.get((room_number, actuator_type), "OFF")
        publish_actuator_status(client, room_number, actuator_type, status)


# =========================================================
# Main Simulation Loop
# =========================================================

def run_simulator():
    rooms = generate_room_numbers()

    print("==========================================")
    print("Hotel IoT Virtual Room Simulator")
    print("==========================================")
    print(f"Total virtual rooms: {len(rooms)}")
    print(f"Physical prototype room skipped: {PHYSICAL_ROOM}")
    print(f"Sensors per room: {len(SENSOR_TYPES)}")
    print(f"Actuators per room: {len(ACTUATOR_POWER_RATING)}")
    print("Total logical nodes per room: 10")
    print("Press CTRL + C to stop.")
    print("==========================================")

    client = create_client()
    connect_mqtt(client)
    client.loop_start()

    time.sleep(2)

    try:
        while True:
            for room_number in rooms:
                publish_sensor_data(client, room_number)

                # Publish actuator status sometimes, not every loop too much
                if random.random() < 0.15:
                    publish_initial_actuator_status(client, room_number)

            print(f"[SIM] Finished one cycle for {len(rooms)} virtual rooms.")
            print(f"[SIM] Waiting {PUBLISH_INTERVAL} seconds...\n")

            time.sleep(PUBLISH_INTERVAL)

    except KeyboardInterrupt:
        print("\n[SIM] Stopping simulator...")

    finally:
        client.loop_stop()
        client.disconnect()
        print("[SIM] Simulator stopped.")


if __name__ == "__main__":
    run_simulator()