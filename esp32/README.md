# StarMeteo ESP32

Équivalent fonctionnel de `starmeteo_v2.py` (Raspberry Pi + rpitx) sur ESP32.
L'ESP32 récupère les prévisions Open-Meteo, encode les trames StarMeteo
(heure/zones et prévisions 5 jours) et les émet en POCSAG 1200 bauds
(RIC 25176, fonction D, 466,20625 MHz, ±4,5 kHz) via un module **SX1278**.

## Pourquoi un module radio externe

`rpitx` génère la RF directement sur le GPIO 4 du Raspberry Pi. L'ESP32 n'a
aucun synthétiseur VHF/UHF : il faut un émetteur FSK. Le SX1278 (modules Ra-02 ou
RFM98W, 137–525 MHz) couvre 466 MHz. RadioLib (`PagerClient`) module le POCSAG en
déplaçant la fréquence porteuse par SPI : aucun signal DATA n'est nécessaire.

## Variante CC1101

Le firmware gère aussi un module **CC1101** : dans `config.h`, mettre
`#define RADIO_CHIP RADIO_CC1101`. Le câblage SPI est le même (voir ci-dessous).

| CC1101 | ESP32 |
|---|---|
| VCC / GND | 3V3 / GND |
| SCK, SO (MISO), SI (MOSI) | GPIO18, GPIO19, GPIO23 |
| CSN | GPIO5 |
| GDO0 | GPIO26 |
| GDO2 | GPIO33 |

RESET n'existe pas sur le module (GPIO14 inutilisé). Réserves :

- Le CC1101 « 433 MHz » est spécifié de 387 à 464 MHz : 466,2 MHz est hors plage, et
  son adaptation d'antenne est prévue pour 433 MHz. Prévoir un contrôle au récepteur.
