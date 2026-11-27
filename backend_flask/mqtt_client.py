import json
import ssl
import paho.mqtt.client as mqtt

from config import (
    MQTT_HOST,
    MQTT_PORT,
    MQTT_USERNAME,
    MQTT_PASSWORD,
    MQTT_USE_TLS,
    MQTT_CA_CERT,
)

from database import fetch_one, execute_query


MQTT_CLIENT_ID = "flask_backend_hotel_iot"

# Subscribe toàn bộ sensor + actuator status
SENSOR_TOPIC = "hotel/+/+/sensors/+"
ACTUATOR_STATUS_TOPIC = "hotel/+/+/actuators/+/status"


def parse_room_number(room_part):
    """
    room_part example:
    room101 -> 101
    """
    return room_part.replace("room", "")


def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("[MQTT] Connected successfully")

        client.subscribe(SENSOR_TOPIC)
        client.subscribe(ACTUATOR_STATUS_TOPIC)

        print(f"[MQTT] Subscribed: {SENSOR_TOPIC}")
        print(f"[MQTT] Subscribed: {ACTUATOR_STATUS_TOPIC}")
    else:
        print(f"[MQTT] Connection failed with code {rc}")

def on_disconnect(client, userdata, rc):
    print(f"[MQTT] Disconnected with rc = {rc}")


def on_log(client, userdata, level, buf):
    print(f"[MQTT LOG] {buf}")


def on_message(client, userdata, msg):
    topic = msg.topic
    payload_text = msg.payload.decode("utf-8")

    print(f"[MQTT] Topic: {topic}")
    print(f"[MQTT] Payload: {payload_text}")

    try:
        payload = json.loads(payload_text)
    except json.JSONDecodeError:
        print("[MQTT] Invalid JSON payload")
        return

    topic_parts = topic.split("/")

    # Expected sensor topic:
    # hotel/floor1/room101/sensors/temperature
    if len(topic_parts) == 5 and topic_parts[3] == "sensors":
        handle_sensor_message(topic_parts, payload)
        return

    # Expected actuator status topic:
    # hotel/floor1/room101/actuators/led1/status
    if len(topic_parts) == 6 and topic_parts[3] == "actuators" and topic_parts[5] == "status":
        handle_actuator_status_message(topic_parts, payload)
        return


def handle_sensor_message(topic_parts, payload):
    floor_part = topic_parts[1]
    room_part = topic_parts[2]
    sensor_type = topic_parts[4]

    room_number = parse_room_number(room_part)

    value = payload.get("value")
    unit = payload.get("unit")

    if value is None or unit is None:
        print("[MQTT] Sensor payload requires value and unit")
        return

    sensor = fetch_one(
        """
        SELECT s.SensorID
        FROM Sensors s
        JOIN Rooms r ON s.RoomID = r.RoomID
        WHERE r.RoomNumber = ?
        AND s.SensorType = ?
        """,
        (room_number, sensor_type)
    )

    if not sensor:
        print(f"[MQTT] Sensor not found: room={room_number}, type={sensor_type}")
        return

    execute_query(
        """
        INSERT INTO SensorReadings (SensorID, Value, Unit)
        VALUES (?, ?, ?)
        """,
        (sensor["SensorID"], value, unit)
    )

    print(f"[DB] Inserted sensor reading: room={room_number}, sensor={sensor_type}, value={value}{unit}")

    # Smart automation example:
    # smoke threshold alert
    if sensor_type == "smoke" and float(value) > 100:
        create_alert(room_number, sensor["SensorID"], "Smoke", f"Smoke level is high: {value} {unit}", "Critical")


def handle_actuator_status_message(topic_parts, payload):
    room_part = topic_parts[2]
    actuator_type = topic_parts[4]

    room_number = parse_room_number(room_part)

    status = payload.get("status", "OFF")
    power_consumption = float(payload.get("power", 0))
    on_time = float(payload.get("on_time", 0))
    energy = power_consumption * (on_time / 3600)

    actuator = fetch_one(
        """
        SELECT a.ActuatorID
        FROM Actuators a
        JOIN Rooms r ON a.RoomID = r.RoomID
        WHERE r.RoomNumber = ?
        AND a.ActuatorType = ?
        """,
        (room_number, actuator_type)
    )

    if not actuator:
        print(f"[MQTT] Actuator not found: room={room_number}, type={actuator_type}")
        return

    execute_query(
        """
        UPDATE Actuators
        SET CurrentStatus = ?
        WHERE ActuatorID = ?
        """,
        (status, actuator["ActuatorID"])
    )

    execute_query(
        """
        INSERT INTO ActuatorStatus
        (ActuatorID, Status, PowerConsumption, OnTime, Energy)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            actuator["ActuatorID"],
            status,
            power_consumption,
            on_time,
            energy
        )
    )

    print(f"[DB] Inserted actuator status: room={room_number}, actuator={actuator_type}, status={status}")


def create_alert(room_number, sensor_id, alert_type, message, severity):
    room = fetch_one(
        """
        SELECT RoomID
        FROM Rooms
        WHERE RoomNumber = ?
        """,
        (room_number,)
    )

    if not room:
        return

    execute_query(
        """
        INSERT INTO Alerts
        (RoomID, SensorID, AlertType, Message, Severity)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            room["RoomID"],
            sensor_id,
            alert_type,
            message,
            severity
        )
    )

    print(f"[ALERT] {severity}: {message}")


def create_mqtt_client():
    client = mqtt.Client(client_id=MQTT_CLIENT_ID)

    client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)

    if MQTT_USE_TLS:
        client.tls_set(
            ca_certs=str(MQTT_CA_CERT),
            cert_reqs=ssl.CERT_REQUIRED,
            tls_version=ssl.PROTOCOL_TLS_CLIENT
        )
        client.tls_insecure_set(False)

    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect
    client.on_log = on_log

    return client


def start_mqtt_loop():
    client = create_mqtt_client()

    port = 8883 if MQTT_USE_TLS else MQTT_PORT

    print(f"[MQTT] Connecting to {MQTT_HOST}:{port}")

    try:
        client.connect(MQTT_HOST, port, keepalive=60)
        client.loop_start()
    except Exception as e:
        print("[MQTT CONNECTION ERROR]", e)
        print("[MQTT INFO] Flask server will continue running without active MQTT connection.")

    return client


def publish_actuator_command(room_number, actuator_type, command):
    """
    Flask API sẽ gọi hàm này để gửi lệnh điều khiển lên MQTT.
    Topic:
    hotel/floor1/room101/actuators/led1/cmd
    """

    floor_number = str(room_number)[:-2]
    topic = f"hotel/floor{floor_number}/room{room_number}/actuators/{actuator_type}/cmd"

    payload = {
        "command": command
    }

    client = create_mqtt_client()
    port = 8883 if MQTT_USE_TLS else MQTT_PORT

    client.connect(MQTT_HOST, port, keepalive=60)
    client.loop_start()
    client.publish(topic, json.dumps(payload))
    client.loop_stop()
    client.disconnect()

    print(f"[MQTT] Published command: {topic} {payload}")