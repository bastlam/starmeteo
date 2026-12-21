#include "starmeteo_frame.h"

#include <string.h>

namespace starmeteo {
namespace {

constexpr size_t MAX_QUARTETS = 192;

struct Quartets {
  uint8_t q[MAX_QUARTETS];
  size_t count;
};

// Écrit un champ de `bits` bits (MSB en premier) à la position `bitIdx`.
size_t setField(Quartets &f, size_t bitIdx, int bits, uint32_t value) {
  for (int j = 0; j < bits && (bitIdx >> 2) < MAX_QUARTETS; j++, bitIdx++) {
    const uint8_t mask = 0x8 >> (bitIdx & 3);
    if ((value >> (bits - 1 - j)) & 1)
      f.q[bitIdx >> 2] |= mask;
    else
      f.q[bitIdx >> 2] &= ~mask;
  }
  return bitIdx;
}

char rawToChar(uint8_t r) {
  if (r >= 59 && r <= 63) return 'k' + (r - 59);
  if (r == 0x20) return 'p';
  if (r == 0x03) return 's';
  return (char)(r + 0x20);
}

// Regroupe les quartets en mots de 6 bits puis en caractères POCSAG.
size_t toChars(const Quartets &f, char *out, size_t outSize) {
  uint8_t words[MAX_QUARTETS * 4 / 6 + 2] = {0};
  for (size_t i = 0; i < f.count; i++) {
    for (int j = 0; j < 4; j++) {
      const size_t bit = i * 4 + j;
      if (f.q[i] & (0x8 >> j)) words[bit / 6] |= 1 << (5 - bit % 6);
    }
  }
  const size_t n = (f.count * 4) / 6;
  if (n + 1 > outSize) return 0;
  for (size_t i = 0; i < n; i++) out[i] = rawToChar(words[i]);
  out[n] = '\0';
  return n;
}

uint8_t checksumLow(const uint8_t *q, size_t n) {
  int sum = 0x7;
  for (size_t i = 0; i < n; i++) sum += q[i];
  return sum & 0xF;
}

uint8_t tempToBcd(int t) {
  t += 40;
  if (t < 0) t = 0;
  if (t > 99) t = 99;
  return ((t / 10) << 4) | (t % 10);
}

}  // namespace

size_t buildTimeFrame(const struct tm &tm, const uint8_t *areas,
                      size_t areaCount, char *out, size_t outSize) {
  if (!areas || !out || !areaCount || areaCount > 31) return 0;
  for (size_t i = 0; i < areaCount; ++i)
    if (areas[i] == 0 || areas[i] > 127) return 0;
  Quartets f;
  memset(&f, 0, sizeof(f));

  // Bloc heure courante (9 quartets)
  const int year = tm.tm_year - 100;
  f.q[0] = 0xF;
  f.q[1] = tm.tm_hour < 10 ? tm.tm_hour : tm.tm_hour - 10;
  f.q[2] = tm.tm_min / 10;
  if (tm.tm_hour >= 10 && tm.tm_hour <= 19) f.q[2] += 10;
  f.q[3] = tm.tm_min % 10;
  f.q[4] = tm.tm_mon + 1;
  f.q[5] = (((tm.tm_mday / 10) & 3) << 2) | (((tm.tm_mday % 10) >> 2) & 3);
  f.q[6] = (((tm.tm_mday % 10) & 3) << 2) | ((year >> 4) & 3);
  f.q[7] = year & 0xF;
  f.q[8] = checksumLow(f.q, 8);
  f.count = 9;

  // Bloc zones : 3 quartets nuls, intervalle (5 bits), nombre (5 bits),
  // identifiants (7 bits chacun) puis RFU + somme de contrôle.
  size_t i = f.count;
  f.q[i++] = 0;
  f.q[i++] = 0;
  f.q[i++] = 0;
  size_t bit = i << 2;
  bit = setField(f, bit, 5, 12);  // minutes entre deux émissions par zone
  bit = setField(f, bit, 5, areaCount);
  for (size_t a = 0; a < areaCount; a++) bit = setField(f, bit, 7, areas[a]);
  if (bit & 3) bit = setField(f, bit, 4 - (bit & 3), 0);
  i = bit >> 2;
  f.q[i++] = 0x1;
  int sum = 0x7;
  for (size_t j = f.count; j < i; j++) sum += f.q[j];
  f.q[i++] = (sum >> 4) & 0xF;
  f.q[i++] = sum & 0xF;
  f.q[i++] = 0;
  f.q[i++] = 0;
  f.count = i;

  return toChars(f, out, outSize);
}

size_t buildForecastFrame(uint8_t areaId, uint8_t alert,
                          const DayForecast days[FORECAST_DAYS], char *out,
                          size_t outSize) {
  if (!days || !out || areaId == 0 || areaId > 127) return 0;
  Quartets f;
  memset(&f, 0, sizeof(f));

  // En-tête : l'encodeur de référence utilise le type 0 dès 5 jours
  f.q[0] = 0x0;
  f.q[1] = (areaId >> 4) & 0xF;
  f.q[2] = areaId & 0xF;
  f.q[3] = alert & 0xF;
  f.q[4] = 0x4;
  f.q[5] = checksumLow(f.q, 5);
  f.count = 6;

  for (size_t d = 0; d < FORECAST_DAYS; d++) {
    uint8_t *b = &f.q[f.count];
    const uint8_t low = tempToBcd(days[d].low);
    const uint8_t high = tempToBcd(days[d].high);
    b[0] = low >> 4;
    b[1] = low & 0xF;
    b[2] = high >> 4;
    b[3] = high & 0xF;
    for (int p = 0; p < 5; p++) {
      b[4 + p * 2] = days[d].picto >> 4;
      b[5 + p * 2] = days[d].picto & 0xF;
    }
    b[14] = checksumLow(b, 14);
    f.count += 15;
  }

  return toChars(f, out, outSize);
}

uint8_t pictoFromWmoCode(int code) {
  switch (code) {
    case 0: return 0;
    case 1: return 1;
    case 2: return 2;
    case 3: return 3;
    case 45: return 25;
    case 48: return 32;
    case 51: return 7;
    case 53: return 8;
    case 55: return 9;
    case 56: return 18;
    case 57: return 19;
    case 61: return 4;
    case 63: return 5;
    case 65: return 6;
    case 66: return 34;
    case 67: return 35;
    case 71: case 73: case 77: case 85: return 16;
    case 75: case 86: return 17;
    case 80: return 10;
    case 81: return 11;
    case 82: return 12;
    case 95: return 13;
    case 96: return 14;
    case 99: return 15;
    default: return 1;
  }
}

}  // namespace starmeteo
