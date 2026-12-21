// StarMeteo ESP32 : prévisions Open-Meteo -> POCSAG 1200 bauds via SX1278.
// Équivalent fonctionnel de starmeteo_v2.py (Raspberry Pi + rpitx).
#include <Arduino.h>
#include <ArduinoJson.h>
#include <HTTPClient.h>
#include <RadioLib.h>
#include <WiFi.h>
#include <ESPmDNS.h>
#include <WiFiClientSecure.h>
#include <time.h>

#include "config.h"
#include "settings.h"
#include "starmeteo_frame.h"
#include "webui.h"

using namespace starmeteo;

SX1278 radio = new Module(PIN_LORA_NSS, PIN_LORA_DIO0, PIN_LORA_RST,
                          PIN_LORA_DIO1);
PagerClient pager(&radio);

enum FrameType { FRAME_TIME, FRAME_FORECAST };

static Settings settings;
static bool apMode = false;
static bool radioReady = false;

static bool due(uint64_t mask, int value) { return (mask >> value) & 1; }

static bool connectWifi() {
  if (WiFi.status() == WL_CONNECTED) return true;
  WiFi.mode(WIFI_STA);
  WiFi.begin(settings.ssid.c_str(), settings.password.c_str());
  for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) delay(500);
  return WiFi.status() == WL_CONNECTED;
}

static bool syncClock() {
  configTzTime(TZ_POSIX, NTP_SERVER);
  struct tm t;
  return getLocalTime(&t, 15000);
}

static bool fetchForecast(DayForecast days[FORECAST_DAYS]) {
  if (!connectWifi()) return false;
  String url =
      String("https://api.open-meteo.com/v1/forecast?latitude=") +
      String(settings.latitude, 5) +
      "&longitude=" + String(settings.longitude, 5) +
      "&daily=weather_code,temperature_2m_min,temperature_2m_max&models=" +
      WEATHER_MODEL + "&timezone=" + TIMEZONE +
      "&forecast_days=5&temperature_unit=celsius";
  WiFiClientSecure client;
  // Données météo publiques : pas de validation de certificat (voir README).
  client.setInsecure();
  HTTPClient http;
  http.setTimeout(20000);
  if (!http.begin(client, url)) return false;
  const int status = http.GET();
  bool ok = false;
  if (status == HTTP_CODE_OK) {
    JsonDocument doc;
    if (!deserializeJson(doc, http.getString())) {
      JsonArray codes = doc["daily"]["weather_code"];
      JsonArray mins = doc["daily"]["temperature_2m_min"];
      JsonArray maxs = doc["daily"]["temperature_2m_max"];
      if (codes.size() >= FORECAST_DAYS && mins.size() >= FORECAST_DAYS &&
          maxs.size() >= FORECAST_DAYS) {
        ok = true;
        for (size_t i = 0; i < FORECAST_DAYS; i++) {
          if (!codes[i].is<int>() || !mins[i].is<float>() ||
              !maxs[i].is<float>() || !isfinite(mins[i].as<float>()) ||
              !isfinite(maxs[i].as<float>())) {
            Serial.println("Prévisions Open-Meteo incomplètes ou invalides");
            ok = false;
            break;
          }
          const float low = fmaxf(-40, fminf(59, mins[i].as<float>()));
          const float high = fmaxf(-40, fminf(59, maxs[i].as<float>()));
          days[i].low = (int8_t)lroundf(low);
          days[i].high = (int8_t)lroundf(high);
          days[i].picto = pictoFromWmoCode(codes[i].as<int>());
          Serial.printf("J+%u: code=%d min=%d max=%d icone=0x%02x\n",
                        (unsigned)i, codes[i].as<int>(), days[i].low,
                        days[i].high, days[i].picto);
        }
      }
    }
  }
  http.end();
  return ok;
}

static bool buildFrame(FrameType type, char *out, size_t size) {
  if (type == FRAME_TIME) {
    struct tm now;
    if (!getLocalTime(&now, 2000)) return false;
    const uint8_t areas[] = {(uint8_t)settings.areaId};
    return buildTimeFrame(now, areas, sizeof(areas), out, size) > 0;
  }
  DayForecast days[FORECAST_DAYS];
  if (!fetchForecast(days)) return false;
  return buildForecastFrame(settings.areaId, 0, days, out, size) > 0;
}

static bool initRadio() {
  if (!validRadioSettings(settings.frequencyMHz, settings.powerDbm)) {
    Serial.println("Configuration radio incompatible avec le module sélectionné");
    return false;
  }
  SPI.begin(PIN_LORA_SCK, PIN_LORA_MISO, PIN_LORA_MOSI, PIN_LORA_NSS);
  int state = radio.beginFSK(settings.frequencyMHz, BAUD_RATE / 1000.0f, 4.5f,
                             125.0f, settings.powerDbm, 16);
  if (state != RADIOLIB_ERR_NONE) {
    Serial.printf("Radio init KO (%d)\n", state);
    return false;
  }
  state = pager.begin(settings.frequencyMHz, BAUD_RATE, false, 4500);
  if (state != RADIOLIB_ERR_NONE) {
    Serial.printf("Pager init KO (%d)\n", state);
    return false;
  }
  return true;
}

