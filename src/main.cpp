// Smart Vision IoT : serveur HTTP sur ESP32.
// Reçoit les commandes du programme Python et pilote trois LED.

#include <Arduino.h>
#include <WebServer.h>
#include <WiFi.h>

// ---------------------------------------------------------------- Réglages
const char *WIFI_SSID = "Wokwi-GUEST";
const char *WIFI_PASSWORD = "";
const int WIFI_CHANNEL = 6;  // Canal connu : évite la recherche du réseau
const unsigned long WIFI_TIMEOUT_MS = 20000;

// -------------------------------------------------------------------- LED
// Une ligne par objet détecté. Les routes /<name>_on et /<name>_off et le
// JSON de /status sont construits à partir de ce tableau.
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

WebServer server(80);

// ----------------------------------------------------------------- Page web
const char PAGE[] = R"html(<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Smart Vision IoT</title>
<style>
  body { font-family: sans-serif; max-width: 420px; margin: 40px auto; padding: 0 16px; }
  .row { display: flex; align-items: center; gap: 12px; margin: 16px 0; }
  .name { flex: 1; }
  .led { width: 20px; height: 20px; border-radius: 50%; background: #ccc; }
  button { font-size: 16px; padding: 8px 14px; }
</style>
</head>
<body>
<h1>Smart Vision IoT</h1>
<div id="leds"></div>
<p id="message"></p>
<script>
const LEDS = [
  ["person", "Personne", "#1a9c3c"],
  ["phone", "Téléphone", "#d62828"],
  ["bottle", "Bouteille", "#1d5fd1"],
];
const message = document.getElementById("message");

document.getElementById("leds").innerHTML = LEDS.map(([id, label]) =>
  `<div class="row"><span class="led" id="${id}"></span>
   <span class="name">${label} : <b id="${id}_text">?</b></span>
   <button onclick="send('${id}_on')">ON</button>
   <button onclick="send('${id}_off')">OFF</button></div>`).join("");

async function refresh() {
  try {
    const state = await (await fetch("/status")).json();
    for (const [id, , color] of LEDS) {
      document.getElementById(id).style.background = state[id] ? color : "#ccc";
      document.getElementById(id + "_text").textContent = state[id] ? "ON" : "OFF";
    }
    message.textContent = "";
  } catch (error) {
    message.textContent = "ESP32 injoignable";
  }
}

async function send(route) {
  try { await fetch("/" + route); } catch (error) { /* signalé par refresh */ }
  refresh();
}

refresh();
setInterval(refresh, 2000);
</script>
</body>
</html>
)html";

// ------------------------------------------------------------------ Actions
void setLed(Led &led, bool on) {
  digitalWrite(led.pin, on ? HIGH : LOW);
  led.on = on;
  Serial.printf("LED %s : %s\n", led.name, on ? "ON" : "OFF");

  // Même format de réponse que l'énoncé, par exemple « PERSON ON »
  String reply = String(led.name) + (on ? " ON" : " OFF");
  reply.toUpperCase();
  server.send(200, "text/plain", reply);
}

void handleStatus() {
  String json = "{";
  for (const Led &led : leds) {
    if (json.length() > 1) json += ",";
    json += String("\"") + led.name + "\":" + (led.on ? "true" : "false");
  }
  json += "}";
  server.send(200, "application/json", json);
}

// ---------------------------------------------------------------- Démarrage
void connectWifi() {
  Serial.print("Connexion au Wi-Fi");
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD, WIFI_CHANNEL);

  const unsigned long start = millis();
  while (WiFi.status() != WL_CONNECTED) {
    if (millis() - start > WIFI_TIMEOUT_MS) {
      Serial.println("\nWi-Fi indisponible, redemarrage");
      ESP.restart();
    }
    delay(250);
    Serial.print(".");
  }
  Serial.printf("\nWi-Fi connecte, IP : %s\n", WiFi.localIP().toString().c_str());
}

void registerRoutes() {
  server.on("/", HTTP_GET, []() { server.send(200, "text/html", PAGE); });
  server.on("/status", HTTP_GET, handleStatus);
  for (Led &led : leds) {
    const String route = String("/") + led.name;
    server.on(route + "_on", HTTP_GET, [&led]() { setLed(led, true); });
    server.on(route + "_off", HTTP_GET, [&led]() { setLed(led, false); });
  }
  server.onNotFound([]() { server.send(404, "text/plain", "Route inconnue"); });
}

void setup() {
  Serial.begin(115200);
  for (const Led &led : leds) {
    pinMode(led.pin, OUTPUT);
    digitalWrite(led.pin, LOW);
  }
  connectWifi();
  registerRoutes();
  server.begin();
  Serial.println("Serveur HTTP demarre sur le port 80");
}

void loop() {
  server.handleClient();
  delay(2);  // Laisse du temps aux tâches Wi-Fi
}
