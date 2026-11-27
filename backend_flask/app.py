from mqtt_client import start_mqtt_loop, publish_actuator_command

from flask import (
    Flask,
    jsonify,
    request,
    session,
    render_template,
    redirect,
    url_for
)
from flask_cors import CORS
from pathlib import Path
import bcrypt

from config import SECRET_KEY, MOBILE_API_KEY
from database import fetch_all, fetch_one, execute_query


# =========================================================
# Flask App Config
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "frontend_web" / "templates"),
    static_folder=str(BASE_DIR / "frontend_web" / "static")
)

app.secret_key = SECRET_KEY
app.config['TEMPLATES_AUTO_RELOAD'] = True
CORS(app, supports_credentials=True)


# =========================================================
# Helper Functions
# =========================================================

def success(data=None, message="Success"):
    return jsonify({
        "success": True,
        "message": message,
        "data": data
    })


def error(message="Error", status_code=400):
    return jsonify({
        "success": False,
        "message": message
    }), status_code


def is_logged_in():
    return "user_id" in session


def current_role():
    return session.get("role")


def admin_required():
    return current_role() == "Admin"


def staff_or_admin_required():
    return current_role() in ["Admin", "Staff"]


def admin_or_staff_required():
    return current_role() in ["Admin", "Staff"]


def login_required_api():
    # Ho tro bypass dang nhap cho Mobile App (MIT App Inventor) / Microcontroller
    api_key = request.args.get("api_key") or request.headers.get("X-API-KEY")
    if api_key == MOBILE_API_KEY:
        # Gia lap quyen Admin de dieu khien moi phong ma khong can cookie
        session["role"] = "Admin"
        session["user_id"] = 1
        return True
    return "user_id" in session


def dashboard_access_required():
    if not is_logged_in():
        return redirect(url_for("login_page"))
    return None


def get_guest_room_number():
    """
    Guest account is linked to GuestID.
    Return the active booked room for this guest.
    If no booking exists, fallback to Room 101.
    """
    guest_id = session.get("guest_id")

    if not guest_id:
        return "101"

    booking = fetch_one(
        """
        SELECT r.RoomNumber
        FROM Bookings b
        JOIN Rooms r ON b.RoomID = r.RoomID
        WHERE b.GuestID = ?
        AND b.BookingStatus = 'Active'
        ORDER BY b.CheckIn DESC
        LIMIT 1
        """,
        (guest_id,)
    )

    if booking:
        return booking["RoomNumber"]

    return "101"


def guest_room_check(room_number):
    """
    Guest can only view/control their own booked room.
    """
    if current_role() == "Guest":
        guest_room = get_guest_room_number()
        return str(room_number) == str(guest_room)

    return True


# =========================================================
# Page Routes
# =========================================================

@app.route("/")
def home():
    if not is_logged_in():
        return redirect(url_for("login_page"))
    return redirect(url_for("dashboard_page"))


@app.route("/login", methods=["GET", "POST"])
def login_page():
    if request.method == "GET":
        if is_logged_in():
            return redirect(url_for("dashboard_page"))
        return render_template("login.html")

    username = request.form.get("username")
    password = request.form.get("password")

    if not username or not password:
        return render_template("login.html", error="Username and password are required.")

    user = fetch_one(
        """
        SELECT UserID, Username, Email, PasswordHash, Role, GuestID, StaffID
        FROM Users
        WHERE Username = ?
        """,
        (username,)
    )

    if not user:
        return render_template("login.html", error="Invalid username or password.")

    stored_hash = user["PasswordHash"]

    if not bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("utf-8")):
        return render_template("login.html", error="Invalid username or password.")

    session["user_id"] = user["UserID"]
    session["username"] = user["Username"]
    session["email"] = user["Email"]
    session["role"] = user["Role"]
    session["guest_id"] = user["GuestID"]
    session["staff_id"] = user["StaffID"]

    execute_query(
        """
        INSERT INTO UserSessions (UserID, IPAddress, UserAgent)
        VALUES (?, ?, ?)
        """,
        (
            user["UserID"],
            request.remote_addr,
            request.headers.get("User-Agent")
        )
    )

    return redirect(url_for("dashboard_page"))


@app.route("/dashboard")
def dashboard_page():
    redirect_response = dashboard_access_required()

    if redirect_response:
        return redirect_response

    return render_template(
        "index.html",
        username=session.get("username"),
        role=session.get("role"),
        guest_room=get_guest_room_number() if session.get("role") == "Guest" else ""
    )


@app.route("/logout")
def logout_page():
    if "user_id" in session:
        user_id = session["user_id"]

        execute_query(
            """
            UPDATE UserSessions
            SET LogoutTime = CURRENT_TIMESTAMP,
                SessionDuration = (
                    strftime('%s', CURRENT_TIMESTAMP) - strftime('%s', LoginTime)
                )
            WHERE UserID = ?
            AND LogoutTime IS NULL
            """,
            (user_id,)
        )

    session.clear()
    return redirect(url_for("login_page"))


# =========================================================
# Auth APIs
# =========================================================

@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json()

    if not data:
        return error("Missing JSON body")

    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return error("Username and password are required")

    user = fetch_one(
        """
        SELECT UserID, Username, Email, PasswordHash, Role, GuestID, StaffID
        FROM Users
        WHERE Username = ?
        """,
        (username,)
    )

    if not user:
        return error("Invalid username or password", 401)

    stored_hash = user["PasswordHash"]

    if not bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("utf-8")):
        return error("Invalid username or password", 401)

    session["user_id"] = user["UserID"]
    session["username"] = user["Username"]
    session["email"] = user["Email"]
    session["role"] = user["Role"]
    session["guest_id"] = user["GuestID"]
    session["staff_id"] = user["StaffID"]

    execute_query(
        """
        INSERT INTO UserSessions (UserID, IPAddress, UserAgent)
        VALUES (?, ?, ?)
        """,
        (
            user["UserID"],
            request.remote_addr,
            request.headers.get("User-Agent")
        )
    )

    return success({
        "user_id": user["UserID"],
        "username": user["Username"],
        "email": user["Email"],
        "role": user["Role"],
        "guest_room": get_guest_room_number() if user["Role"] == "Guest" else None
    }, "Login successful")


