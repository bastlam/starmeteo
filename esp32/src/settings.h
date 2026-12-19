// Réglages modifiables à chaud, stockés en flash (NVS).
// Les valeurs de config.h servent de défauts au premier démarrage.
#pragma once

#include <Arduino.h>
#include <Preferences.h>

#include "config.h"

struct Settings {
  String ssid = WIFI_SSID;
  String password = WIFI_PASSWORD;
  float latitude = LATITUDE;
  float longitude = LONGITUDE;
  int areaId = AREA_ID;
  float frequencyMHz = FREQUENCY_MHZ;
  int powerDbm = TX_POWER_DBM;
  int timeRepeats = TIME_REPEATS;
  int forecastRepeats = FORECAST_REPEATS;
  uint64_t timeMinutes = TIME_MINUTES;
  uint64_t timeHours = TIME_HOURS;
  uint64_t forecastMinutes = FORECAST_MINUTES;
  uint64_t forecastHours = FORECAST_HOURS;
};

inline void loadSettings(Settings &s) {
  Preferences p;
  p.begin("starmeteo", true);
  s.ssid = p.getString("ssid", s.ssid);
  s.password = p.getString("pass", s.password);
  s.latitude = p.getFloat("lat", s.latitude);
  s.longitude = p.getFloat("lon", s.longitude);
  s.areaId = p.getInt("area", s.areaId);
  s.frequencyMHz = p.getFloat("freq", s.frequencyMHz);
  s.powerDbm = p.getInt("power", s.powerDbm);
  s.timeRepeats = p.getInt("trep", s.timeRepeats);
  s.forecastRepeats = p.getInt("frep", s.forecastRepeats);
  s.timeMinutes = p.getULong64("tmin", s.timeMinutes);
  s.timeHours = p.getULong64("thour", s.timeHours);
  s.forecastMinutes = p.getULong64("fmin", s.forecastMinutes);
  s.forecastHours = p.getULong64("fhour", s.forecastHours);
  p.end();
}

inline void saveSettings(const Settings &s) {
  Preferences p;
  p.begin("starmeteo", false);
  p.putString("ssid", s.ssid);
  p.putString("pass", s.password);
  p.putFloat("lat", s.latitude);
  p.putFloat("lon", s.longitude);
  p.putInt("area", s.areaId);
  p.putFloat("freq", s.frequencyMHz);
  p.putInt("power", s.powerDbm);
  p.putInt("trep", s.timeRepeats);
  p.putInt("frep", s.forecastRepeats);
  p.putULong64("tmin", s.timeMinutes);
  p.putULong64("thour", s.timeHours);
  p.putULong64("fmin", s.forecastMinutes);
  p.putULong64("fhour", s.forecastHours);
  p.end();
}

// "*" ou liste/plages séparées par des virgules : "0,1,30" ou "8-18".
// Retourne false si la saisie est invalide ou vide.
inline bool parseList(String text, int maxValue, uint64_t &mask) {
  text.trim();
  if (text == "*") {
    mask = (1ULL << (maxValue + 1)) - 1;
    return true;
  }
  uint64_t out = 0;
  int start = 0;
  while (start <= (int)text.length()) {
    int comma = text.indexOf(',', start);
    if (comma < 0) comma = text.length();
    String part = text.substring(start, comma);
    part.trim();
    if (part.length() == 0) return false;
    const int dash = part.indexOf('-');
    int lo, hi;
    if (dash > 0) {
      lo = part.substring(0, dash).toInt();
      hi = part.substring(dash + 1).toInt();
    } else {
      lo = hi = part.toInt();
    }
    if (lo < 0 || hi > maxValue || lo > hi) return false;
    for (int v = lo; v <= hi; v++) out |= 1ULL << v;
    start = comma + 1;
  }
  mask = out;
  return out != 0;
}

inline String formatList(uint64_t mask, int maxValue) {
  if (mask == (1ULL << (maxValue + 1)) - 1) return "*";
  String out;
  for (int v = 0; v <= maxValue; v++) {
    if ((mask >> v) & 1) {
      if (out.length()) out += ',';
      out += v;
    }
  }
  return out;
}