static void transmit(FrameType type, bool dryRun) {
  if (!dryRun && !radioReady) {
    Serial.println("Émission impossible : radio non initialisée");
    return;
  }
  char frame[MAX_FRAME_CHARS];
  if (!buildFrame(type, frame, sizeof(frame))) {
    Serial.println("Génération de la trame impossible");
    return;
  }
  const int repeats =
      type == FRAME_TIME ? settings.timeRepeats : settings.forecastRepeats;
  Serial.printf("%s %s: %s\n", dryRun ? "[APERCU]" : "[TX]",
                type == FRAME_TIME ? "heure" : "previsions", frame);
  if (dryRun) return;

  // Wi-Fi coupé pendant l'émission : le cadencement des bits (logiciel)
  // ne doit pas être perturbé par les interruptions radio du SoC.
  WiFi.disconnect(true, false);
  WiFi.mode(WIFI_OFF);
  digitalWrite(PIN_LED_TX, HIGH);
  for (int i = 0; i < repeats; i++) {
    const int state = pager.transmit(frame, POCSAG_RIC, RADIOLIB_PAGER_ASCII,
                                     POCSAG_FUNCTION);
    if (state != RADIOLIB_ERR_NONE) Serial.printf("TX KO (%d)\n", state);
  }
  digitalWrite(PIN_LED_TX, LOW);
  radio.standby();
}

static void transmitAll(bool dryRun) {
  transmit(FRAME_TIME, dryRun);
  delay(PAUSE_BETWEEN_FRAMES_MS);
  transmit(FRAME_FORECAST, dryRun);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED_TX, OUTPUT);
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  Serial.println("\nStarMeteo ESP32 - commandes: t=heure f=previsions p=apercu");
  loadSettings(settings);
  webBegin(&settings);
  if (!connectWifi()) {
    // Mode configuration : point d'accès + page web pour saisir le Wi-Fi.
    apMode = true;
    WiFi.mode(WIFI_AP);
    WiFi.softAP(AP_SSID, WEB_PASSWORD);
    Serial.printf("Mode configuration : Wi-Fi \"%s\", http://%s/\n", AP_SSID,
                  WiFi.softAPIP().toString().c_str());
    return;
  }
  if (MDNS.begin("starmeteo")) MDNS.addService("http", "tcp", 80);
  Serial.printf("Configuration : http://starmeteo.local/ ou http://%s/\n",
                WiFi.localIP().toString().c_str());
  if (!syncClock()) Serial.println("NTP indisponible ; synchronisation en attente");
  radioReady = initRadio();
  webRadioReady = radioReady;
  if (!radioReady) Serial.println("Corriger la configuration radio puis redémarrer");
}

void loop() {
  webServer.handleClient();
  if (apMode) return;

  if (webPendingTx) {
    const char t = webPendingTx;
    webPendingTx = 0;
    transmit(t == 't' ? FRAME_TIME : FRAME_FORECAST, false);
  }
  // Le Wi-Fi est coupé pendant l'émission : on le rétablit pour la page web.
  if (WiFi.status() != WL_CONNECTED && connectWifi()) {
    if (MDNS.begin("starmeteo")) MDNS.addService("http", "tcp", 80);
    webServer.begin();
  }

  static time_t lastMinute = -1;
  struct tm now;
  if (radioReady && getLocalTime(&now, 100)) {
    const time_t minute = time(nullptr) / 60;
    if (minute != lastMinute) {
      lastMinute = minute;
      if (due(settings.timeHours, now.tm_hour) &&
          due(settings.timeMinutes, now.tm_min))
        transmit(FRAME_TIME, false);
      if (due(settings.forecastHours, now.tm_hour) &&
          due(settings.forecastMinutes, now.tm_min)) {
        delay(PAUSE_BETWEEN_FRAMES_MS);
        transmit(FRAME_FORECAST, false);
      }
    }
  }

  if (digitalRead(PIN_BUTTON) == LOW) {
    delay(50);
    if (digitalRead(PIN_BUTTON) == LOW) {
      transmitAll(false);
      while (digitalRead(PIN_BUTTON) == LOW) delay(10);
    }
  }

  if (Serial.available()) {
    switch (Serial.read()) {
      case 't': transmit(FRAME_TIME, false); break;
      case 'f': transmit(FRAME_FORECAST, false); break;
      case 'p': transmitAll(true); break;
    }
  }
  delay(200);
}
