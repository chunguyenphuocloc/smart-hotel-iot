# Smart Hotel IoT Management System

A full-stack **Smart Hotel IoT Platform** integrating **ESP8266 MQTTS room nodes**, a **Flask REST & Voice-Control Backend**, a **SQLite relational booking & telemetry database**, a **Web Admin & Reception Dashboard**, a **React Native (Expo) Mobile App**, and a **Multi-Room Python Simulator**.

> Related course portfolio: [`https://github.com/chunguyenphuocloc/internet-of-things`](https://github.com/chunguyenphuocloc/internet-of-things)

## System Architecture

```text
+---------------------------+     MQTTS (TLS Port 8883)      +-----------------------------+
| ESP8266 Room Nodes &      | <============================> | Cloud MQTT Broker           |
| Python Room Simulator     |  hotel/<floor>/room<id>/       | (TLS 8883 / WSS 8884)       |
|                           |  sensors/+ & actuators/+       +-----------------------------+
+---------------------------+                                         ^               ^
                                                        MQTTS (8883)  |               | WSS (8884)
                                                                      v               v
+---------------------------+     HTTP REST & Voice API      +-----------------------------+
| Web Dashboard             | <============================> | Flask Backend + SQLite DB   |
| (index.html/dashboard.js) |  /api/rooms, /api/booking,     | & React Native (Expo) App   |
+---------------------------+  /api/voice-control, /api/...  +-----------------------------+
```

## Repository Structure (`37` files)

| Component | Path | Actual Files & Description |
|---|---|---|
| **ESP8266 Room Node Firmware** | [`arduino_esp8266/hotel_room_node/`](arduino_esp8266/hotel_room_node/) | `hotel_room_node.ino` & `secrets.example.h`: ESP8266 MQTTS node (port `8883` with embedded Let's Encrypt CA cert) interfacing `DHT11` (`D6`), `PIR` motion (`D8`), light sensor (`D7`/`A0`), and dual relays (`D0`, `D3`) |
| **ESP8266 TLS Certificate Test** | [`8266_certi/`](8266_certi/) | `8266_certi.ino` & `secrets.example.h`: standalone X.509 CA certificate MQTTS verification sketch |
| **Flask Backend & MQTT Worker** | [`backend_flask/`](backend_flask/) | `app.py` (REST API, RBAC auth, booking, energy analytics, alerts, `/api/voice-control`), `mqtt_client.py` (`hotel/+/+/sensors/+` & `hotel/+/+/actuators/+/status`), `database.py`, `config.py`, `requirements.txt` |
| **SQLite Schema & Seeder** | [`database/`](database/) | `hotel_iot_schema.sql`, `create_db.py`, `seed_data.py` (synthetic demo accounts & rooms), `fix_room_types.py`, `upgrade_room_booking.py` |
| **Web Admin Dashboard** | [`frontend_web/`](frontend_web/) | `templates/index.html`, `templates/login.html`, `templates/walkthrough.md`, `static/dashboard.js` |
| **React Native Mobile App** | [`mobile_app/`](mobile_app/) | `App.js`, `index.js`, `app.json`, `package.json`, `package-lock.json`, `.gitignore`, and `assets/` (`6` app icons) |
| **Multi-Room Simulator** | [`simulator/hotel_simulator.py`](simulator/hotel_simulator.py) | Python simulator publishing virtual room telemetry and handling actuator commands over MQTTS |
| **Dev Launcher & Config** | [`start_dev.py`](start_dev.py), [`.env.example`](.env.example) | One-command development launcher and environment variable template |
| **Public Root CA Certificate** | [`certificates/ca.crt`](certificates/ca.crt) | Public Let's Encrypt / ISRG Root X1 CA certificate bundle (`client.key`/`client.crt` excluded) |
| **Technical Documentation** | [`docs/project_report.md`](docs/project_report.md) | System design report, schema documentation, and verification walkthrough |

## Quick Start

### 1. Configure Environment Variables
Copy [`.env.example`](.env.example) to `.env` in the repository root and set your broker and secret values:
```bash
cp .env.example .env
```

### 2. Initialize the SQLite Database & Launch Backend + Simulator
```bash
pip install -r backend_flask/requirements.txt
python database/create_db.py
python database/seed_data.py
python start_dev.py
```
- The Flask web application runs at `http://localhost:5000` (`/login`, `/dashboard`).

### 3. Configure ESP8266 Firmware
Copy [`arduino_esp8266/hotel_room_node/secrets.example.h`](arduino_esp8266/hotel_room_node/secrets.example.h) to `secrets.h` and populate `SECRET_WIFI_SSID`, `SECRET_WIFI_PASSWORD`, `SECRET_MQTT_BROKER`, `SECRET_MQTT_USERNAME`, and `SECRET_MQTT_PASSWORD` before compiling in Arduino IDE.

### 4. Run the React Native (Expo) Mobile App
```bash
cd mobile_app
npm install
npx expo start
```

## Key Features Implemented in Code
- **TLS-Encrypted MQTT (`port 8883` / WSS `8884`):**Hierarchical topic routing (`hotel/<floor>/room<number>/sensors/<type>` and `hotel/<floor>/room<number>/actuators/<device>/control|status`).
- **Role-Based Access Control & Room Booking API:** Supports `admin`, `staff`, and `guest` roles (`/api/login`, `/api/me`), room-type availability lookup (`/api/booking/available-rooms-by-type`), and booking creation/cancellation (`/api/booking/create-by-type`).
- **Energy Analytics, Alerts & Voice Control:** Provides floor-level and room-level energy analytics (`/api/analysis/energy`, `/api/dashboard/energy-by-floor`, `/api/dashboard/top-energy-rooms`), alert resolution (`/api/alerts`), and natural-language voice actuator control (`/api/voice-control`).

## My Contribution

TODO
