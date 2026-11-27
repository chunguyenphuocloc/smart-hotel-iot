-- =========================================================
-- IoT-Based Hotel Management System
-- Database Schema: hotel_iot_schema.sql
-- Target: SQLite
-- Scale: 10 floors, 200 rooms, 10 IoT nodes per room
-- =========================================================

PRAGMA foreign_keys = ON;

-- =========================================================
-- 1. Floors
-- Stores hotel floor information
-- =========================================================
CREATE TABLE IF NOT EXISTS Floors (
    FloorID INTEGER PRIMARY KEY AUTOINCREMENT,
    FloorNumber INTEGER NOT NULL UNIQUE,
    Description TEXT
);

-- =========================================================
-- 2. Rooms
-- Stores room information and maps rooms to floors
-- =========================================================
CREATE TABLE IF NOT EXISTS Rooms (
    RoomID INTEGER PRIMARY KEY AUTOINCREMENT,
    FloorID INTEGER NOT NULL,
    RoomNumber TEXT NOT NULL UNIQUE,
    Status TEXT NOT NULL DEFAULT 'Available',
    RoomType TEXT DEFAULT 'Standard',
    Description TEXT,

    FOREIGN KEY (FloorID) REFERENCES Floors(FloorID)
        ON DELETE CASCADE
        ON UPDATE CASCADE,

    CHECK (Status IN ('Available', 'Occupied', 'Cleaning', 'Maintenance'))
);

