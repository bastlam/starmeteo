// Encodeur des trames StarMeteo (port C++ de vendor/rf-tools/src/pocsag/starmeteo.c).
// Sans dépendance Arduino : compilable et testable sur PC.
#pragma once

#include <stddef.h>
#include <stdint.h>
#include <time.h>

namespace starmeteo {

constexpr uint32_t POCSAG_RIC = 25176;  // adresse POCSAG de StarMeteo
constexpr uint8_t POCSAG_FUNCTION = 3;  // bits de fonction « D » (alpha)
constexpr size_t FORECAST_DAYS = 5;
constexpr size_t MAX_FRAME_CHARS = 128;

struct DayForecast {
  int8_t low;
  int8_t high;
  uint8_t picto;  // identifiant d'icône StarMeteo (0..0x23)
};

// Trame heure + liste de zones. Retourne le nombre de caractères écrits
// (hors '\0'), 0 en cas d'erreur.
size_t buildTimeFrame(const struct tm &local, const uint8_t *areas,
                      size_t areaCount, char *out, size_t outSize);

// Trame prévisions (en-tête + 5 blocs, format sans pluie « -norain »).
size_t buildForecastFrame(uint8_t areaId, uint8_t alert,
                          const DayForecast days[FORECAST_DAYS], char *out,
                          size_t outSize);

// Table de conversion code météo WMO (Open-Meteo) -> icône StarMeteo.
uint8_t pictoFromWmoCode(int wmoCode);

}  // namespace starmeteo