@app.route("/api/logout", methods=["POST"])
def api_logout():
    if "user_id" not in session:
        return error("Not logged in", 401)

    user_id = session["user_id"]

    execute_query(
        """
        UPDATE UserSessions
        SET LogoutTime = CURRENT_TIMESTAMP,
            SessionDuration = (
                strftime('%s', CURRENT_TIMESTAMP) - strftime('%s', LoginTime)
            )
        WHERE UserID = ?
        AND LogoutTime IS NULL
        """,
        (user_id,)
    )

    session.clear()
    return success(message="Logout successful")


@app.route("/api/me", methods=["GET"])
def me():
    if not login_required_api():
        return error("Not logged in", 401)

    return success({
        "user_id": session.get("user_id"),
        "username": session.get("username"),
        "email": session.get("email"),
        "role": session.get("role"),
        "guest_room": get_guest_room_number() if session.get("role") == "Guest" else None
    })


# =========================================================
# Hotel Structure APIs
# =========================================================

@app.route("/api/floors", methods=["GET"])
def get_floors():
    if not login_required_api():
        return error("Not logged in", 401)

    if current_role() == "Guest":
        guest_room = get_guest_room_number()

        floors = fetch_all(
            """
            SELECT DISTINCT f.FloorID, f.FloorNumber, f.Description
            FROM Floors f
            JOIN Rooms r ON f.FloorID = r.FloorID
            WHERE r.RoomNumber = ?
            ORDER BY f.FloorNumber
            """,
            (guest_room,)
        )

        return success(floors)

    floors = fetch_all(
        """
        SELECT FloorID, FloorNumber, Description
        FROM Floors
        ORDER BY FloorNumber
        """
    )

    return success(floors)


@app.route("/api/rooms", methods=["GET"])
def get_rooms():
    if not login_required_api():
        return error("Not logged in", 401)

    role = current_role()

    if role == "Guest":
        guest_room = get_guest_room_number()

        rooms = fetch_all(
            """
            SELECT r.RoomID, r.RoomNumber, r.Status, r.RoomType,
                r.PricePerNight, r.ImageUrl, r.Capacity, r.Amenities,
                f.FloorNumber
            FROM Rooms r
            JOIN Floors f ON r.FloorID = f.FloorID
            WHERE r.RoomNumber = ?
            """,
            (guest_room,)
        )

        return success(rooms)

    floor = request.args.get("floor")

    if floor:
        rooms = fetch_all(
            """
            SELECT r.RoomID, r.RoomNumber, r.Status, r.RoomType,
                r.PricePerNight, r.ImageUrl, r.Capacity, r.Amenities,
                f.FloorNumber
            FROM Rooms r
            JOIN Floors f ON r.FloorID = f.FloorID
            WHERE f.FloorNumber = ?
            ORDER BY r.RoomNumber
            """,
            (floor,)
        )
    else:
        rooms = fetch_all(
            """
            SELECT r.RoomID, r.RoomNumber, r.Status, r.RoomType,
                r.PricePerNight, r.ImageUrl, r.Capacity, r.Amenities,
                f.FloorNumber
            FROM Rooms r
            JOIN Floors f ON r.FloorID = f.FloorID
            ORDER BY f.FloorNumber, r.RoomNumber
            """
        )

    return success(rooms)


@app.route("/api/rooms/<room_number>", methods=["GET"])
def get_room_detail(room_number):
    if not login_required_api():
        return error("Not logged in", 401)

    if not guest_room_check(room_number):
        return error("Guest can only view their own room", 403)

    room = fetch_one(
        """
        SELECT r.RoomID, r.RoomNumber, r.Status, r.RoomType,
            r.PricePerNight, r.ImageUrl, r.Capacity, r.Amenities,
            f.FloorNumber
        FROM Rooms r
        JOIN Floors f ON r.FloorID = f.FloorID
        WHERE r.RoomNumber = ?
        """,
        (room_number,)
    )

    if not room:
        return error("Room not found", 404)

    sensors = fetch_all(
        """
        SELECT SensorID, SensorType, SensorName, Location, IsPhysical, Status
        FROM Sensors
        WHERE RoomID = ?
        ORDER BY SensorID
        """,
        (room["RoomID"],)
    )

    actuators = fetch_all(
        """
        SELECT ActuatorID, ActuatorType, ActuatorName, Location,
               CurrentStatus, PowerRating, IsPhysical
        FROM Actuators
        WHERE RoomID = ?
        ORDER BY ActuatorID
        """,
        (room["RoomID"],)
    )

    room["sensors"] = sensors
    room["actuators"] = actuators

    return success(room)


# =========================================================
# Sensor APIs
# =========================================================

@app.route("/api/sensors/latest", methods=["GET"])
def get_latest_sensor_readings():
    if not login_required_api():
        return error("Not logged in", 401)

    room_number = request.args.get("room")

    if current_role() == "Guest":
        room_number = get_guest_room_number()

    if room_number:
        readings = fetch_all(
            """
            SELECT r.RoomNumber,
                   s.SensorID,
                   s.SensorType,
                   s.SensorName,
                   sr.Value,
                   sr.Unit,
                   sr.Timestamp
            FROM SensorReadings sr
            JOIN Sensors s ON sr.SensorID = s.SensorID
            JOIN Rooms r ON s.RoomID = r.RoomID
            WHERE r.RoomNumber = ?
            AND sr.ReadingID = (
                SELECT MAX(sr2.ReadingID)
                FROM SensorReadings sr2
                WHERE sr2.SensorID = s.SensorID
            )
            ORDER BY s.SensorType
            """,
            (room_number,)
        )
    else:
        readings = fetch_all(
            """
            SELECT r.RoomNumber,
                   s.SensorID,
                   s.SensorType,
                   s.SensorName,
                   sr.Value,
                   sr.Unit,
                   sr.Timestamp
            FROM SensorReadings sr
            JOIN Sensors s ON sr.SensorID = s.SensorID
            JOIN Rooms r ON s.RoomID = r.RoomID
            WHERE sr.ReadingID = (
                SELECT MAX(sr2.ReadingID)
                FROM SensorReadings sr2
                WHERE sr2.SensorID = s.SensorID
            )
            ORDER BY r.RoomNumber, s.SensorType
            LIMIT 300
            """
        )

    return success(readings)