-- =========================================================
-- 3. Guests
-- Stores guest information
-- =========================================================
CREATE TABLE IF NOT EXISTS Guests (
    GuestID INTEGER PRIMARY KEY AUTOINCREMENT,
    FullName TEXT NOT NULL,
    Email TEXT UNIQUE,
    Phone TEXT,
    IdentificationNo TEXT,
    CreatedAt DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- =========================================================
-- 4. Staff
-- Stores hotel staff information
-- =========================================================
CREATE TABLE IF NOT EXISTS Staff (
    StaffID INTEGER PRIMARY KEY AUTOINCREMENT,
    FullName TEXT NOT NULL,
    Email TEXT UNIQUE,
    Phone TEXT,
    Position TEXT,
    CreatedAt DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- =========================================================
-- 5. Bookings
-- Links guests to specific rooms
-- =========================================================
CREATE TABLE IF NOT EXISTS Bookings (
    BookingID INTEGER PRIMARY KEY AUTOINCREMENT,
    GuestID INTEGER NOT NULL,
    RoomID INTEGER NOT NULL,
    CheckIn DATETIME NOT NULL,
    CheckOut DATETIME,
    BookingStatus TEXT NOT NULL DEFAULT 'Active',

    FOREIGN KEY (GuestID) REFERENCES Guests(GuestID)
        ON DELETE CASCADE
        ON UPDATE CASCADE,

    FOREIGN KEY (RoomID) REFERENCES Rooms(RoomID)
        ON DELETE CASCADE
        ON UPDATE CASCADE,

    CHECK (BookingStatus IN ('Active', 'Completed', 'Cancelled'))
);

-- =========================================================
-- 6. Sensors
-- Inventory of all sensors
-- Example:
-- temperature, humidity, light, motion, smoke, door, power
-- =========================================================
CREATE TABLE IF NOT EXISTS Sensors (
    SensorID INTEGER PRIMARY KEY AUTOINCREMENT,
    RoomID INTEGER NOT NULL,
    SensorType TEXT NOT NULL,
    SensorName TEXT NOT NULL,
    Location TEXT,
    IsPhysical INTEGER NOT NULL DEFAULT 0,
    Status TEXT NOT NULL DEFAULT 'Active',
    CreatedAt DATETIME DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (RoomID) REFERENCES Rooms(RoomID)
        ON DELETE CASCADE
        ON UPDATE CASCADE,

    CHECK (IsPhysical IN (0, 1)),
    CHECK (Status IN ('Active', 'Inactive', 'Error'))
);

-- =========================================================
-- 7. Actuators
-- Inventory of all actuators
-- Example:
-- led1, led2, ac, smart_lock, alarm, curtain
-- =========================================================
CREATE TABLE IF NOT EXISTS Actuators (
    ActuatorID INTEGER PRIMARY KEY AUTOINCREMENT,
    RoomID INTEGER NOT NULL,
    ActuatorType TEXT NOT NULL,
    ActuatorName TEXT NOT NULL,
    Location TEXT,
    CurrentStatus TEXT NOT NULL DEFAULT 'OFF',
    PowerRating FLOAT NOT NULL DEFAULT 0,
    IsPhysical INTEGER NOT NULL DEFAULT 0,
    CreatedAt DATETIME DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (RoomID) REFERENCES Rooms(RoomID)
        ON DELETE CASCADE
        ON UPDATE CASCADE,

    CHECK (IsPhysical IN (0, 1))
);

-- =========================================================
-- 8. SensorReadings
-- High-frequency time-series sensor data
-- =========================================================
CREATE TABLE IF NOT EXISTS SensorReadings (
    ReadingID INTEGER PRIMARY KEY AUTOINCREMENT,
    SensorID INTEGER NOT NULL,
    Timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    Value FLOAT NOT NULL,
    Unit TEXT NOT NULL,

    FOREIGN KEY (SensorID) REFERENCES Sensors(SensorID)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

-- =========================================================
-- 9. ActuatorStatus
-- Logs actuator status changes and power consumption
-- Energy = PowerConsumption * OnTime
-- =========================================================
CREATE TABLE IF NOT EXISTS ActuatorStatus (
    StatusID INTEGER PRIMARY KEY AUTOINCREMENT,
    ActuatorID INTEGER NOT NULL,
    Timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    Status TEXT NOT NULL,
    PowerConsumption FLOAT NOT NULL DEFAULT 0,
    OnTime FLOAT DEFAULT 0,
    Energy FLOAT DEFAULT 0,

    FOREIGN KEY (ActuatorID) REFERENCES Actuators(ActuatorID)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

-- =========================================================
-- 10. Users
-- Login accounts for Admin, Staff, and Guests
-- Password must be hashed using bcrypt in Flask backend
-- =========================================================
CREATE TABLE IF NOT EXISTS Users (
    UserID INTEGER PRIMARY KEY AUTOINCREMENT,
    Username TEXT NOT NULL UNIQUE,
    Email TEXT NOT NULL UNIQUE,
    PasswordHash TEXT NOT NULL,
    Role TEXT NOT NULL,
    GuestID INTEGER,
    StaffID INTEGER,
    CreatedAt DATETIME DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (GuestID) REFERENCES Guests(GuestID)
        ON DELETE SET NULL
        ON UPDATE CASCADE,

    FOREIGN KEY (StaffID) REFERENCES Staff(StaffID)
        ON DELETE SET NULL
        ON UPDATE CASCADE,

    CHECK (Role IN ('Admin', 'Staff', 'Guest'))
);

-- =========================================================
-- 11. UserSessions
-- Stores login/logout session logs
-- =========================================================
CREATE TABLE IF NOT EXISTS UserSessions (
    SessionID INTEGER PRIMARY KEY AUTOINCREMENT,
    UserID INTEGER NOT NULL,
    LoginTime DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    LogoutTime DATETIME,
    SessionDuration FLOAT,
    IPAddress TEXT,
    UserAgent TEXT,

    FOREIGN KEY (UserID) REFERENCES Users(UserID)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

-- =========================================================
-- 12. Alerts
-- Stores system alerts such as smoke, motion, device error
-- =========================================================
CREATE TABLE IF NOT EXISTS Alerts (
    AlertID INTEGER PRIMARY KEY AUTOINCREMENT,
    RoomID INTEGER,
    SensorID INTEGER,
    AlertType TEXT NOT NULL,
    Message TEXT NOT NULL,
    Severity TEXT NOT NULL DEFAULT 'Medium',
    Timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    IsResolved INTEGER NOT NULL DEFAULT 0,

    FOREIGN KEY (RoomID) REFERENCES Rooms(RoomID)
        ON DELETE SET NULL
        ON UPDATE CASCADE,

    FOREIGN KEY (SensorID) REFERENCES Sensors(SensorID)
        ON DELETE SET NULL
        ON UPDATE CASCADE,

    CHECK (Severity IN ('Low', 'Medium', 'High', 'Critical')),
    CHECK (IsResolved IN (0, 1))
);

-- =========================================================
-- Indexes for faster query performance
-- =========================================================

CREATE INDEX IF NOT EXISTS idx_rooms_floor
ON Rooms(FloorID);

CREATE INDEX IF NOT EXISTS idx_sensors_room
ON Sensors(RoomID);

CREATE INDEX IF NOT EXISTS idx_actuators_room
ON Actuators(RoomID);

CREATE INDEX IF NOT EXISTS idx_sensor_readings_sensor_time
ON SensorReadings(SensorID, Timestamp);

CREATE INDEX IF NOT EXISTS idx_actuator_status_actuator_time
ON ActuatorStatus(ActuatorID, Timestamp);

CREATE INDEX IF NOT EXISTS idx_bookings_room
ON Bookings(RoomID);

CREATE INDEX IF NOT EXISTS idx_bookings_guest
ON Bookings(GuestID);

CREATE INDEX IF NOT EXISTS idx_users_role
ON Users(Role);

CREATE INDEX IF NOT EXISTS idx_alerts_room
ON Alerts(RoomID);

-- =========================================================
-- End of schema
-- =========================================================    