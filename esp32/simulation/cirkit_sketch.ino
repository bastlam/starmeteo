// À assembler avec l'encodeur réel : voir README.md, section Cirkit Designer.
#include <Arduino.h>
#include <string.h>

void setup() {
  Serial.begin(115200);
  delay(1000);
  char frame[starmeteo::MAX_FRAME_CHARS];
  struct tm date = {};
  date.tm_year = 126;
  date.tm_mon = 11;
  date.tm_mday = 19;
  date.tm_hour = 14;
  date.tm_min = 37;
  const uint8_t areas[] = {75};
  const starmeteo::DayForecast days[] = {
      {-3, 8, 3}, {10, 22, 0x1a}, {0, 40, 1}, {5, 6, 0x23}, {12, 13, 0x12}};

  bool ok = starmeteo::buildTimeFrame(date, areas, 1, frame, sizeof(frame)) &&
            strcmp(frame, "m-?&6O  8&6!(0") == 0;
  Serial.println(ok ? "Trame heure : OK" : "Trame heure : ECHEC");
  ok = starmeteo::buildForecastFrame(75, 0, days, frame, sizeof(frame)) &&
       strcmp(frame, "!+!*-Tps P,s l4&(:&AH:&K0( ! 0$! 8148C(R,C(S4E,2$A(2$E") == 0;
  Serial.println(ok ? "Trame previsions : OK" : "Trame previsions : ECHEC");
}

void loop() {
  delay(1000);
}
