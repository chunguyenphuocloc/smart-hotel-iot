# BÁO CÁO ĐỒ ÁN: HỆ THỐNG QUẢN LÝ KHÁCH SẠN THÔNG MINH TÍCH HỢP IOT (LỘC HOTEL)

Hệ thống quản lý khách sạn thông minh tích hợp IoT (**Lộc Hotel**) là một giải pháp toàn diện kết hợp giữa phần cứng vi điều khiển vật lý, điện toán đám mây, ứng dụng di động cho khách hàng và trang quản trị trung tâm dành cho người vận hành. 

Hệ thống cho phép giám sát thông số môi trường theo thời gian thực (nhiệt độ, độ ẩm, ánh sáng, khói), điều khiển thiết bị điện (đèn, quạt, điều hòa, khóa cửa) từ xa bằng tay hoặc bằng giọng nói thông qua trí tuệ nhân tạo (AI Speech Recognition).

---

## 1. Kiến Trúc Tổng Quan Hệ Thống (System Architecture)

Hệ thống được thiết kế theo mô hình 4 tầng tiêu chuẩn của một hệ thống IoT:

```mermaid
graph TD
    subgraph "Tầng Thiết Bị (Physical & Simulators)"
        ESP[ESP8266 Physical Nodes]
        SIM[Python IoT Simulator]
    end

    subgraph "Tầng Truyền Thông (MQTT Cloud)"
        Broker[Shiftr.io Secure MQTT Broker <br> Port 8883 SSL/TLS / WSS]
    end

    subgraph "Tầng Dịch Vụ (Backend Service)"
        Flask[Flask API Server]
        SQLite[(SQLite Database <br> hotel_iot.db)]
        Speech[Speech Recognition Service]
    end

    subgraph "Tầng Ứng Dụng (User Interfaces)"
        Web[Web Dashboard Admin <br> Luxury White & Gold]
        Mobile[React Native Mobile App <br> Guest Voice Control]
    end

    %% Data Flow Connections
    ESP -->|Publish Sensor Data & Status <br> SSL/TLS 8883| Broker
    SIM -->|Publish Sensor Data & Status| Broker
    Broker -->|Subscribe Commands| ESP
    Broker -->|Subscribe Commands| SIM
    
    Flask -->|MQTT Client Loop <br> Subscribe & Insert| Broker
    Flask -->|Query / Insert / Update| SQLite
    
    Web -->|HTTP REST APIs <br> JSON| Flask
    Mobile -->|WebSocket MQTT <br> Real-time status| Broker
    Mobile -->|HTTP REST API <br> Voice Upload| Flask
    Flask -->|Voice Parsing API| Speech
```

### Chi tiết luồng dữ liệu (Data Flow):
1. **Luồng lên (Sensor Data Upload)**: Các cảm biến vật lý (DHT11, LDR, PIR) kết nối với chip ESP8266 đo đạc thông số mỗi 5 giây, đóng gói thành chuỗi JSON và gửi lên Cloud MQTT Broker (Shiftr.io) qua cổng bảo mật 8883. Flask Backend lắng nghe và lưu trữ lịch sử vào cơ sở dữ liệu SQLite (`hotel_iot.db`).
2. **Luồng điều khiển bằng tay (Manual Control)**:
   * **Từ Web Dashboard**: Người dùng bấm nút toggled trên Web $\rightarrow$ gửi yêu cầu HTTP POST tới Flask API $\rightarrow$ Flask kết nối gửi lệnh điều khiển xuống topic `/cmd` của MQTT $\rightarrow$ Mạch ESP8266 nhận lệnh qua callback và đóng ngắt Relay vật lý tương ứng $\rightarrow$ ESP8266 gửi xác nhận trạng thái mới về topic `/status` để lưu vào DB và đồng bộ ứng dụng.
   * **Từ Mobile App**: Ứng dụng kết nối trực tiếp tới MQTT Broker qua giao thức WebSocket bảo mật (`wss://`), cho phép đóng/ngắt các relay trực tiếp với độ trễ cực thấp (< 50ms).
