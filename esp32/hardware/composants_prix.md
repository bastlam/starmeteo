# Composants et estimation des prix

Prix **indicatifs** en euros TTC, à l'unité, pour un exemplaire. Ils sont estimés
(non relevés en direct) : la fourchette basse correspond aux vendeurs asiatiques
(AliExpress, LCSC, délai long), la haute aux revendeurs européens (Mouser, Farnell,
Kiwi, Gotronic). À vérifier avant achat.

Schéma associé : `schematic.svg` (SX1278).
La nomenclature détaillée de la carte est dans `bom.csv`.
Ces documents sont des esquisses non vérifiées pour fabrication. Les modules
radio ne sont pas forcément interchangeables broche à broche ; C6 est indiqué
à 10 µF dans `bom.csv` et à 100 nF dans l'estimation ci-dessous : à déterminer
sur un schéma électrique complet avant commande ou réalisation.

## A. Prototype sur breadboard

| Désignation | Qté | Prix unitaire | Total |
|---|---|---|---|
| ESP32 DevKitC (ESP32-WROOM-32) | 1 | 4 – 12 € | 4 – 12 € |
| Module SX1278 Ra-02 | 1 | 4 – 12 € | 4 – 12 € |
| Antenne adaptée à 466 MHz avec SMA | 1 | 1 – 5 € | 1 – 5 € |
| Breadboard + fils Dupont | 1 | 3 – 8 € | 3 – 8 € |
| Câble USB + alimentation 5 V | 1 | 2 – 5 € | 2 – 5 € |
| LED, résistance 1 kΩ, bouton | 1 | 0,3 – 1 € | 0,3 – 1 € |
| **Total prototype** | | | **≈ 14 – 43 €** |

## B. Carte dédiée (composants)

| Réf. | Désignation | Qté | Total |
|---|---|---|---|
| U1 | ESP32-WROOM-32E | 1 | 3,5 – 5 € |
| U2 | AP2112K-3.3 | 1 | 0,25 – 0,5 € |
| U3 | CP2102N-A02-GQFN24 (ou CH340C) | 1 | 1,5 – 2,5 € |
| U4 | Module SX1278 Ra-02 | 1 | 4 – 12 € |
| D2 | USBLC6-2SC6 | 1 | 0,3 – 0,6 € |
| J1 | USB-C 16 broches | 1 | 0,2 – 0,5 € |
| J2 | SMA femelle bord de carte | 1 | 0,5 – 1,5 € |
| Q1, Q2 | MMBT3904 | 2 | 0,2 – 0,6 € |
| C1, C2, C4 | 10 µF 0805 | 3 | 0,3 – 0,9 € |
| C3, C5, C6 | 100 nF 0402 | 3 | 0,1 – 0,3 € |
| C9 | 1 µF 0402 | 1 | 0,05 – 0,1 € |
| C7, C8 | 5,6 pF C0G 0402 | 2 | 0,1 – 0,4 € |
| L1 | 27 nH 0402 | 1 | 0,1 – 0,4 € |
| R1–R5 et bases de Q1/Q2 | 10 k, 5,1 k, 1 k (7 pièces) | 7 | 0,1 – 0,3 € |
| D1 | LED 0603 | 1 | 0,05 – 0,15 € |
| SW1–SW3 | Boutons tactiles | 3 | 0,3 – 0,9 € |
| | **Sous-total composants** | | **≈ 11,6 – 26,7 €** |

## C. Fabrication et accessoires (carte dédiée)

| Poste | Prix |
|---|---|
| PCB 2 couches, 5 exemplaires (JLCPCB ou équivalent) | 2 – 8 € |
| Frais de port PCB | 3 – 15 € |
| Antenne adaptée à 466 MHz avec SMA | 1 – 5 € |
| Boîtier | 3 – 10 € |
| Alimentation USB 5 V | 3 – 8 € |
| **Total accessoires et fabrication** | **≈ 12 – 46 €** |

**Première carte complète : environ 24 – 73 €**, selon les hypothèses ci-dessus.

## D. Outils de validation (facultatifs, réutilisables)

| Outil | Usage | Prix |
|---|---|---|
| Clé SDR RTL-SDR | Vérifier fréquence, excursion et décoder le POCSAG | 25 – 40 € |
| Charge fictive 50 Ω SMA | Essais sans rayonnement | 5 – 10 € |
| NanoVNA | Régler le filtre passe-bas | 50 – 70 € |

## Remarques

- Un prototype sur breadboard ne garantit pas la fiabilité d'une installation
  permanente ; celle-ci reste à évaluer après validation électrique et radio.
- La fabrication assemblée (JLCPCB SMT) ajoute environ 15 à 30 € de frais fixes ;
  elle n'est pas incluse ci-dessus.