@app.route("/api/sensors/history", methods=["GET"])
def get_sensor_history():
    if not login_required_api():
        return error("Not logged in", 401)

    room_number = request.args.get("room", "101")
    sensor_type = request.args.get("type", "temperature")
    limit = request.args.get("limit", 50)

    if current_role() == "Guest":
        room_number = get_guest_room_number()

    try:
        limit = int(limit)
    except ValueError:
        limit = 50

    readings = fetch_all(
        """
        SELECT r.RoomNumber,
               s.SensorType,
               sr.Value,
               sr.Unit,
               sr.Timestamp
        FROM SensorReadings sr
        JOIN Sensors s ON sr.SensorID = s.SensorID
        JOIN Rooms r ON s.RoomID = r.RoomID
        WHERE r.RoomNumber = ?
        AND s.SensorType = ?
        ORDER BY sr.Timestamp DESC
        LIMIT ?
        """,
        (room_number, sensor_type, limit)
    )

    return success(readings)


# =========================================================
# Actuator APIs
# =========================================================

@app.route("/api/actuators/status", methods=["GET"])
def get_actuator_status():
    if not login_required_api():
        return error("Not logged in", 401)

    room_number = request.args.get("room")

    if current_role() == "Guest":
        room_number = get_guest_room_number()

    if room_number:
        actuators = fetch_all(
            """
            SELECT r.RoomNumber,
                   a.ActuatorID,
                   a.ActuatorType,
                   a.ActuatorName,
                   a.CurrentStatus,
                   a.PowerRating,
                   a.IsPhysical
            FROM Actuators a
            JOIN Rooms r ON a.RoomID = r.RoomID
            WHERE r.RoomNumber = ?
            ORDER BY a.ActuatorID
            """,
            (room_number,)
        )
    else:
        actuators = fetch_all(
            """
            SELECT r.RoomNumber,
                   a.ActuatorID,
                   a.ActuatorType,
                   a.ActuatorName,
                   a.CurrentStatus,
                   a.PowerRating,
                   a.IsPhysical
            FROM Actuators a
            JOIN Rooms r ON a.RoomID = r.RoomID
            ORDER BY r.RoomNumber, a.ActuatorID
            LIMIT 300
            """
        )

    return success(actuators)


