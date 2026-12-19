# Composants et estimation des prix

Prix **indicatifs** en euros TTC, à l'unité, pour un exemplaire. Ils sont estimés
(non relevés en direct) : la fourchette basse correspond aux vendeurs asiatiques
(AliExpress, LCSC, délai long), la haute aux revendeurs européens (Mouser, Farnell,
Kiwi, Gotronic). À vérifier avant achat.

Schémas associés : `schematic_cc1101.svg` (CC1101) et `schematic.svg` (SX1278).
La nomenclature détaillée de la carte est dans `bom.csv`.

## A. Prototype sur breadboard

| Désignation | Qté | Prix unitaire | Total |
|---|---|---|---|
| ESP32 DevKitC (ESP32-WROOM-32) | 1 | 4 – 12 € | 4 – 12 € |
| Module CC1101 433 MHz (ou SX1278 Ra-02 : 4 – 12 €) | 1 | 3 – 10 € | 3 – 10 € |
| Antenne 433 MHz avec SMA (ou fil de 15,5 cm) | 1 | 1 – 5 € | 1 – 5 € |
| Breadboard + fils Dupont | 1 | 3 – 8 € | 3 – 8 € |
| Câble USB + alimentation 5 V | 1 | 2 – 5 € | 2 – 5 € |
| LED, résistance 1 kΩ, bouton | 1 | 0,3 – 1 € | 0,3 – 1 € |
| **Total prototype** | | | **≈ 13 – 41 €** |

## B. Carte dédiée (composants)

| Réf. | Désignation | Qté | Total |
|---|---|---|---|
| U1 | ESP32-WROOM-32E | 1 | 3,5 – 5 € |
| U2 | AP2112K-3.3 | 1 | 0,25 – 0,5 € |
| U3 | CP2102N-A02-GQFN24 (ou CH340C) | 1 | 1,5 – 2,5 € |
| U4 | Module CC1101 433 MHz (SX1278 : +1 à +2 €) | 1 | 3 – 10 € |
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
| | **Sous-total composants** | | **≈ 10,5 – 24,7 €** |

## C. Fabrication et accessoires (carte dédiée)

| Poste | Prix |
|---|---|
| PCB 2 couches, 5 exemplaires (JLCPCB ou équivalent) | 2 – 8 € |
| Frais de port PCB | 3 – 15 € |
| Antenne 433 MHz SMA | 1 – 5 € |
| Boîtier | 3 – 10 € |
| Alimentation USB 5 V | 3 – 8 € |
| **Total accessoires et fabrication** | **≈ 12 – 46 €** |

**Première carte complète : environ 23 – 70 €** (cartes suivantes : environ 15 – 35 €,
car le PCB et les accessoires se partagent).

## D. Outils de validation (facultatifs, réutilisables)

| Outil | Usage | Prix |
|---|---|---|
| Clé SDR RTL-SDR | Vérifier fréquence, excursion et décoder le POCSAG | 25 – 40 € |
| Charge fictive 50 Ω SMA | Essais sans rayonnement | 5 – 10 € |
| NanoVNA | Régler le filtre passe-bas | 50 – 70 € |

## Remarques

- Le SX1278 (Ra-02) coûte 1 à 2 € de plus que le CC1101, mais il est spécifié jusqu'à
  525 MHz (le CC1101 s'arrête à 464 MHz).
- Pour limiter les coûts : le prototype (A) suffit pour un usage permanent s'il est
  monté proprement dans un boîtier.
- La fabrication assemblée (JLCPCB SMT) ajoute environ 15 à 30 € de frais fixes ;
  elle n'est pas incluse ci-dessus.
