#include "secrets.example.h"
#include <ESP8266WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <DHT.h>
#include <time.h>

// =========================
// WiFi Configuration
// =========================
const char* WIFI_SSID = SECRET_WIFI_SSID;
const char* WIFI_PASSWORD = SECRET_WIFI_PASSWORD;

// =========================
// Room Configuration (Change this for each board)
// =========================
#define ROOM_NUMBER "106"     // e.g., "101", "102", "103", "104"
#define FLOOR_NUMBER "floor1"  // e.g., "floor1" for room 101-104

// =========================
// Shiftr Secure MQTT Configuration (Port 8883 SSL/TLS)
// =========================
const char* MQTT_BROKER = SECRET_MQTT_BROKER;
const int MQTT_PORT = 8883;
const char* MQTT_USERNAME = SECRET_MQTT_USERNAME;
const char* MQTT_PASSWORD = SECRET_MQTT_PASSWORD;

// Global String objects to hold dynamically constructed topics
String client_id;
String topic_temp;
String topic_humi;
String topic_light;
String topic_motion;
String topic_ctrl_led1;
String topic_ctrl_led2;
String topic_stat_led1;
String topic_stat_led2;

// =========================
// PIN MAP theo PCB của bạn
// =========================
#define RELAY1_PIN D0
#define RELAY2_PIN D3
#define DHTPIN D6
#define DHTTYPE DHT11
#define LIGHT_PIN D7
#define PIR_PIN D8
#define ADC_PIN A0

const int RELAY_ON = HIGH;
const int RELAY_OFF = LOW;