3. **Luồng trợ lý giọng nói (AI Voice Control)**: Khách hàng giữ nút ghi âm trên ứng dụng di động $\rightarrow$ file âm thanh định dạng `.wav` được gửi lên Flask Backend qua REST API $\rightarrow$ Flask gọi công cụ Speech Recognition phân tích cú pháp (ví dụ: *"bật đèn phòng 101"*) $\rightarrow$ Chuyển đổi thành lệnh MQTT và thực thi hành động vật lý trên mạch tương ứng.

---

## 2. Thiết Kế Cơ Sở Dữ Liệu (Database Schema)

Cơ sở dữ liệu của dự án sử dụng hệ quản trị cơ sở dữ liệu **SQLite**, được thiết kế tối ưu với cấu trúc chuẩn hóa cao nhằm lưu trữ thông tin khách sạn, lượt đặt phòng, thiết bị IoT và lịch sử cảm biến:

### Sơ đồ quan hệ thực thể (ERD):

```mermaid
erDiagram
    Floors ||--o{ Rooms : "chứa"
    Rooms ||--o{ Bookings : "được đặt"
    Rooms ||--o{ Sensors : "quản lý"
    Rooms ||--o{ Actuators : "điều khiển"
    Rooms ||--o{ Alerts : "phát sinh"
    Guests ||--o{ Bookings : "tạo"
    Guests ||--o| Users : "liên kết"
    Staff ||--o| Users : "liên kết"
    Sensors ||--o{ SensorReadings : "ghi log"
    Actuators ||--o{ ActuatorStatus : "ghi log"
    Users ||--o{ UserSessions : "đăng nhập"

    Floors {
        INTEGER FloorID PK
        INTEGER FloorNumber UK
        TEXT Description
    }
    Rooms {
        INTEGER RoomID PK
        INTEGER FloorID FK
        TEXT RoomNumber UK
        TEXT Status "Available/Occupied/Cleaning/Maintenance"
        TEXT RoomType "Standard/Deluxe/VIP"
        TEXT Description
    }
    Guests {
        INTEGER GuestID PK
        TEXT FullName
        TEXT Email UK
        TEXT Phone
        TEXT IdentificationNo
        DATETIME CreatedAt
    }
    Bookings {
        INTEGER BookingID PK
        INTEGER GuestID FK
        INTEGER RoomID FK
        DATETIME CheckIn
        DATETIME CheckOut
        TEXT BookingStatus "Active/Completed/Cancelled"
    }
    Sensors {
        INTEGER SensorID PK
        INTEGER RoomID FK
        TEXT SensorType "temperature/humidity/light/motion/smoke/door/power"
        TEXT SensorName
        TEXT Location
        INTEGER IsPhysical "0=Simulated, 1=Physical"
        TEXT Status "Active/Inactive/Error"
    }
    Actuators {
        INTEGER ActuatorID PK
        INTEGER RoomID FK
        TEXT ActuatorType "led1/led2/ac/smart_lock/alarm/curtain"
        TEXT ActuatorName
        TEXT Location
        TEXT CurrentStatus "ON/OFF"
        FLOAT PowerRating
        INTEGER IsPhysical "0=Simulated, 1=Physical"
    }
    SensorReadings {
        INTEGER ReadingID PK
        INTEGER SensorID FK
        DATETIME Timestamp
        FLOAT Value
        TEXT Unit
    }
    ActuatorStatus {
        INTEGER StatusID PK
        INTEGER ActuatorID FK
        DATETIME Timestamp
        TEXT Status
        FLOAT PowerConsumption
        FLOAT OnTime
        FLOAT Energy
    }
    Users {
        INTEGER UserID PK
        TEXT Username UK
        TEXT Email UK
        TEXT PasswordHash
        TEXT Role "Admin/Staff/Guest"
        INTEGER GuestID FK
        INTEGER StaffID FK
    }
```

---

## 3. Danh Sách Giao Thức MQTT (MQTT Topics & Payload)

