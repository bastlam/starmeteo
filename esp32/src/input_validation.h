#pragma once

#include <ctype.h>
#include <errno.h>
#include <math.h>
#include <stdint.h>
#include <stdlib.h>

inline bool parseInteger(const char *text, int minValue, int maxValue, int &out) {
  if (!text || !*text) return false;
  char *end;
  errno = 0;
  long value = strtol(text, &end, 10);
  if (end == text || errno == ERANGE) return false;
  while (isspace((unsigned char)*end)) ++end;
  if (*end || value < minValue || value > maxValue) return false;
  out = (int)value;
  return true;
}

inline bool parseReal(const char *text, float minValue, float maxValue, float &out) {
  if (!text || !*text) return false;
  char *end;
  errno = 0;
  float value = strtof(text, &end);
  if (end == text || errno == ERANGE || !isfinite(value)) return false;
  while (isspace((unsigned char)*end)) ++end;
  if (*end || value < minValue || value > maxValue) return false;
  out = value;
  return true;
}

inline bool parseSchedule(const char *text, int maxValue, uint64_t &mask) {
  if (!text || maxValue < 0 || maxValue > 62) return false;
  const char *p = text;
  while (isspace((unsigned char)*p)) ++p;
  if (*p == '*') {
    ++p;
    while (isspace((unsigned char)*p)) ++p;
    if (*p) return false;
    mask = (1ULL << (maxValue + 1)) - 1;
    return true;
  }
  uint64_t result = 0;
  for (;;) {
    while (isspace((unsigned char)*p)) ++p;
    if (!isdigit((unsigned char)*p)) return false;
    int lo = 0;
    while (isdigit((unsigned char)*p)) {
      lo = lo * 10 + (*p++ - '0');
      if (lo > maxValue) return false;
    }
    int hi = lo;
    if (*p == '-') {
      ++p;
      if (!isdigit((unsigned char)*p)) return false;
      hi = 0;
      while (isdigit((unsigned char)*p)) {
        hi = hi * 10 + (*p++ - '0');
        if (hi > maxValue) return false;
      }
    }
    if (lo > hi) return false;
    for (int i = lo; i <= hi; ++i) result |= 1ULL << i;
    while (isspace((unsigned char)*p)) ++p;
    if (!*p) break;
    if (*p++ != ',') return false;
  }
  mask = result;
  return true;
}

inline bool validRadioSettings(float frequency, int power) {
  return frequency >= 137 && frequency <= 525 &&
         ((power >= 2 && power <= 17) || power == 20);
}