// =========================
// Let's Encrypt certificates (R12 intermediate & ISRG Root X1)
// =========================
const char* ca_cert = R"EOF(
-----BEGIN CERTIFICATE-----
MIIFBjCCAu6gAwIBAgIRAMISMktwqbSRcdxA9+KFJjwwDQYJKoZIhvcNAQELBQAw
TzELMAkGA1UEBhMCVVMxKTAnBgNVBAoTIEludGVybmV0IFNlY3VyaXR5IFJlc2Vh
cmNoIEdyb3VwMRUwEwYDVQQDEwxJU1JHIFJvb3QgWDEwHhcNMjQwMzEzMDAwMDAw
WhcNMjcwMzEyMjM1OTU5WjAzMQswCQYDVQQGEwJVUzEWMBQGA1UEChMNTGV0J3Mg
RW5jcnlwdDEMMAoGA1UEAxMDUjEyMIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIB
CgKCAQEA2pgodK2+lP474B7i5Ut1qywSf+2nAzJ+Npfs6DGPpRONC5kuHs0BUT1M
5ShuCVUxqqUiXXL0LQfCTUA83wEjuXg39RplMjTmhnGdBO+ECFu9AhqZ66YBAJpz
kG2Pogeg0JfT2kVhgTU9FPnEwF9q3AuWGrCf4yrqvSrWmMebcas7dA8827JgvlpL
Thjp2ypzXIlhZZ7+7Tymy05v5J75AEaz/xlNKmOzjmbGGIVwx1Blbzt05UiDDwhY
XS0jnV6j/ujbAKHS9OMZTfLuevYnnuXNnC2i8n+cF63vEzc50bTILEHWhsDp7CH4
WRt/uTp8n1wBnWIEwii9Cq08yhDsGwIDAQABo4H4MIH1MA4GA1UdDwEB/wQEAwIB
hjAdBgNVHSUEFjAUBggrBgEFBQcDAgYIKwYBBQUHAwEwEgYDVR0TAQH/BAgwBgEB
/wIBADAdBgNVHQ4EFgQUALUp8i2ObzHom0yteD763OkM0dIwHwYDVR0jBBgwFoAU
ebRZ5nu25eQBc4AIiMgaWPbpm24wMgYIKwYBBQUHAQEEJjAkMCIGCCsGAQUFBzAC
hhZodHRwOi8veDEuaS5sZW5jci5vcmcvMBMGA1UdIAQMMAowCAYGZ4EMAQIBMCcG
A1UdHwQgMB4wHKAaoBiGFmh0dHA6Ly94MS5jLmxlbmNyLm9yZy8wDQYJKoZIhvcN
AQELBQADggIBAI910AnPanZIZTKS3rVEyIV29BWEjAK/duuz8eL5boSoVpHhkkv3
4eoAeEiPdZLj5EZ7G2ArIK+gzhTlRQ1q4FKGpPPaFBSpqV/xbUb5UlAXQOnkHn3m
FVj+qYv87/WeY+Bm4sN3Ox8BhyaU7UAQ3LeZ7N1X01xxQe4wIAAE3JVLUCiHmZL+
qoCUtgYIFPgcg350QMUIWgxPXNGEncT921ne7nluI02V8pLUmClqXOsCwULw+PVO
ZCB7qOMxxMBoCUeL2Ll4oMpOSr5pJCpLN3tRA2s6P1KLs9TSrVhOk+7LX28NMUlI
usQ/nxLJID0RhAeFtPjyOCOscQBA53+NRjSCak7P4A5jX7ppmkcJECL+S0i3kXVU
y5Me5BbrU8973jZNv/ax6+ZK6TM8jWmimL6of6OrX7ZU6E2WqazzsFrLG3o2kySb
zlhSgJ81Cl4tv3SbYiYXnJExKQvzf83DYotox3f0fwv7xln1A2ZLplCb0O+l/AK0
YE0DS2FPxSAHi0iwMfW2nNHJrXcY3LLHD77gRgje4Eveubi2xxa+Nmk/hmhLdIET
iVDFanoCrMVIpQ59XWHkzdFmoHXHBV7oibVjGSO7ULSQ7MJ1Nz51phuDJSgAIU7A
0zrLnOrAj/dfrlEWRhCvAgbuwLZX1A2sjNjXoPOHbsPiy+lO1KF8/XY7
-----END CERTIFICATE-----
-----BEGIN CERTIFICATE-----
MIIFazCCA1OgAwIBAgIRAIIQz7DSQONZRGPgu2OCiwAwDQYJKoZIhvcNAQELBQAw
TzELMAkGA1UEBhMCVVMxKTAnBgNVBAoTIEludGVybmV0IFNlY3VyaXR5IFJlc2Vh
cmNoIEdyb3VwMRUwEwYDVQQDEwxJU1JHIFJvb3QgWDEwHhcNMTUwNjA0MTEwNDM4
WhcNMzUwNjA0MTEwNDM4WjBPMQswCQYDVQQGEwJVUzEpMCcGA1UEChMgSW50ZXJu
ZXQgU2VjdXJpdHkgUmVzZWFyY2ggR3JvdXAxFTATBgNVBAMTDElTUkcgUm9vdCBY
MTCCAiIwDQYJKoZIhvcNAQEBBQADggIPADCCAgoCggIBAK3oJHP0FDfzm54rVygc
h77ct984kIxuPOZXoHj3dcKi/vVqbvYATyjb3miGbESTtrFj/RQSa78f0uoxmyF+
0TM8ukj13Xnfs7j/EvEhmkvBioZxaUpmZmyPfjxwv60pIgbz5MDmgK7iS4+3mX6U
A5/TR5d8mUgjU+g4rk8Kb4Mu0UlXjIB0ttov0DiNewNwIRt18jA8+o+u3dpjq+sW
T8KOEUt+zwvo/7V3LvSye0rgTBIlDHCNAymg4VMk7BPZ7hm/ELNKjD+Jo2FR3qyH
B5T0Y3HsLuJvW5iB4YlcNHlsdu87kGJ55tukmi8mxdAQ4Q7e2RCOFvu396j3x+UC
B5iPNgiV5+I3lg02dZ77DnKxHZu8A/lJBdiB3QW0KtZB6awBdpUKD9jf1b0SHzUv
KBds0pjBqAlkd25HN7rOrFleaJ1/ctaJxQZBKT5ZPt0m9STJEadao0xAH0ahmbWn
OlFuhjuefXKnEgV4We0+UXgVCwOPjdAvBbI+e0ocS3MFEvzG6uBQE3xDk3SzynTn
jh8BCNAw1FtxNrQHusEwMFxIt4I7mKZ9YIqioymCzLq9gwQbooMDQaHWBfEbwrbw
qHyGO0aoSCqI3Haadr8faqU9GY/rOPNk3sgrDQoo//fb4hVC1CLQJ13hef4Y53CI
rU7m2Ys6xt0nUW7/vGT1M0NPAgMBAAGjQjBAMA4GA1UdDwEB/wQEAwIBBjAPBgNV
HRMBAf8EBTADAQH/MB0GA1UdDgQWBBR5tFnme7bl5AFzgAiIyBpY9umbbjANBgkq
hkiG9w0BAQsFAAOCAgEAVR9YqbyyqFDQDLHYGmkgJykIrGF1XIpu+ILlaS/V9lZL
ubhzEFnTIZd+50xx+7LSYK05qAvqFyFWhfFQDlnrzuBZ6brJFe+GnY+EgPbk6ZGQ
3BebYhtF8GaV0nxvwuo77x/Py9auJ/GpsMiu/X1+mvoiBOv/2X/qkSsisRcOj/KK
NFtY2PwByVS5uCbMiogziUwthDyC3+6WVwW6LLv3xLfHTjuCvjHIInNzktHCgKQ5
ORAzI4JMPJ+GslWYHb4phowim57iaztXOoJwTdwJx4nLCgdNbOhdjsnvzqvHu7Ur
TkXWStAmzOVyyghqpZXjFaH3pO3JLF+l+/+sKAIuvtd7u+Nxe5AW0wdeRlN8NwdC
jNPElpzVmbUq4JUagEiuTDkHzsxHpFKVK7q4+63SM1N95R1NbdWhscdCb+ZAJzVc
oyi3B43njTOQ5yOf+1CceWxG1bQVs5ZufpsMljq4Ui0/1lvh+wjChP4kqKOJ2qxq
4RgqsahDYVvTH9w7jXbyLeiNdd8XM2w9U/t7y0Ff/9yi0GE44Za4rF2LN9d11TPA
mRGunUHBcnWEvgJBQl9nJEiU0Zsnvgc/ubhPgXRR4Xq37Z0j4r7g1SgEEzwxA57d
emyPxgcYxn/eR44/KJ4EBs+lVDR3veyJm+kXQ99b21/+jh5Xos1AnX5iItreGCc=
-----END CERTIFICATE-----
)EOF";