Để các thiết bị IoT vật lý, chương trình giả lập và máy chủ dịch vụ giao tiếp thống nhất với nhau, hệ thống định nghĩa một tập hợp các Topic MQTT phân tầng rõ ràng theo định dạng `hotel/floor<N>/room<M>/...`:

### 3.1. Dữ liệu cảm biến (Sensors Publish)
Các mạch IoT tự động đo đạc định kỳ mỗi 5 giây và gửi bản tin JSON lên các Topic tương ứng:

| Thiết bị cảm biến | MQTT Topic | Định dạng Payload JSON | Đơn vị |
| :--- | :--- | :--- | :--- |
| **Nhiệt độ (DHT11)** | `hotel/floor1/room101/sensors/temperature` | `{"value": 27.5, "unit": "C"}` | °C |
| **Độ ẩm (DHT11)** | `hotel/floor1/room101/sensors/humidity` | `{"value": 62.0, "unit": "%"}` | % |
| **Cường độ sáng (LDR)** | `hotel/floor1/room101/sensors/light` | `{"value": 340, "unit": "lux"}` | lux |
| **Cảm biến chuyển động (PIR)** | `hotel/floor1/room101/sensors/motion` | `{"value": 1, "unit": "state"}` | 0 / 1 |
| **Cảm biến khói (MQ-2)** | `hotel/floor1/room101/sensors/smoke` | `{"value": 12.0, "unit": "ppm"}` | ppm |

### 3.2. Điều khiển & Phản hồi thiết bị (Actuators Command/Status)
Lệnh điều khiển thiết bị được truyền nhận qua cơ chế bắt tay 2 bước:

1. **Lệnh từ Web/App gửi xuống (CMD)**:
   * **Topic**: `hotel/floor1/room101/actuators/led1/cmd`
   * **Payload**: `{"command": "ON"}` hoặc `{"command": "OFF"}`
2. **Trạng thái mạch phản hồi lên (Status)**:
   * **Topic**: `hotel/floor1/room101/actuators/led1/status`
   * **Payload**: `{"status": "ON", "power": 15.0, "on_time": 5}`
     *(Trong đó `power` là công suất thiết bị Wh, `on_time` là thời gian bật trong chu kỳ để tính toán điện năng tiêu thụ).*

---

## 4. Thiết Kế Chi Tiết Các Thành Phần Phần Mềm

### 4.1. Trang Quản Trị Trung Tâm (Web Dashboard Overview & Rooms)
* **Giao diện & Mỹ thuật**: Thiết kế theo xu hướng hiện đại của Dribbble, sử dụng tông màu chủ đạo **Trắng ngọc trai & Vàng Gold sang trọng**, mang đậm dấu ấn thương hiệu **Lộc Hotel**.
* **Bố cục (Layout)**:
  * Cột hẹp bên trái chứa menu biểu tượng dọc (Left Icon Sidebar - rộng `w-20`) tối giản diện tích hiển thị.
  * Cột trên cùng chứa thanh tìm kiếm thông minh và thẻ định danh tài khoản.
  * Bố cục lưới chia tỉ lệ **2/3** (hiển thị hình ảnh phòng khách sạn tiêu điểm, biểu đồ tiêu thụ điện thời gian thực, sơ đồ tầng) và **1/3** (thống kê tài chính nhanh, biểu đồ trạng thái phòng hình doughnut, danh sách thiết bị IoT).
* **Các trang chức năng**:
  * **Dashboard**: Tổng quan hoạt động của toàn bộ khách sạn.
  * **Rooms Page**: Sơ đồ tầng trực quan hỗ trợ phân loại màu sắc phòng (Xanh lá: Còn trống, Vàng Gold: Đang bận, Xanh dương: Đang dọn, Đỏ: Bảo trì). Khi click vào một phòng, hệ thống lập tức mở chi tiết IoT của phòng đó.
  * **Room Detail**: Giám sát chi tiết các chỉ số cảm biến và công tắc điều khiển Relay, biểu đồ xu hướng nhiệt độ.
  * **Booking & Energy**: Quản lý lịch đặt phòng của khách và giám sát điện năng tiêu thụ.

