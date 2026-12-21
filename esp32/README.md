# StarMeteo ESP32

Étude de portage de `starmeteo_v2.py` (Raspberry Pi + rpitx) sur ESP32,
non encore validée sur matériel ni sur la station.
Le firmware vise à récupérer les prévisions Open-Meteo, encoder les trames StarMeteo
(heure/zones et prévisions 5 jours) et les émettre en POCSAG 1200 bauds
(RIC 25176, fonction D, 466,20625 MHz, ±4,5 kHz) via un module **SX1278**.

## Pourquoi un module radio externe

`rpitx` génère la RF directement sur le GPIO 4 du Raspberry Pi. L'ESP32 n'a
aucun synthétiseur VHF/UHF : il faut un émetteur FSK. La puce SX1278 couvre
137–525 MHz, mais la plage du module assemblé doit être vérifiée séparément.
La carte support ci-dessous vise précisément l'**Ai-Thinker Ra-02**, dont la
fiche annonce 410–525 MHz. RadioLib (`PagerClient`) module le POCSAG en
déplaçant la fréquence porteuse par SPI : aucun signal DATA n'est nécessaire.

## Correspondance avec la version Raspberry Pi

| Raspberry Pi | ESP32 |
|---|---|
| `starmeteo` (C, rf-tools) | `src/starmeteo_frame.cpp` (port, sortie identique) |
| `pocsag` + `librpitx` | RadioLib `PagerClient` + SX1278 |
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
5. **Carte support** : voir [`hardware/carrier/`](hardware/carrier/README.md)
   pour le projet KiCad et les Gerber ESP32-DevKitC V4 + Ra-02. Le prototype
   reste à valider sur matériel et les clones ESP32 doivent être comparés au
   gabarit avant commande. Les SVG/CSV du dossier `hardware/` parent restent
   une autre esquisse, à ESP32 nu, non prête à fabriquer.
6. **Mise en service** : alimentation USB 5 V permanente, surveillance série.

## Câblage (module Ra-02 ↔ ESP32)

| Ra-02 | ESP32 | | Ra-02 | ESP32 |
|---|---|---|---|---|
| 3.3V | 3V3 | | NSS | GPIO5 |
| GND | GND | | RESET | GPIO14 |
| SCK | GPIO18 | | DIO0 | GPIO26 |
| MISO | GPIO19 | | DIO1 | GPIO33 |
| MOSI | GPIO23 | | Antenne | connecteur IPEX du Ra-02 |

LED d'émission : GPIO2 → 1 kΩ → LED → GND. Bouton d'émission manuelle : GPIO4 → GND.
Schéma : [`hardware/schematic.svg`](hardware/schematic.svg) (SX1278), prix estimés
[`hardware/composants_prix.md`](hardware/composants_prix.md), nomenclature
[`hardware/bom.csv`](hardware/bom.csv), connexions [`hardware/netlist.csv`](hardware/netlist.csv).

### Carte support à fabriquer

Le [dossier `hardware/carrier/`](hardware/carrier/README.md) fournit le
ZIP Gerber/Excellon, le schéma, le PCB routé, la nomenclature et un gabarit à
l'échelle 1. Carte deux couches de 88 × 67 mm, radio alimentée par un régulateur
3,3 V dédié, composants traversants hors module radio.
**Elle n'accepte pas le NiceRF LoRa1278-C1-470** et ne garantit pas la
compatibilité mécanique de tout ESP32 « 38 broches ». Aucun panier ni commande
n'est modifié par la création de ces fichiers.

### Étude RF intégrée du dossier parent : pistes à vérifier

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

- Le firmware n'a **pas été compilé ni testé sur matériel** dans cet environnement.
  Les vecteurs de l'encodeur sont comparés à la référence C ; cela ne valide ni le
  signal POCSAG ni la réception sur une station. Les versions sont épinglées
  dans `platformio.ini` (RadioLib 7.1.2).
- Le SX1278 utilise ici la sortie PA_BOOST : RadioLib accepte 2 à 17 ou 20 dBm,
  pas -3 à 20 dBm. Après un échec d'initialisation radio, la page de configuration
  reste accessible et un redémarrage est nécessaire après correction.