DHT dht(DHTPIN, DHTTYPE);
BearSSL::WiFiClientSecure espClient;
BearSSL::X509List cert(ca_cert);
PubSubClient client(espClient);

unsigned long lastSensorTime = 0;
const unsigned long SENSOR_INTERVAL = 5000;

String led1Status = "OFF";
String led2Status = "OFF";

void publishActuatorStatus(const char* topic, String status, float power) {
  char payload[128];
  int onTime = (status == "ON") ? 5 : 0;
  snprintf(payload, sizeof(payload), "{\"status\": \"%s\", \"power\": %.1f, \"on_time\": %d}", status.c_str(), power, onTime);
  client.publish(topic, payload, true);
}

void setupWiFi() {
  delay(10);
  Serial.print("Connecting to WiFi: ");
  Serial.println(WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  int retry = 0;
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
    if (++retry > 60) ESP.restart();
  }
  Serial.println("\nWiFi connected");
}

void setupTime() {
  configTime(0, 0, "pool.ntp.org", "time.nist.gov");
  Serial.print("Waiting for NTP time");
  time_t now = time(nullptr);
  int retry = 0;
  while (now < 100000) {
    delay(500);
    Serial.print(".");
    now = time(nullptr);
    if (++retry > 60) break;
  }
  Serial.println("\nTime sync complete");
}

void callback(char* topic, byte* payload, unsigned int length) {
  String message = "";
  for (unsigned int i = 0; i < length; i++) message += (char)payload[i];
  message.trim();

  // Parse command JSON from Flask Backend. Flask sends: {"command": "ON"} or {"command": "OFF"}
  Serial.println("Received cmd raw: " + message);
  String cmdVal = "";
  if (message.indexOf("\"command\"") >= 0) {
    if (message.indexOf("\"ON\"") >= 0 || message.indexOf("\"on\"") >= 0) {
      cmdVal = "ON";
    } else if (message.indexOf("\"OFF\"") >= 0 || message.indexOf("\"off\"") >= 0) {
      cmdVal = "OFF";
    }
  } else {
    // Fallback if not JSON
    cmdVal = message;
    cmdVal.toUpperCase();
  }

  String topicStr = String(topic);
  Serial.println("Action: " + topicStr + " -> " + cmdVal);

  if (topicStr == topic_ctrl_led1) {
    if (cmdVal == "ON") {
      digitalWrite(RELAY1_PIN, RELAY_ON);
      led1Status = "ON";
      publishActuatorStatus(topic_stat_led1.c_str(), "ON", 0.1);
    } else if (cmdVal == "OFF") {
      digitalWrite(RELAY1_PIN, RELAY_OFF);
      led1Status = "OFF";
      publishActuatorStatus(topic_stat_led1.c_str(), "OFF", 0.0);
    }
  } else if (topicStr == topic_ctrl_led2) {
    if (cmdVal == "ON") {
      digitalWrite(RELAY2_PIN, RELAY_ON);
      led2Status = "ON";
      publishActuatorStatus(topic_stat_led2.c_str(), "ON", 0.1);
    } else if (cmdVal == "OFF") {
      digitalWrite(RELAY2_PIN, RELAY_OFF);
      led2Status = "OFF";
      publishActuatorStatus(topic_stat_led2.c_str(), "OFF", 0.0);
    }
  }
}