### 4.2. Ứng Dụng Di Động Dành Cho Khách Hàng (Mobile App)
* **Công nghệ phát triển**: Viết bằng framework **React Native (Expo)**, hoạt động đa nền tảng tốt trên cả iOS và Android.
* **Đồng bộ thời gian thực**: Kết nối trực tiếp tới MQTT qua Websocket bảo mật (`wss://`), giúp phản hồi bật/tắt thiết bị tức thì mà không cần tải lại trang.
* **Trợ lý giọng nói (AI Voice Assistant)**: 
  * Khách hàng bấm giữ nút ghi âm để ra lệnh. Ứng dụng ghi âm giọng nói thành file `.wav` bằng thư viện `expo-av`.
  * File được truyền lên API của server Flask. Server sử dụng thư viện nhận diện giọng nói `SpeechRecognition` với mô hình xử lý ngôn ngữ tự nhiên để trích xuất các từ khóa hành động (*bật, tắt*) và tên thiết bị (*đèn trần, đèn ngủ, điều hòa*), từ đó xuất lệnh điều khiển chính xác.

---

## 5. Thiết Kế Mạch Phần Cứng IoT Vật Lý (ESP8266 Node)

Mạch phần cứng vật lý được xây dựng dựa trên vi điều khiển **ESP8266 (NodeMCU)**, giao tiếp trực tiếp với các khối cảm biến và rơ-le chấp hành thông qua PCB tự thiết kế:

### 5.1. Sơ đồ đấu nối chân (Pin Mapping):
* **Cảm biến DHT11 (Nhiệt độ & Độ ẩm)**: Kết nối với chân kỹ thuật số **`D6`**.
* **Cảm biến ánh sáng (LDR)**: Đấu nối vào chân đọc tương tự (Analog) **`A0`** để trả về giá trị cường độ sáng từ 0 đến 1024.
* **Cảm biến chuyển động (PIR)**: Kết nối với chân kỹ thuật số **`D8`** nhằm phát hiện chuyển động xâm nhập.
* **Khối điều khiển thiết bị (Relays)**:
  * **Relay 1 (Đèn trần - `led1`)**: Kết nối chân đầu ra kỹ thuật số **`D0`**.
  * **Relay 2 (Đèn ngủ - `led2`)**: Kết nối chân đầu ra kỹ thuật số **`D3`**.

### 5.2. Bảo mật truyền thông phần cứng:
Để đảm bảo an toàn thông tin, tránh bị hacker can thiệp tắt/mở thiết bị phòng khách sạn, mạch ESP8266 kết nối với máy chủ Broker qua giao thức **Secure MQTT (MQTTS - Cổng 8883 SSL/TLS)**. 
Code nạp được nhúng chứng chỉ bảo mật của **Let's Encrypt** (`ISRG Root X1` và trung gian `R12`), mã hóa toàn bộ dữ liệu cảm biến và lệnh điều khiển trên đường truyền internet.

---

## 6. Hướng Dẫn Vận Hành Hệ Thống Demo

1. **Khởi động Server trung tâm**:
   Mở Terminal tại thư mục dự án và chạy lệnh:
   ```cmd
   python start_dev.py
   ```
   *Terminal sẽ sinh mã QR cho ứng dụng di động và hiển thị link Tunnel API của Flask.*
2. **Khởi chạy mạch thật**:
   Cắm nguồn cho các mạch ESP8266 (từ phòng 101 đến 106). Các mạch sẽ tự động kết nối Wi-Fi, kết nối MQTTS và đẩy dữ liệu lên hệ thống.
3. **Chạy thêm mạch ảo (Simulator)**:
   Nếu cần mô phỏng thêm dữ liệu của các phòng còn lại để chạy kiểm thử số lượng lớn, mở một Terminal mới và chạy:
   ```cmd
   python simulator/hotel_simulator.py
   ```
4. **Vào giao diện Web & App**:
   * Truy cập trình duyệt máy tính: `http://127.0.0.1:5000` để vào Web.
   * Dùng điện thoại quét mã QR trên màn hình CMD để mở ứng dụng di động điều khiển và thử giọng nói.
