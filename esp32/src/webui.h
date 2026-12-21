// Page web de configuration (http://starmeteo.local ou 192.168.4.1 en mode AP).
#pragma once

#include <Arduino.h>
#include <WebServer.h>

#include "settings.h"

static WebServer webServer(80);
static Settings *webSettings = nullptr;
static bool webRadioReady = false;
// 0 = rien, 't' = heure, 'f' = prévisions, 'a' = les deux (traité par loop()).
static volatile char webPendingTx = 0;

static String htmlEscape(const String &in) {
  String out;
  for (size_t i = 0; i < in.length(); i++) {
    const char c = in[i];
    if (c == '&') out += "&amp;";
    else if (c == '<') out += "&lt;";
    else if (c == '>') out += "&gt;";
    else if (c == '"') out += "&quot;";
    else out += c;
  }
  return out;
}

static String field(const char *label, const char *name, const String &value,
                    const char *hint = "") {
  return String("<label>") + label + "<input name=\"" + name + "\" value=\"" +
         htmlEscape(value) + "\"></label><small>" + hint + "</small>";
}

static bool webAuthorized() {
  if (webServer.authenticate("admin", WEB_PASSWORD)) return true;
  webServer.requestAuthentication();
  return false;
}

static void handleRoot() {
  if (!webAuthorized()) return;
  const Settings &s = *webSettings;
  String h =
      "<!doctype html><meta charset=utf-8><meta name=viewport "
      "content='width=device-width,initial-scale=1'><title>StarMeteo</title>"
      "<style>body{font-family:sans-serif;max-width:32em;margin:1em auto;"
      "padding:0 1em}label{display:block;margin-top:.8em;font-weight:bold}"
      "input{display:block;width:100%;box-sizing:border-box;padding:.4em}"
      "small{color:#666}button{margin:1em .5em 0 0;padding:.6em 1em}</style>"
      "<h1>StarMeteo ESP32</h1><form method=post action=/save>"
      "<h2>Localisation</h2>";
  h += field("Latitude", "lat", String(s.latitude, 5));
  h += field("Longitude", "lon", String(s.longitude, 5));
  h += field("Zone (areaid)", "area", String(s.areaId));
  h += "<h2>Horaires d'émission</h2>";
  h += field("Heure - minutes", "tmin", formatList(s.timeMinutes, 59),
             "ex : 0,1 ou 0-5 ou *");
  h += field("Heure - heures", "thour", formatList(s.timeHours, 23),
             "ex : * (toutes) ou 6-22 ou 7,12,18");
  h += field("Prévisions - minutes", "fmin", formatList(s.forecastMinutes, 59));
  h += field("Prévisions - heures", "fhour", formatList(s.forecastHours, 23));
  h += field("Répétitions trame heure", "trep", String(s.timeRepeats));
  h += field("Répétitions trame prévisions", "frep",
             String(s.forecastRepeats));
  h += "<h2>Radio</h2>";
  h += field("Fréquence (MHz)", "freq", String(s.frequencyMHz, 5));
  h += field("Puissance (dBm)", "power", String(s.powerDbm),
             "SX1278 PA_BOOST : 2 à 17 ou 20.");
  h += "<h2>Wi-Fi</h2>";
  h += field("SSID", "ssid", s.ssid);
  h += "<label>Mot de passe<input type=password name=pass "
       "placeholder='(inchangé si vide)'></label>"
       "<button>Enregistrer et redémarrer</button></form>"
       "<h2>Actions</h2>"
       "<form method=post action=/tx style=display:inline>"
       "<button name=t value=t>Émettre l'heure</button>"
       "<button name=t value=f>Émettre les prévisions</button></form>";
  webServer.send(200, "text/html", h);
}

static bool applyField(const char *name, int minV, int maxV, int &out) {
  if (!webServer.hasArg(name)) return false;
  return parseInteger(webServer.arg(name).c_str(), minV, maxV, out);
}

static void handleSave() {
  if (!webAuthorized()) return;
  Settings n = *webSettings;
  bool ok = true;
  ok &= parseReal(webServer.arg("lat").c_str(), -90, 90, n.latitude);
  ok &= parseReal(webServer.arg("lon").c_str(), -180, 180, n.longitude);
  ok &= applyField("area", 1, 127, n.areaId);
  ok &= applyField("trep", 1, 10, n.timeRepeats);
  ok &= applyField("frep", 1, 10, n.forecastRepeats);
  ok &= applyField("power", 2, 20, n.powerDbm);
  ok &= parseReal(webServer.arg("freq").c_str(), 137, 525, n.frequencyMHz);
  ok &= validRadioSettings(n.frequencyMHz, n.powerDbm);
  ok &= parseList(webServer.arg("tmin"), 59, n.timeMinutes);
  ok &= parseList(webServer.arg("thour"), 23, n.timeHours);
  ok &= parseList(webServer.arg("fmin"), 59, n.forecastMinutes);
  ok &= parseList(webServer.arg("fhour"), 23, n.forecastHours);
  if (webServer.arg("ssid").length()) n.ssid = webServer.arg("ssid");
  if (webServer.arg("pass").length()) n.password = webServer.arg("pass");
  if (!ok) {
    webServer.send(400, "text/html",
                   "<meta charset=utf-8>Valeur invalide. "
                   "<a href=/>Retour</a>");
    return;
  }
  saveSettings(n);
  webServer.send(200, "text/html",
                 "<meta charset=utf-8>Enregistré, redémarrage en cours...");
  delay(500);
  ESP.restart();
}

static void handleTx() {
  if (!webAuthorized()) return;
  if (!webRadioReady) {
    webServer.send(503, "text/plain", "Radio non initialisee");
    return;
  }
  const String t = webServer.arg("t");
  if (t == "t" || t == "f") webPendingTx = t[0];
  webServer.sendHeader("Location", "/");
  webServer.send(303);
}

static void webBegin(Settings *settings) {
  webSettings = settings;
  webServer.on("/", HTTP_GET, handleRoot);
  webServer.on("/save", HTTP_POST, handleSave);
  webServer.on("/tx", HTTP_POST, handleTx);
  webServer.begin();
}
