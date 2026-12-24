// Smart Vision IoT : ESP32 commandé par MQTT.
// Reçoit les commandes du programme Python et pilote trois LED.

#include <Arduino.h>
#include <PubSubClient.h>
#include <WiFi.h>

// ---------------------------------------------------------------- Réglages
// MQTT_BROKER, MQTT_PORT et DEVICE_ID viennent de mqtt.ini (voir platformio.ini)
const char *WIFI_SSID = "Wokwi-GUEST";
const char *WIFI_PASSWORD = "";
const int WIFI_CHANNEL = 6;  // Canal connu : évite la recherche du réseau
const unsigned long WIFI_RETRY_MS = 10000;
const unsigned long MQTT_RETRY_MS = 3000;

#define TOPIC_PREFIX "smart-vision-iot/" DEVICE_ID
const char *CLIENT_ID = "smart-vision-iot-" DEVICE_ID;
const char *TOPIC_COMMANDS = TOPIC_PREFIX "/cmd/+";
const char *TOPIC_STATUS = TOPIC_PREFIX "/status";
const char *TOPIC_ONLINE = TOPIC_PREFIX "/online";

// -------------------------------------------------------------------- LED
// Une ligne par objet détecté. Le nom est la fin du topic : cmd/<name>
struct Led {
  const char *name;
  uint8_t pin;
  bool on;
};

Led leds[] = {
    {"person", 25, false},  // verte
    {"phone", 26, false},   // rouge
    {"bottle", 27, false},  // bleue
};

WiFiClient network;
PubSubClient mqtt(network);

// ------------------------------------------------------------------- MQTT
// Message conservé par le broker (retained) : un programme qui se connecte
// plus tard reçoit tout de suite le dernier état.
void publishStatus() {
  String json = "{";
  for (const Led &led : leds) {
    if (json.length() > 1) json += ",";
    json += String("\"") + led.name + "\":" + (led.on ? "true" : "false");
  }
  json += "}";
  mqtt.publish(TOPIC_STATUS, json.c_str(), true);
}

void onCommand(char *topic, byte *payload, unsigned int length) {
  const String name = String(topic).substring(strlen(TOPIC_PREFIX "/cmd/"));
  const String command(reinterpret_cast<const char *>(payload), length);
  if (command != "ON" && command != "OFF") return;

  for (Led &led : leds) {
    if (name != led.name) continue;
    led.on = command == "ON";
    digitalWrite(led.pin, led.on ? HIGH : LOW);
    Serial.printf("LED %s : %s\n", led.name, command.c_str());
    publishStatus();
    return;
  }
}

// -------------------------------------------------------------- Connexions
bool maintainWifi() {
  static bool wasConnected = false;
  static bool started = false;
  static unsigned long lastAttempt = 0;

  const bool connected = WiFi.status() == WL_CONNECTED;
  if (connected && !wasConnected) {
    Serial.printf("Wi-Fi connecte, IP : %s\n", WiFi.localIP().toString().c_str());
  } else if (!connected && (!started || millis() - lastAttempt > WIFI_RETRY_MS)) {
    Serial.println("Connexion au Wi-Fi...");
    WiFi.disconnect();
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD, WIFI_CHANNEL);
    started = true;
    lastAttempt = millis();
  }
  wasConnected = connected;
  return connected;
}

void maintainMqtt() {
  static bool started = false;
  static unsigned long lastAttempt = 0;

  if (mqtt.connected()) return;
  if (started && millis() - lastAttempt < MQTT_RETRY_MS) return;
  started = true;

  Serial.printf("Connexion au broker %s...\n", MQTT_BROKER);
  // Last Will : si l'ESP32 disparaît, le broker publie « offline » à sa place
  if (mqtt.connect(CLIENT_ID, TOPIC_ONLINE, 1, true, "offline")) {
    mqtt.subscribe(TOPIC_COMMANDS);
    publishStatus();
    mqtt.publish(TOPIC_ONLINE, "online", true);
    Serial.println("MQTT connecte, en attente de commandes");
  } else {
    Serial.printf("Echec MQTT (code %d), nouvel essai\n", mqtt.state());
  }
  lastAttempt = millis();
}

// --------------------------------------------------------------- Programme
void setup() {
  Serial.begin(115200);
  for (const Led &led : leds) {
    pinMode(led.pin, OUTPUT);
    digitalWrite(led.pin, LOW);
  }
  WiFi.mode(WIFI_STA);
  mqtt.setServer(MQTT_BROKER, MQTT_PORT);
  mqtt.setCallback(onCommand);
  mqtt.setKeepAlive(15);
  mqtt.setSocketTimeout(5);
}

void loop() {
  if (maintainWifi()) maintainMqtt();
  mqtt.loop();  // Reçoit les messages et maintient la connexion
  delay(10);    // Laisse du temps aux tâches Wi-Fi
}