@app.route("/api/actuators/control", methods=["POST"])
def control_actuator():
    if not login_required_api():
        return error("Not logged in", 401)

    data = request.get_json(force=True)

    if not data:
        return error("Missing JSON body")

    room_number = data.get("room")
    actuator_type = data.get("actuator")
    command = data.get("command")

    if not room_number or not actuator_type or not command:
        return error("room, actuator, and command are required")

    role = current_role()

    if role == "Guest":
        guest_room = get_guest_room_number()

        if str(room_number) != str(guest_room):
            return error("Guest can only control their own room", 403)

    if actuator_type == "smart_lock" and role != "Admin":
        return error("Only Admin can control smart lock", 403)

    command = command.upper()

    if command not in ["ON", "OFF", "LOCK", "UNLOCK", "OPEN", "CLOSE"]:
        return error("Invalid command")

    actuator = fetch_one(
        """
        SELECT a.ActuatorID, a.PowerRating
        FROM Actuators a
        JOIN Rooms r ON a.RoomID = r.RoomID
        WHERE r.RoomNumber = ?
        AND a.ActuatorType = ?
        """,
        (room_number, actuator_type)
    )

    if not actuator:
        return error("Actuator not found", 404)

    power_consumption = actuator["PowerRating"] if command in ["ON", "OPEN", "UNLOCK"] else 0
    on_time = 0
    energy = 0

    execute_query(
        """
        UPDATE Actuators
        SET CurrentStatus = ?
        WHERE ActuatorID = ?
        """,
        (command, actuator["ActuatorID"])
    )

    execute_query(
        """
        INSERT INTO ActuatorStatus
        (ActuatorID, Status, PowerConsumption, OnTime, Energy)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            actuator["ActuatorID"],
            command,
            power_consumption,
            on_time,
            energy
        )
    )

    try:
        publish_actuator_command(room_number, actuator_type, command)
    except Exception as e:
        print("[MQTT PUBLISH ERROR]", e)

    return success({
        "room": room_number,
        "actuator": actuator_type,
        "command": command
    }, "Actuator command accepted")


@app.route("/api/voice-control", methods=["POST"])
def voice_control():
    if not login_required_api():
        return error("Not logged in", 401)

    room_number = request.args.get("room") or "101"

    if "audio" not in request.files:
        return error("Missing audio file")

    audio_file = request.files["audio"]
    if audio_file.filename == "":
        return error("Empty audio file")

    # Import speech recognition and audio tools locally
    import speech_recognition as sr
    import os
    import audioread
    import wave

    temp_dir = BASE_DIR / "temp"
    temp_dir.mkdir(exist_ok=True)
    
    filename = audio_file.filename.lower()
    is_wav = filename.endswith('.wav') or audio_file.content_type == 'audio/wav'
    
    upload_path = temp_dir / ("temp_upload.wav" if is_wav else "temp_upload.bin")
    wav_path = temp_dir / "temp_voice.wav"
    audio_file.save(str(upload_path))

    if is_wav:
        if os.path.exists(wav_path):
            try: os.remove(wav_path)
            except: pass
        try:
            os.rename(str(upload_path), str(wav_path))
        except Exception as e:
            return error(f"Lỗi lưu trữ file WAV: {e}", 500)
    else:
        # Convert to WAV using audioread (Windows Media Foundation / CoreAudio decoders)
        try:
            with audioread.audio_open(str(upload_path)) as f:
                with wave.open(str(wav_path), 'wb') as out_wav:
                    out_wav.setnchannels(f.channels)
                    out_wav.setsampwidth(2) # 16-bit PCM
                    out_wav.setframerate(f.samplerate)
                    for buf in f:
                        out_wav.writeframes(buf)
        except Exception as e:
            import traceback
            traceback.print_exc()
            # Clean up files if decoding fails
            if os.path.exists(upload_path):
                try: os.remove(upload_path)
                except: pass
            return error(f"Lỗi giải mã âm thanh: {e}", 500)
        finally:
            # Decode is complete, remove the raw upload file
            if os.path.exists(upload_path):
                try: os.remove(upload_path)
                except: pass

    text = ""
    actuator_type = None
    command = None
    command_feedback = ""

    try:
        r = sr.Recognizer()
        with sr.AudioFile(str(wav_path)) as source:
            audio_data = r.record(source)
            
            # 1. Try Vietnamese (vi-VN)
            try:
                vi_text = r.recognize_google(audio_data, language="vi-VN")
                print("[Voice Recognition] vi-VN output:", vi_text)
                
                # Check for match in Vietnamese output
                clean_cmd = vi_text.lower().strip()
                if any(k in clean_cmd for k in ["bật đèn 1", "bật led 1", "turn on light 1", "turn on led 1", "bật đèn một", "bật led một", "turn on light one", "turn on led one"]):
                    actuator_type = "led1"
                    command = "ON"
                    command_feedback = "Đang bật Đèn 1..."
                    text = vi_text
                elif any(k in clean_cmd for k in ["tắt đèn 1", "tắt led 1", "turn off light 1", "turn off led 1", "tắt đèn một", "tắt led một", "turn off light one", "turn off led one"]):
                    actuator_type = "led1"
                    command = "OFF"
                    command_feedback = "Đang tắt Đèn 1..."
                    text = vi_text
                elif any(k in clean_cmd for k in ["bật đèn 2", "bật led 2", "turn on light 2", "turn on led 2", "bật đèn hai", "bật led hai", "turn on light two", "turn on led two"]):
                    actuator_type = "led2"
                    command = "ON"
                    command_feedback = "Đang bật Đèn 2..."
                    text = vi_text
                elif any(k in clean_cmd for k in ["tắt đèn 2", "tắt led 2", "turn off light 2", "turn off led 2", "tắt đèn hai", "tắt led hai", "turn off light two", "turn off led two"]):
                    actuator_type = "led2"
                    command = "OFF"
                    command_feedback = "Đang tắt Đèn 2..."
                    text = vi_text
                else:
                    text = vi_text
                    command_feedback = f"Không nhận diện được thiết bị trong câu lệnh: \"{vi_text}\""
            except sr.UnknownValueError:
                print("[Voice Recognition] vi-VN UnknownValueError, checking en-US")
                pass

            # 2. Try English (en-US) if command not matched yet
            if not command:
                try:
                    en_text = r.recognize_google(audio_data, language="en-US")
                    print("[Voice Recognition] en-US output:", en_text)
                    clean_cmd = en_text.lower().strip()
                    
                    if any(k in clean_cmd for k in ["bật đèn 1", "bật led 1", "turn on light 1", "turn on led 1", "bật đèn một", "bật led một", "turn on light one", "turn on led one"]):
                        actuator_type = "led1"
                        command = "ON"
                        command_feedback = "Đang bật Đèn 1..."
                        text = en_text
                    elif any(k in clean_cmd for k in ["tắt đèn 1", "tắt led 1", "turn off light 1", "turn off led 1", "tắt đèn một", "tắt led một", "turn off light one", "turn off led one"]):
                        actuator_type = "led1"
                        command = "OFF"
                        command_feedback = "Đang tắt Đèn 1..."
                        text = en_text
                    elif any(k in clean_cmd for k in ["bật đèn 2", "bật led 2", "turn on light 2", "turn on led 2", "bật đèn hai", "bật led hai", "turn on light two", "turn on led two"]):
                        actuator_type = "led2"
                        command = "ON"
                        command_feedback = "Đang bật Đèn 2..."
                        text = en_text
                    elif any(k in clean_cmd for k in ["tắt đèn 2", "tắt led 2", "turn off light 2", "turn off led 2", "tắt đèn hai", "tắt led hai", "turn off light two", "turn off led two"]):
                        actuator_type = "led2"
                        command = "OFF"
                        command_feedback = "Đang tắt Đèn 2..."
                        text = en_text
                    else:
                        if not text:
                            text = en_text
                            command_feedback = f"Không nhận diện được thiết bị trong câu lệnh: \"{en_text}\""
                except sr.UnknownValueError:
                    print("[Voice Recognition] en-US UnknownValueError")
                    if not text:
                        return error("Không hiểu giọng nói. Hãy nói to và rõ hơn.", 400)
    except sr.RequestError as e:
        return error(f"Lỗi dịch vụ giọng nói: {e}", 500)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return error(f"Lỗi xử lý file âm thanh: {e}", 500)
    finally:
        # Clean up WAV file
        if os.path.exists(wav_path):
            try:
                os.remove(wav_path)
            except Exception:
                pass

    if actuator_type and command:
        # Update database actuator state
        actuator = fetch_one(
            """
            SELECT a.ActuatorID, a.PowerRating
            FROM Actuators a
            JOIN Rooms r ON a.RoomID = r.RoomID
            WHERE r.RoomNumber = ?
            AND a.ActuatorType = ?
            """,
            (room_number, actuator_type)
        )
        if actuator:
            power_consumption = actuator["PowerRating"] if command == "ON" else 0
            execute_query(
                "UPDATE Actuators SET CurrentStatus = ? WHERE ActuatorID = ?",
                (command, actuator["ActuatorID"])
            )
            execute_query(
                """
                INSERT INTO ActuatorStatus
                (ActuatorID, Status, PowerConsumption, OnTime, Energy)
                VALUES (?, ?, ?, 0, 0)
                """,
                (actuator["ActuatorID"], command, power_consumption)
            )

        try:
            publish_actuator_command(room_number, actuator_type, command)
        except Exception as e:
            print("[MQTT PUBLISH ERROR in voice control]", e)

    return success(data={
        "text": text,
        "feedback": command_feedback,
        "actuator": actuator_type,
        "command": command
    })


@app.route("/expo")
def open_expo_link():
    return """
    <html>
    <head>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body {
                font-family: -apple-system, sans-serif;
                background-color: #0f172a;
                color: #ffffff;
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: center;
                height: 100vh;
                margin: 0;
                text-align: center;
                padding: 20px;
            }
            a {
                display: inline-block;
                background-color: #38bdf8;
                color: #ffffff;
                padding: 15px 30px;
                border-radius: 12px;
                text-decoration: none;
                font-weight: bold;
                font-size: 18px;
                margin-top: 20px;
                box-shadow: 0 4px 14px rgba(56, 189, 248, 0.4);
            }
        </style>
    </head>
    <body>
        <h2>Hotel Smart Room App</h2>
        <p>Bấm vào nút bên dưới để mở dự án trên Expo Go:</p>
        <a href="exp://fea36693eb1b92.lhr.life">MỞ EXPO GO</a>
    </body>
    </html>
    """


# =========================================================
# Analysis APIs
# =========================================================

@app.route("/api/analysis/summary", methods=["GET"])
def analysis_summary():
    if not login_required_api():
        return error("Not logged in", 401)

    room_number = request.args.get("room", "101")

    if current_role() == "Guest":
        room_number = get_guest_room_number()

    summary = fetch_all(
        """
        SELECT s.SensorType,
               MIN(sr.Value) AS MinValue,
               MAX(sr.Value) AS MaxValue,
               AVG(sr.Value) AS AvgValue,
               COUNT(sr.ReadingID) AS TotalReadings
        FROM SensorReadings sr
        JOIN Sensors s ON sr.SensorID = s.SensorID
        JOIN Rooms r ON s.RoomID = r.RoomID
        WHERE r.RoomNumber = ?
        GROUP BY s.SensorType
        ORDER BY s.SensorType
        """,
        (room_number,)
    )

    return success(summary)


@app.route("/api/analysis/energy", methods=["GET"])
def energy_analysis():
    if not login_required_api():
        return error("Not logged in", 401)

    room_number = request.args.get("room")

    if current_role() == "Guest":
        room_number = get_guest_room_number()

    if room_number:
        energy = fetch_all(
            """
            SELECT r.RoomNumber,
                   a.ActuatorType,
                   SUM(ast.Energy) AS TotalEnergyWh
            FROM ActuatorStatus ast
            JOIN Actuators a ON ast.ActuatorID = a.ActuatorID
            JOIN Rooms r ON a.RoomID = r.RoomID
            WHERE r.RoomNumber = ?
            GROUP BY r.RoomNumber, a.ActuatorType
            ORDER BY a.ActuatorType
            """,
            (room_number,)
        )
    else:
        energy = fetch_all(
            """
            SELECT f.FloorNumber,
                   SUM(ast.Energy) AS TotalEnergyWh
            FROM ActuatorStatus ast
            JOIN Actuators a ON ast.ActuatorID = a.ActuatorID
            JOIN Rooms r ON a.RoomID = r.RoomID
            JOIN Floors f ON r.FloorID = f.FloorID
            GROUP BY f.FloorNumber
            ORDER BY f.FloorNumber
            """
        )

    return success(energy)


# =========================================================
# Hotel Dashboard Summary APIs
# =========================================================

@app.route("/api/dashboard/summary", methods=["GET"])
def dashboard_summary():
    if not login_required_api():
        return error("Not logged in", 401)

    if not admin_or_staff_required():
        return error("Guest is not allowed to view global dashboard summary", 403)

    room_status = fetch_all(
        """
        SELECT Status, COUNT(*) AS Count
        FROM Rooms
        GROUP BY Status
        """
    )

    room_status_dict = {
        "Available": 0,
        "Occupied": 0,
        "Cleaning": 0,
        "Maintenance": 0
    }

    for item in room_status:
        room_status_dict[item["Status"]] = item["Count"]

    total_rooms = fetch_one("SELECT COUNT(*) AS Total FROM Rooms")
    total_sensors = fetch_one("SELECT COUNT(*) AS Total FROM Sensors")
    total_actuators = fetch_one("SELECT COUNT(*) AS Total FROM Actuators")

    active_alerts = fetch_one(
        """
        SELECT COUNT(*) AS Total
        FROM Alerts
        WHERE IsResolved = 0
        """
    )

    total_energy = fetch_one(
        """
        SELECT COALESCE(SUM(Energy), 0) AS TotalEnergy
        FROM ActuatorStatus
        """
    )

    physical_devices = fetch_one(
        """
        SELECT 
            (SELECT COUNT(*) FROM Sensors WHERE IsPhysical = 1) +
            (SELECT COUNT(*) FROM Actuators WHERE IsPhysical = 1)
            AS Total
        """
    )

    virtual_devices = fetch_one(
        """
        SELECT 
            (SELECT COUNT(*) FROM Sensors WHERE IsPhysical = 0) +
            (SELECT COUNT(*) FROM Actuators WHERE IsPhysical = 0)
            AS Total
        """
    )

    # Calculate revenue (USD to VND exchange rate: 25,000)
    revenue_row = fetch_one(
        """
        SELECT SUM(
            r.PricePerNight * CAST(
                MAX(1, julianday(COALESCE(b.CheckOut, datetime('now', 'localtime'))) - julianday(b.CheckIn))
                AS INTEGER
            )
        ) AS Total
        FROM Bookings b
        JOIN Rooms r ON b.RoomID = r.RoomID
        WHERE b.BookingStatus IN ('Active', 'Completed')
        """
    )
    usd_revenue = revenue_row["Total"] if revenue_row and revenue_row["Total"] else 0
    total_revenue_vnd = round(usd_revenue * 25000)

    # Calculate electric cost (Wh to kWh, rate: 2,500 đ / kWh)
    total_energy_wh = total_energy["TotalEnergy"] if total_energy and total_energy["TotalEnergy"] else 0
    total_electric_cost_vnd = round((total_energy_wh / 1000.0) * 2500)

    # Calculate active vs idle endpoints (using Actuators status)
    active_actuators_row = fetch_one(
        "SELECT COUNT(*) AS Total FROM Actuators WHERE CurrentStatus IN ('ON', 'OPEN', 'UNLOCK')"
    )
    active_endpoints = active_actuators_row["Total"] if active_actuators_row else 0

    idle_actuators_row = fetch_one(
        "SELECT COUNT(*) AS Total FROM Actuators WHERE CurrentStatus NOT IN ('ON', 'OPEN', 'UNLOCK')"
    )
    idle_endpoints = idle_actuators_row["Total"] if idle_actuators_row else 0

    data = {
        "total_rooms": total_rooms["Total"],
        "available_rooms": room_status_dict["Available"],
        "occupied_rooms": room_status_dict["Occupied"],
        "cleaning_rooms": room_status_dict["Cleaning"],
        "maintenance_rooms": room_status_dict["Maintenance"],
        "total_sensors": total_sensors["Total"],
        "total_actuators": total_actuators["Total"],
        "active_alerts": active_alerts["Total"],
        "total_energy_wh": round(total_energy_wh, 4),
        "physical_devices": physical_devices["Total"],
        "virtual_devices": virtual_devices["Total"],
        "total_revenue": total_revenue_vnd,
        "total_electric_cost": total_electric_cost_vnd,
        "active_endpoints": active_endpoints,
        "idle_endpoints": idle_endpoints
    }

    return success(data)


@app.route("/api/dashboard/rooms-by-floor", methods=["GET"])
def rooms_by_floor():
    if not login_required_api():
        return error("Not logged in", 401)

    if current_role() == "Guest":
        guest_room = get_guest_room_number()

        rows = fetch_all(
            """
            SELECT 
                f.FloorNumber,
                r.RoomID,
                r.RoomNumber,
                r.Status,
                r.RoomType
            FROM Rooms r
            JOIN Floors f ON r.FloorID = f.FloorID
            WHERE r.RoomNumber = ?
            ORDER BY f.FloorNumber, r.RoomNumber
            """,
            (guest_room,)
        )
    else:
        rows = fetch_all(
            """
            SELECT 
                f.FloorNumber,
                r.RoomID,
                r.RoomNumber,
                r.Status,
                r.RoomType
            FROM Rooms r
            JOIN Floors f ON r.FloorID = f.FloorID
            ORDER BY f.FloorNumber, r.RoomNumber
            """
        )

    floors = {}

    for row in rows:
        floor_number = row["FloorNumber"]

        if floor_number not in floors:
            floors[floor_number] = []

        floors[floor_number].append({
            "RoomID": row["RoomID"],
            "RoomNumber": row["RoomNumber"],
            "Status": row["Status"],
            "RoomType": row["RoomType"]
        })

    data = []

    for floor_number in sorted(floors.keys()):
        data.append({
            "FloorNumber": floor_number,
            "Rooms": floors[floor_number]
        })

    return success(data)


@app.route("/api/dashboard/energy-by-floor", methods=["GET"])
def energy_by_floor():
    if not login_required_api():
        return error("Not logged in", 401)

    if not admin_required():
        return error("Only Admin can view energy monitoring", 403)

    rows = fetch_all(
        """
        SELECT 
            f.FloorNumber,
            COALESCE(SUM(ast.Energy), 0) AS TotalEnergyWh
        FROM Floors f
        JOIN Rooms r ON f.FloorID = r.FloorID
        JOIN Actuators a ON r.RoomID = a.RoomID
        LEFT JOIN ActuatorStatus ast ON a.ActuatorID = ast.ActuatorID
        GROUP BY f.FloorNumber
        ORDER BY f.FloorNumber
        """
    )

    return success(rows)


@app.route("/api/dashboard/top-energy-rooms", methods=["GET"])
def top_energy_rooms():
    if not login_required_api():
        return error("Not logged in", 401)

    if not admin_required():
        return error("Only Admin can view top energy rooms", 403)

    limit = request.args.get("limit", 10)

    try:
        limit = int(limit)
    except ValueError:
        limit = 10

    rows = fetch_all(
        """
        SELECT 
            r.RoomNumber,
            f.FloorNumber,
            COALESCE(SUM(ast.Energy), 0) AS TotalEnergyWh
        FROM Rooms r
        JOIN Floors f ON r.FloorID = f.FloorID
        JOIN Actuators a ON r.RoomID = a.RoomID
        LEFT JOIN ActuatorStatus ast ON a.ActuatorID = ast.ActuatorID
        GROUP BY r.RoomID
        ORDER BY TotalEnergyWh DESC
        LIMIT ?
        """,
        (limit,)
    )

    return success(rows)


# =========================================================
# Alerts APIs
# =========================================================

@app.route("/api/alerts", methods=["GET"])
def get_alerts():
    if not login_required_api():
        return error("Not logged in", 401)

    if not staff_or_admin_required():
        return error("Guest is not allowed to view system alerts", 403)

    resolved = request.args.get("resolved")
    limit = request.args.get("limit", 50)

    try:
        limit = int(limit)
    except ValueError:
        limit = 50

    if resolved in ["0", "1"]:
        rows = fetch_all(
            """
            SELECT 
                al.AlertID,
                al.AlertType,
                al.Message,
                al.Severity,
                al.Timestamp,
                al.IsResolved,
                r.RoomNumber,
                s.SensorType
            FROM Alerts al
            LEFT JOIN Rooms r ON al.RoomID = r.RoomID
            LEFT JOIN Sensors s ON al.SensorID = s.SensorID
            WHERE al.IsResolved = ?
            ORDER BY al.Timestamp DESC
            LIMIT ?
            """,
            (int(resolved), limit)
        )
    else:
        rows = fetch_all(
            """
            SELECT 
                al.AlertID,
                al.AlertType,
                al.Message,
                al.Severity,
                al.Timestamp,
                al.IsResolved,
                r.RoomNumber,
                s.SensorType
            FROM Alerts al
            LEFT JOIN Rooms r ON al.RoomID = r.RoomID
            LEFT JOIN Sensors s ON al.SensorID = s.SensorID
            ORDER BY al.Timestamp DESC
            LIMIT ?
            """,
            (limit,)
        )

    return success(rows)


@app.route("/api/alerts/<int:alert_id>/resolve", methods=["POST"])
def resolve_alert(alert_id):
    if not login_required_api():
        return error("Not logged in", 401)

    if not admin_required():
        return error("Only Admin can resolve alerts", 403)

    alert = fetch_one(
        """
        SELECT AlertID
        FROM Alerts
        WHERE AlertID = ?
        """,
        (alert_id,)
    )

    if not alert:
        return error("Alert not found", 404)

    execute_query(
        """
        UPDATE Alerts
        SET IsResolved = 1
        WHERE AlertID = ?
        """,
        (alert_id,)
    )

    return success(message="Alert resolved successfully")


@app.route("/api/dashboard/recent-activity", methods=["GET"])
def recent_activity():
    if not login_required_api():
        return error("Not logged in", 401)

    if not admin_or_staff_required():
        return error("Guest is not allowed to view recent global activity", 403)

    recent_sensors = fetch_all(
        """
        SELECT 
            'sensor' AS ActivityType,
            r.RoomNumber,
            s.SensorType AS DeviceType,
            CAST(sr.Value AS TEXT) || ' ' || sr.Unit AS Detail,
            sr.Timestamp
        FROM SensorReadings sr
        JOIN Sensors s ON sr.SensorID = s.SensorID
        JOIN Rooms r ON s.RoomID = r.RoomID
        ORDER BY sr.Timestamp DESC
        LIMIT 10
        """
    )

    recent_actuators = fetch_all(
        """
        SELECT 
            'actuator' AS ActivityType,
            r.RoomNumber,
            a.ActuatorType AS DeviceType,
            ast.Status AS Detail,
            ast.Timestamp
        FROM ActuatorStatus ast
        JOIN Actuators a ON ast.ActuatorID = a.ActuatorID
        JOIN Rooms r ON a.RoomID = r.RoomID
        ORDER BY ast.Timestamp DESC
        LIMIT 10
        """
    )

    recent_alerts = fetch_all(
        """
        SELECT 
            'alert' AS ActivityType,
            r.RoomNumber,
            al.AlertType AS DeviceType,
            al.Message AS Detail,
            al.Timestamp
        FROM Alerts al
        LEFT JOIN Rooms r ON al.RoomID = r.RoomID
        ORDER BY al.Timestamp DESC
        LIMIT 10
        """
    )

    activities = recent_sensors + recent_actuators + recent_alerts

    activities.sort(
        key=lambda item: item["Timestamp"] if item["Timestamp"] else "",
        reverse=True
    )

    return success(activities[:20])

# =========================================================
# Guest Booking APIs
# =========================================================

@app.route("/api/booking/room-types", methods=["GET"])
def booking_room_types():
    if not login_required_api():
        return error("Not logged in", 401)

    rows = fetch_all(
        """
        SELECT 
            RoomType,
            MIN(PricePerNight) AS PricePerNight,
            MAX(Capacity) AS Capacity,
            MAX(ImageUrl) AS ImageUrl,
            MAX(Amenities) AS Amenities,
            COUNT(*) AS TotalRooms,
            SUM(CASE WHEN Status = 'Available' THEN 1 ELSE 0 END) AS AvailableRooms
        FROM Rooms
        GROUP BY RoomType
        ORDER BY PricePerNight
        """
    )

    return success(rows)


@app.route("/api/booking/available-rooms-by-type", methods=["GET"])
def available_rooms_by_type():
    if not login_required_api():
        return error("Not logged in", 401)

    room_type = request.args.get("type")

    if not room_type:
        return error("Room type is required")

    rows = fetch_all(
        """
        SELECT 
            r.RoomID,
            r.RoomNumber,
            r.RoomType,
            r.PricePerNight,
            r.Capacity,
            r.ImageUrl,
            r.Amenities,
            r.Status,
            f.FloorNumber
        FROM Rooms r
        JOIN Floors f ON r.FloorID = f.FloorID
        WHERE r.RoomType = ?
        AND r.Status = 'Available'
        ORDER BY f.FloorNumber, r.RoomNumber
        """,
        (room_type,)
    )

    return success(rows)


@app.route("/api/booking/create-by-type", methods=["POST"])
def create_booking_by_type():
    if not login_required_api():
        return error("Not logged in", 401)

    data = request.get_json()

    if not data:
        return error("Missing JSON body")

    room_type = data.get("room_type")
    check_in = data.get("check_in")
    check_out = data.get("check_out")

    if not room_type or not check_in or not check_out:
        return error("room_type, check_in, and check_out are required")

    if check_out <= check_in:
        return error("Check-out date must be after check-in date")

    room = fetch_one(
        """
        SELECT RoomID, RoomNumber, RoomType, PricePerNight
        FROM Rooms
        WHERE RoomType = ?
        AND Status = 'Available'
        ORDER BY RoomNumber
        LIMIT 1
        """,
        (room_type,)
    )

    if not room:
        return error("No available room for this room type", 400)

    full_name = data.get("full_name")
    email = data.get("email")
    phone = data.get("phone")
    notes = data.get("notes")

    # If guest details are provided, create guest profile or use existing by email
    if full_name and email:
        existing_guest = fetch_one("SELECT GuestID FROM Guests WHERE Email = ?", (email,))
        if existing_guest:
            guest_id = existing_guest["GuestID"]
            execute_query(
                "UPDATE Guests SET FullName = ?, Phone = ? WHERE GuestID = ?",
                (full_name, phone, guest_id)
            )
        else:
            guest_id = execute_query(
                """
                INSERT INTO Guests (FullName, Email, Phone)
                VALUES (?, ?, ?)
                """,
                (full_name, email, phone)
            )
    else:
        if current_role() == "Guest":
            guest_id = session.get("guest_id")
        else:
            guest_id = data.get("guest_id")

        if not guest_id:
            guest = fetch_one("SELECT GuestID FROM Guests ORDER BY GuestID LIMIT 1")
            guest_id = guest["GuestID"] if guest else None

    if not guest_id:
        return error("Guest information (Full Name and Email) is required", 400)

    booking_id = execute_query(
        """
        INSERT INTO Bookings (GuestID, RoomID, CheckIn, CheckOut, BookingStatus, Notes)
        VALUES (?, ?, ?, ?, 'Active', ?)
        """,
        (
            guest_id,
            room["RoomID"],
            check_in,
            check_out,
            notes
        )
    )

    execute_query(
        """
        UPDATE Rooms
        SET Status = 'Occupied'
        WHERE RoomID = ?
        """,
        (room["RoomID"],)
    )

    return success({
        "booking_id": booking_id,
        "room_number": room["RoomNumber"],
        "room_type": room["RoomType"],
        "price_per_night": room["PricePerNight"],
        "check_in": check_in,
        "check_out": check_out
    }, "Booking created successfully")


@app.route("/api/booking/my-bookings", methods=["GET"])
def my_bookings():
    if not login_required_api():
        return error("Not logged in", 401)

    if current_role() == "Guest":
        guest_id = session.get("guest_id")

        rows = fetch_all(
            """
            SELECT 
                b.BookingID,
                b.CheckIn,
                b.CheckOut,
                b.BookingStatus,
                b.Notes,
                r.RoomNumber,
                r.RoomType,
                r.PricePerNight,
                r.ImageUrl,
                r.Capacity,
                r.Amenities
            FROM Bookings b
            JOIN Rooms r ON b.RoomID = r.RoomID
            WHERE b.GuestID = ?
            ORDER BY b.CheckIn DESC
            """,
            (guest_id,)
        )
    else:
        rows = fetch_all(
            """
            SELECT 
                b.BookingID,
                b.CheckIn,
                b.CheckOut,
                b.BookingStatus,
                b.Notes,
                g.FullName AS GuestName,
                r.RoomNumber,
                r.RoomType,
                r.PricePerNight,
                r.ImageUrl,
                r.Capacity,
                r.Amenities
            FROM Bookings b
            JOIN Guests g ON b.GuestID = g.GuestID
            JOIN Rooms r ON b.RoomID = r.RoomID
            ORDER BY b.CheckIn DESC
            LIMIT 100
            """
        )

    return success(rows)


@app.route("/api/booking/<int:booking_id>/cancel", methods=["POST"])
def cancel_booking(booking_id):
    if not login_required_api():
        return error("Not logged in", 401)

    booking = fetch_one(
        """
        SELECT BookingID, RoomID, BookingStatus
        FROM Bookings
        WHERE BookingID = ?
        """,
        (booking_id,)
    )

    if not booking:
        return error("Booking not found", 404)

    if booking["BookingStatus"] == "Cancelled":
        return error("Booking is already cancelled", 400)

    # Cancel the booking
    execute_query(
        """
        UPDATE Bookings
        SET BookingStatus = 'Cancelled',
            CheckOut = datetime('now', 'localtime')
        WHERE BookingID = ?
        """,
        (booking_id,)
    )

    # Set room status back to Available
    execute_query(
        """
        UPDATE Rooms
        SET Status = 'Available'
        WHERE RoomID = ?
        """,
        (booking["RoomID"],)
    )

    return success(message="Booking cancelled successfully and room is set to Available")


@app.route("/api/booking/<int:booking_id>/delete", methods=["POST"])
def delete_booking(booking_id):
    if not login_required_api():
        return error("Not logged in", 401)

    if not admin_or_staff_required():
        return error("Only Admin or Staff can delete bookings", 403)

    booking = fetch_one(
        """
        SELECT BookingID, RoomID, BookingStatus
        FROM Bookings
        WHERE BookingID = ?
        """,
        (booking_id,)
    )

    if not booking:
        return error("Booking not found", 404)

    # If the deleted booking is active, release the room back to Available
    if booking["BookingStatus"] == "Active":
        execute_query(
            """
            UPDATE Rooms
            SET Status = 'Available'
            WHERE RoomID = ?
            """,
            (booking["RoomID"],)
        )

    # Permanently delete the booking
    execute_query(
        """
        DELETE FROM Bookings
        WHERE BookingID = ?
        """,
        (booking_id,)
    )

    return success(message="Booking permanently deleted successfully")


# =========================================================
# Main
# =========================================================

if __name__ == "__main__":
    start_mqtt_loop()
    app.run(host="0.0.0.0", debug=False, port=5000)