// Configuration de la station StarMeteo ESP32.
// Copier ce fichier en config.h (ignoré par git) et l'adapter.
#pragma once

#include <stdint.h>

// --- Réseau -----------------------------------------------------------------
// Les valeurs ci-dessous (Wi-Fi, localisation, horaires, radio) ne sont que les
// DÉFAUTS du premier démarrage : ensuite tout se modifie depuis la page web
// http://starmeteo.local/ (identifiant "admin", mot de passe WEB_PASSWORD).
// Si le Wi-Fi est injoignable, la carte ouvre le point d'accès AP_SSID
// (mot de passe WEB_PASSWORD) et la page est alors sur http://192.168.4.1/.
#define WEB_PASSWORD "changez-moi"  // 8 caractères minimum (exigence WPA2)
#define AP_SSID "StarMeteo-Setup"
#define WIFI_SSID "VOTRE_SSID"
#define WIFI_PASSWORD "VOTRE_MOT_DE_PASSE"
#define NTP_SERVER "pool.ntp.org"
// Fuseau POSIX (Europe/Paris)
#define TZ_POSIX "CET-1CEST,M3.5.0,M10.5.0/3"

// --- Localisation météo (Open-Meteo) -----------------------------------------
#define LATITUDE 45.7567
#define LONGITUDE 4.774
#define TIMEZONE "Europe/Paris"
#define WEATHER_MODEL "best_match"

// --- Station / radio -----------------------------------------------------------
// Module radio : RADIO_SX1278 (recommandé, spécifié jusqu'à 525 MHz) ou
// RADIO_CC1101 (version 433 MHz ; 466 MHz est hors de sa plage 387-464 MHz).
#define RADIO_SX1278 1
#define RADIO_CC1101 2
#define RADIO_CHIP RADIO_SX1278
#define AREA_ID 75
#define FREQUENCY_MHZ 466.20625f
#define BAUD_RATE 1200
#define TX_POWER_DBM 2  // SX1278 : -3 à +20 dBm ; CC1101 : -30 à +10 dBm. Rester bas.
#define TIME_REPEATS 1
#define FORECAST_REPEATS 4
#define PAUSE_BETWEEN_FRAMES_MS 3000

// --- Planification (équivalent des deux expressions cron de la version RPi) ---
// Masques de bits : bit N = minute N (0-59) ou heure N (0-23).
#define BIT(n) (1ULL << (n))
#define ALL_HOURS 0xFFFFFFULL
static const uint64_t TIME_MINUTES = BIT(0) | BIT(1);
static const uint64_t TIME_HOURS = ALL_HOURS;
static const uint64_t FORECAST_MINUTES = BIT(0) | BIT(1);
static const uint64_t FORECAST_HOURS = ALL_HOURS;

// --- Brochage (voir hardware/) ------------------------------------------------
#define PIN_LORA_SCK 18
#define PIN_LORA_MISO 19
#define PIN_LORA_MOSI 23
#define PIN_LORA_NSS 5
#define PIN_LORA_RST 14   // SX1278 uniquement (le CC1101 n'a pas de RESET câblé)
#define PIN_LORA_DIO0 26  // SX1278 : DIO0 ; CC1101 : GDO0
#define PIN_LORA_DIO1 33  // SX1278 : DIO1 ; CC1101 : GDO2
#define PIN_LED_TX 2
#define PIN_BUTTON 4  // appui = émission immédiate heure + prévisions (actif bas)