void reconnectMQTT() {
  while (!client.connected()) {
    Serial.print("Attempting MQTT secure connection... ");
    if (client.connect(client_id.c_str(), MQTT_USERNAME, MQTT_PASSWORD)) {
      Serial.println("connected");
      client.subscribe(topic_ctrl_led1.c_str());
      client.subscribe(topic_ctrl_led2.c_str());
      publishActuatorStatus(topic_stat_led1.c_str(), led1Status, 0.0);
      publishActuatorStatus(topic_stat_led2.c_str(), led2Status, 0.0);
    } else {
      Serial.print("failed, rc=");
      Serial.print(client.state());
      delay(5000);
    }
  }
}

void publishSensorData() {
  float temperature = dht.readTemperature();
  float humidity = dht.readHumidity();
  int lightValue = analogRead(ADC_PIN);
  int motionValue = digitalRead(PIR_PIN);

  if (isnan(temperature) || isnan(humidity)) {
    Serial.println("Failed to read from DHT sensor!");
    return;
  }

  char tempPayload[64], humiPayload[64], lightPayload[64], motionPayload[64];
  // Format matching backend expectations: {"value": <float>, "unit": "<unit>"}
  snprintf(tempPayload, sizeof(tempPayload), "{\"value\": %.1f, \"unit\": \"C\"}", temperature);
  snprintf(humiPayload, sizeof(humiPayload), "{\"value\": %.1f, \"unit\": \"%%\"}", humidity);
  snprintf(lightPayload, sizeof(lightPayload), "{\"value\": %d, \"unit\": \"lux\"}", lightValue);
  snprintf(motionPayload, sizeof(motionPayload), "{\"value\": %d, \"unit\": \"state\"}", motionValue);

  client.publish(topic_temp.c_str(), tempPayload);
  client.publish(topic_humi.c_str(), humiPayload);
  client.publish(topic_light.c_str(), lightPayload);
  client.publish(topic_motion.c_str(), motionPayload);
  
  Serial.println("Published Room " + String(ROOM_NUMBER) + " secure sensor payloads successfully.");
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("\nESP8266 SECURE MQTT START");

  // Construct dynamic Client ID and topics based on ROOM_NUMBER and FLOOR_NUMBER
  client_id = String("ESP8266_ROOM") + ROOM_NUMBER + "_PHYSICAL";
  topic_temp = String("hotel/") + FLOOR_NUMBER + "/room" + ROOM_NUMBER + "/sensors/temperature";
  topic_humi = String("hotel/") + FLOOR_NUMBER + "/room" + ROOM_NUMBER + "/sensors/humidity";
  topic_light = String("hotel/") + FLOOR_NUMBER + "/room" + ROOM_NUMBER + "/sensors/light";
  topic_motion = String("hotel/") + FLOOR_NUMBER + "/room" + ROOM_NUMBER + "/sensors/motion";
  topic_ctrl_led1 = String("hotel/") + FLOOR_NUMBER + "/room" + ROOM_NUMBER + "/actuators/led1/cmd";
  topic_ctrl_led2 = String("hotel/") + FLOOR_NUMBER + "/room" + ROOM_NUMBER + "/actuators/led2/cmd";
  topic_stat_led1 = String("hotel/") + FLOOR_NUMBER + "/room" + ROOM_NUMBER + "/actuators/led1/status";
  topic_stat_led2 = String("hotel/") + FLOOR_NUMBER + "/room" + ROOM_NUMBER + "/actuators/led2/status";

  Serial.println("Configured Client ID: " + client_id);
  Serial.println("Configured Temp Topic: " + topic_temp);

  pinMode(RELAY1_PIN, OUTPUT);
  pinMode(RELAY2_PIN, OUTPUT);
  pinMode(LIGHT_PIN, INPUT);
  pinMode(PIR_PIN, INPUT);
  
  digitalWrite(RELAY1_PIN, RELAY_OFF);
  digitalWrite(RELAY2_PIN, RELAY_OFF);
  
  dht.begin();
  
  setupWiFi();
  setupTime();
  
  espClient.setTrustAnchors(&cert);
  client.setServer(MQTT_BROKER, MQTT_PORT);
  client.setCallback(callback);
  client.setBufferSize(512);
  
  Serial.println("Setup completed successfully.");
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    setupWiFi();
  }
  if (!client.connected()) {
    reconnectMQTT();
  }
  client.loop();

  unsigned long now = millis();
  if (now - lastSensorTime >= SENSOR_INTERVAL) {
    lastSensorTime = now;
    publishSensorData();
  }
}