- Puissance maximale d'environ +10 dBm (`TX_POWER_DBM` ≤ 10).
- RadioLib décale la fréquence en réécrivant les registres FREQ à chaque bit. Le
  comportement du synthétiseur du CC1101 (recalibration) à 1200 bauds n'est pas validé
  ici. Si le signal est instable, repli possible : mode asynchrone (GDO0 piloté par
  l'ESP32, 0 → +4,5 kHz, 1 → −4,5 kHz), qui demande un encodeur POCSAG propre.
- Le SX1278 reste recommandé pour ce projet.

## Correspondance avec la version Raspberry Pi

| Raspberry Pi | ESP32 |
|---|---|
| `starmeteo` (C, rf-tools) | `src/starmeteo_frame.cpp` (port, sortie identique) |
| `pocsag` + `librpitx` | RadioLib `PagerClient` + SX1278 (ou CC1101) |
| Open-Meteo (`urllib`) | `HTTPClient` + ArduinoJson |
| Cron du service systemd | horaires modifiables sur la page web (`http://starmeteo.local/`) |
| TUI `starmeteo-config` | page web de configuration + commandes série `t` `f` `p` |

## Modifier les réglages (sans reflasher)

Après le premier flash, ouvrir `http://starmeteo.local/` (ou l'IP affichée sur le
port série ; identifiant `admin`, mot de passe `WEB_PASSWORD`). On y règle
latitude/longitude, zone, minutes et heures d'émission (`0,1`, `8-18`, `*`),
répétitions, fréquence, puissance et Wi-Fi, et on peut déclencher une émission.
Les réglages sont conservés en flash ; `config.h` ne sert que de valeurs par défaut.
Si le Wi-Fi est injoignable, la carte crée le réseau `StarMeteo-Setup` (mot de passe
`WEB_PASSWORD`) et la page est sur `http://192.168.4.1/`.

## Plan de réalisation

1. **Prototype sur breadboard** : ESP32 DevKit + Ra-02, câblage ci-dessous. Charge
   fictive 50 Ω ou analyseur/récepteur à proximité ; puissance `TX_POWER_DBM` basse.
2. **Firmware** : copier `src/config.example.h` en `src/config.h`, renseigner Wi-Fi,
   coordonnées et zone, puis `pio run -t upload` et `pio device monitor`.
3. **Validation logicielle** : `pio test -e native` (vecteurs identiques à l'encodeur
   de référence) ; commande série `p` pour afficher les trames sans émettre.
4. **Validation radio** : vérifier fréquence et excursion avec un récepteur SDR et un
   décodeur POCSAG (multimon-ng), puis avec un récepteur StarMeteo.
5. **Carte dédiée** : réaliser le PCB (schéma et nomenclature dans `hardware/`),
   filtre passe-bas réglé au NanoVNA, boîtier avec connecteur SMA.
6. **Mise en service** : alimentation USB 5 V permanente, surveillance série.

## Câblage (module Ra-02 ↔ ESP32)

| Ra-02 | ESP32 | | Ra-02 | ESP32 |
|---|---|---|---|---|
| 3.3V | 3V3 | | NSS | GPIO5 |
| GND | GND | | RESET | GPIO14 |
| SCK | GPIO18 | | DIO0 | GPIO26 |
| MISO | GPIO19 | | DIO1 | GPIO33 |
| MOSI | GPIO23 | | ANT | SMA via filtre |

LED d'émission : GPIO2 → 1 kΩ → LED → GND. Bouton d'émission manuelle : GPIO4 → GND.
Schémas : [`hardware/schematic_cc1101.svg`](hardware/schematic_cc1101.svg) (CC1101),
[`hardware/schematic.svg`](hardware/schematic.svg) (SX1278), prix estimés
[`hardware/composants_prix.md`](hardware/composants_prix.md), nomenclature
[`hardware/bom.csv`](hardware/bom.csv), connexions [`hardware/netlist.csv`](hardware/netlist.csv).

### Recommandations PCB

- 2 couches, plan de masse continu côté bas, vias de masse autour du module RF.
- Piste RF courte (< 15 mm) en 50 Ω, filtre C‑L‑C (5,6 pF / 27 nH / 5,6 pF, fc ≈ 550 MHz)
  à adapter après mesure.
- Antenne ESP32 en bord de carte, sans cuivre dessous ; la tenir éloignée du SX1278.
- Découplage 100 nF + 10 µF au plus près de chaque alimentation.

## Fonctionnement du firmware

- Au démarrage : Wi-Fi, NTP (fuseau POSIX `TZ_POSIX`), initialisation radio.
- Chaque minute, comparaison aux masques `*_MINUTES` / `*_HOURS` : émission de la trame
  heure (×`TIME_REPEATS`) puis des prévisions (×`FORECAST_REPEATS`), 3 s d'écart.
- Le Wi-Fi est coupé pendant l'émission, car le cadencement des bits est logiciel
  (1200 bauds) ; il est rétabli pour la requête suivante.
- Commandes série (115200) : `t` heure, `f` prévisions, `p` aperçu sans émission.

## Limites et points d'attention

- Le firmware n'a **pas été compilé ni testé sur matériel** dans cet environnement
  (registre PlatformIO inaccessible) ; seul l'encodeur a été validé sur PC, octet pour
  octet contre l'encodeur C de référence. Les versions de bibliothèques sont épinglées
  dans `platformio.ini` (API RadioLib 7.x).
- La requête HTTPS utilise `setInsecure()` (pas de validation du certificat). Pour la
  durcir, fournir le certificat racine avec `setCACert()`.
- Alertes météo et probabilités de pluie ne sont pas émises (comme la version RPi).
- Un module Ra-02 est adapté à 433 MHz ; à 466 MHz l'adaptation est légèrement
  dégradée, ce qui suffit pour des essais locaux.

## Réglementation

466,20625 MHz n'est pas une bande libre. Les essais doivent se faire sur charge fictive
ou à très faible puissance, et toute émission réelle exige de respecter les règles
(puissance, fréquence, autorisation) du pays concerné.
