// Vecteurs générés avec l'encodeur de référence (vendor/rf-tools, option -rpitx
// sans l'en-tête « 25176D: ») : pio test -e native
#include <unity.h>
#include <string.h>
#include "starmeteo_frame.h"

using namespace starmeteo;

static struct tm at(int h, int m, int day) {
  struct tm t = {};
  t.tm_year = 126; t.tm_mon = 11; t.tm_mday = day; t.tm_hour = h; t.tm_min = m;
  return t;
}

void test_time_single_area() {
  char out[MAX_FRAME_CHARS]; const uint8_t a[] = {75};
  buildTimeFrame(at(14, 37, 19), a, 1, out, sizeof(out));
  TEST_ASSERT_EQUAL_STRING("m-?&6O  8&6!(0", out);
}

void test_time_five_areas() {
  char out[MAX_FRAME_CHARS]; const uint8_t a[] = {75, 91, 78, 93, 92};
  buildTimeFrame(at(14, 37, 19), a, 5, out, sizeof(out));
  TEST_ASSERT_EQUAL_STRING("m-?&6O  867;G7;p%C ", out);
}

void test_time_morning() {
  char out[MAX_FRAME_CHARS]; const uint8_t a[] = {75};
  buildTimeFrame(at(3, 5, 7), a, 1, out, sizeof(out));
  TEST_ASSERT_EQUAL_STRING("lP7!VB  8&6!(0", out);
}

void test_forecast() {
  char out[MAX_FRAME_CHARS];
  const DayForecast d[5] = {{-3, 8, 3}, {10, 22, 0x1a}, {0, 40, 1}, {5, 6, 0x23}, {12, 13, 0x12}};
  buildForecastFrame(75, 0, d, out, sizeof(out));
  TEST_ASSERT_EQUAL_STRING("!+!*-Tps P,s l4&(:&AH:&K0( ! 0$! 8148C(R,C(S4E,2$A(2$E", out);
}

void test_invalid_areas() {
  char out[MAX_FRAME_CHARS];
  const uint8_t invalid[] = {128};
  const DayForecast days[5] = {};
  TEST_ASSERT_EQUAL_INT(0, buildTimeFrame(at(3, 5, 7), invalid, 1, out, sizeof(out)));
  TEST_ASSERT_EQUAL_INT(0, buildTimeFrame(at(3, 5, 7), nullptr, 1, out, sizeof(out)));
  TEST_ASSERT_EQUAL_INT(0, buildForecastFrame(0, 0, days, out, sizeof(out)));
  TEST_ASSERT_EQUAL_INT(0, buildForecastFrame(128, 0, days, out, sizeof(out)));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_time_single_area);
  RUN_TEST(test_time_five_areas);
  RUN_TEST(test_time_morning);
  RUN_TEST(test_forecast);
  RUN_TEST(test_invalid_areas);
  return UNITY_END();
}