- Contrairement à la version Raspberry Pi, seuls les champs heure et minute sont
  configurables, pas les cinq champs cron ; l'arrondi des températures à mi-degré
  peut aussi différer (C++ et Python n'utilisent pas la même règle).
- La requête HTTPS utilise `setInsecure()` (pas de validation du certificat). Pour la
  durcir, fournir le certificat racine avec `setCACert()`.
- Alertes météo et probabilités de pluie ne sont pas émises (comme la version RPi).
- La fiche Ai-Thinker du Ra-02 annonce 410–525 MHz et documente des mesures à
  433/470 MHz ; les performances exactes à 466,20625 MHz et le spectre en FSK
  restent à mesurer. La plage de la puce ne suffit pas pour qualifier un
  autre module SX1278, notamment les variantes commerciales 433 ou 470 MHz.

## Cirkit Designer : essai logiciel partiel

La [documentation officielle](https://github.com/CirkitDesign/cirkit-designer-docs/blob/7ee7d393391c11fecb572444a37c794494f30273/docs/platforms/esp32-s3.md)
décrit la simulation Arduino de l'ESP32-S3, pas celle de l'ESP32 DevKit de ce
projet. Elle documente [l'éditeur de code et le lancement](https://github.com/CirkitDesign/cirkit-designer-docs/blob/7ee7d393391c11fecb572444a37c794494f30273/docs/tutorials/simulating-your-circuit.md),
et précise que [chaque composant nécessite son propre modèle](https://github.com/CirkitDesign/cirkit-designer-docs/blob/7ee7d393391c11fecb572444a37c794494f30273/docs/guides/simulation-support.md).
Le Wi-Fi virtuel est documenté sous le nom [CirkitWifi](https://github.com/CirkitDesign/cirkit-designer-docs/blob/7ee7d393391c11fecb572444a37c794494f30273/docs/guides/wifi-networking.md).

L'accès à l'application et à l'adresse
[www.cirkitdesigner.com/docs/](https://www.cirkitdesigner.com/docs/) n'a pas
été possible ici ; les sources GitHub ci-dessus ont été consultées. Aucun format d'import de
**projet complet** n'a été vérifié ; les SVG, PNG et Fritzing cités par
le [Component Builder](https://github.com/CirkitDesign/cirkit-designer-docs/blob/7ee7d393391c11fecb572444a37c794494f30273/docs/custom-simulation-parts/getting-started.md)
représentent une image de composant, pas une simulation de circuit. Les SVG et
CSV de `hardware/` sont donc des documents statiques, pas des fichiers de simulation.

Pour tenter un test limité de l'encodeur, sans radio, assembler un sketch autonome
depuis le dossier `esp32` :

```sh
{ cat src/starmeteo_frame.h; sed '/#include "starmeteo_frame.h"/d' src/starmeteo_frame.cpp; cat simulation/cirkit_sketch.ino; } > /tmp/starmeteo-cirkit.ino
```

Dans Cirkit Designer, créer un projet vide, ajouter une carte **ESP32-S3**
compatible simulation, coller le contenu du sketch dans l'éditeur de code,
vérifier puis lancer le simulateur. La console série à 115200 bauds devrait
afficher `Trame heure : OK` et `Trame previsions : OK`. Ce parcours n'a pas pu
être exécuté dans l'application. Il teste uniquement deux vecteurs de l'encodeur
réel, sans Wi-Fi, NTP, Web, RadioLib, SPI ni émission ou réception RF. Il ne valide
pas le firmware complet ; la disponibilité et le comportement d'un modèle SX1278
n'ont pas été établis. Une simulation fidèle nécessiterait notamment un
modèle radio et une vérification des dépendances et du brochage sur la carte simulée.

## Réglementation

466,20625 MHz n'est pas une bande libre. Les essais doivent se faire sur charge fictive
ou à très faible puissance, et toute émission réelle exige de respecter les règles
(puissance, fréquence, autorisation) du pays concerné.
