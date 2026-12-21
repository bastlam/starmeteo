# Carte support StarMeteo — révision A

**Prototype non testé sur matériel.** Le ZIP contient les fichiers de fabrication
d'un PCB nu, pas une validation du fonctionnement radio ou de la compatibilité
avec tous les ESP32 « 38 broches ». Ne pas commander avant les vérifications
mécaniques ci-dessous. Le panier AliExpress n'a pas été modifié pour cette carte.

## Fichiers

- `starmeteo-carrier-rev-a-gerber.zip` : cuivre, vernis, sérigraphie, contour
  et perçages métallisés/non métallisés séparés, à transmettre au fabricant.
- `starmeteo-carrier.kicad_pro`, `.kicad_sch`, `.kicad_pcb` :
  projet, schéma complet et PCB routé, éditables avec **KiCad 9**.
- `StarMeteo.pretty`, `StarMeteo.kicad_sym` et les deux tables de bibliothèques :
  empreintes et symboles locaux ; aucun téléchargement nécessaire pour les ouvrir.
- `schematic.pdf` : schéma lisible ; `assembly-1to1.pdf` : implantation vue
  de dessus, à imprimer à **100 %, sans ajustement à la page**.
- `bom.csv`, `connections.csv` : composants et connexions broche par broche.
- `drc.json`, `erc.json`, `fabrication-manifest.json` : rapports et empreintes
  SHA-256 des sources et fichiers de fabrication.

Le dossier parent contient une **autre étude**, à ESP32 nu et filtre RF :
ses `bom.csv`, `netlist.csv` et `schematic.svg` ne décrivent pas cette carte.

## Modules imposés par cette implantation

**ESP32 : Espressif ESP32-DevKitC-32E V4**, ou clone dont les dimensions ET
le brochage sont strictement identiques :

- deux rangées de 19 contacts, pas de 2,54 mm ;
- entraxe transversal **25,40 mm**, premier au dernier contact **45,72 mm** ;
- vue de dessus, antenne en haut : J1 à gauche commence par `3V3, EN, VP, VN`
  et finit par `CMD, 5V` ; J2 à droite commence par `GND, IO23, IO22, TX`
  et finit par `D0, CLK` ;
- antenne au-dessus de l'encoche, USB à l'autre extrémité.

Les ESP32 du panier n'ont **pas été vérifiés mécaniquement**. Superposer les
barrettes au gabarit imprimé et comparer **chaque étiquette**, pas uniquement
le nombre de broches. Un ESP32 30 broches ou une carte 38 broches d'un autre
entraxe ne convient pas. Deux supports femelles 1×19, pas 2,54 mm, hauteur
d'environ 8,5 mm, permettent de retirer l'ESP32 et de dégager son câble USB.

**Radio : Ai-Thinker Ra-02 SX1278 nu, 17 × 16 mm, 16 pastilles au pas de 2 mm,
avec connecteur IPEX intégré.** Ce n'est pas un breakout à barrettes.
La fiche fabricant annonce **410–525 MHz** et des caractéristiques à 470 MHz :
466,20625 MHz appartient donc à la plage documentée du module, pas seulement
à celle de la puce. Les performances FSK exactes restent à mesurer.

**Ne pas monter le NiceRF LoRa1278-C1-470 du panier** : son brochage est différent
et sa plage annoncée commence à 470 MHz. Un Ra-01 ne convient pas non plus :
la broche 1 du Ra-02 est une masse, celle du Ra-01 est l'antenne.

Le firmware SX1278 existant conserve ses GPIO et `PagerClient` ; aucune
adaptation RF69 n'est nécessaire. Conserver initialement `TX_POWER_DBM = 2`.

## Composants à ajouter pour deux exemplaires

La colonne « unité » vaut pour un PCB. Le tableau n'est pas un panier acheté
et le nouveau coût total, PCB et livraison compris, n'a pas été établi.

| Repères | Composant | Unité | Pour deux |
|---|---|---:|---:|
| U0 | ESP32-DevKitC V4 compatible vérifié | 1 | 2 |
| J1, J2 | Supports femelles 1×19, pas 2,54 mm | 2 | 4 |
| U1 | Ai-Thinker Ra-02 avec IPEX, version 410–525 MHz | 1 | 2 |
| U2 | **MCP1700-3302E/TO**, 3,3 V, TO-92, 250 mA | 1 | 2 |
| C1, C2 | 1 µF X7R, ≥10 V, radial, pas 2,5 mm, enveloppe ≤5 × 2,5 mm | 2 | 4 |
| C3 | 100 nF X7R, ≥10 V, même encombrement | 1 | 2 |
| C4 | 47 µF, ≥10 V, électrolytique, Ø≤5 mm, pas 2 mm | 1 | 2 |
| R1 | 1 kΩ, axial 1/4 W, pas 7,62 mm | 1 | 2 |
| R2, R3, R4 | 10 kΩ, axial 1/4 W, pas 7,62 mm | 3 | 6 |
| D1 | LED Ø3 mm, pas 2,54 mm | 1 | 2 |
| SW1 | Poussoir traversant 6×6 mm, quatre pattes, entraxes 6,5 × 4,5 mm | 1 | 2 |
| H1–H4 | Entretoises/vis M3, trous non métallisés Ø3,2 mm | 4 | 8 |

Ajouter alimentation USB 5 V régulée ≥1 A, câble de données micro-USB et
liaison RF adaptée au connecteur IPEX : par exemple pigtail IPEX vers SMA et
charge fictive 50 Ω pour les essais. L'antenne ressort du panier ne se branche
pas directement sur l'IPEX. Ne pas présumer de son adaptation à 466 MHz.

U2 alimente **uniquement la radio** depuis le 5 V USB du DevKit ; sa sortie
n'est pas reliée au 3V3 du DevKit. Le Ra-02 demande environ 100 mA à forte
puissance ; le MCP1700 offre une capacité nominale de 250 mA. Il faut monter
C1/C2 céramique pour la stabilité, pas les remplacer par les seuls
électrolytiques d'un assortiment. Aucun composant 0402 n'est requis.

## Commande du PCB nu

| Paramètre | Valeur |
|---|---|
| Quantité | 2 utiles ; certains fabricants imposent un lot de 5 |
| Dimensions maximales | **88 × 67 mm**, avec encoche d'antenne sur le bord haut |
| Couches | 2 |
| Matériau / épaisseur | FR-4, 1,6 mm |
| Cuivre | 35 µm / 1 oz |
| Finition | HASL sans plomb ou ENIG |
| Vernis / sérigraphie | Deux faces / dessus utilisé |
| Largeur minimale des pistes | 0,30 mm sur cette révision |
| Isolement minimal demandé | 0,20 mm |
| Vias | Ø0,70 mm, perçage Ø0,30 mm |
| Perçages | Utiliser les deux Excellon PTH et NPTH, unités mm |
| Impédance contrôlée | Non : aucune piste RF sur cette carte support |
| Assemblage usine | Non, PCB nu à souder |

Dans l'aperçu du fabricant, vérifier les **deux cuivres**, le contour fermé
avec encoche, les 38 trous des supports, les quatre trous M3 et les
perçages traversants. Le connecteur IPEX et l'adaptation RF restent sur U1 :
le filtre C-L-C esquissé dans le dossier parent n'est pas implanté ici.

## Assemblage et première alimentation

1. Souder résistances, supports femelles, régulateur, condensateurs, LED et
   bouton. Suivre la forme du TO-92 sur l'implantation : U2 a pour broches
   **1 = GND, 2 = entrée 5 V, 3 = sortie 3,3 V**. Un autre régulateur TO-92
   peut avoir un brochage incompatible.
2. Respecter C4 (`+` côté broche 1) et D1 (cathode courte/méplat côté `K`).
   Les deux pattes portant le même numéro sur SW1 sont reliées ; l'appui
   relie les groupes 1 et 2.
3. Avant de monter U1 et U0, contrôler les résistances entre les rails et
   la masse, puis vérifier le brochage des supports au multimètre.
4. Pour tester le LDO seul, utiliser provisoirement une alimentation 5 V
   **limitée en courant**, raccordée entre J1-19 et J1-14, sans ESP32 ni USB.
   Vérifier environ 3,3 V sur U1-3 ; couper et retirer cette alimentation.
5. Souder le Ra-02, IPEX en haut à gauche comme sur le schéma fabricant,
   puis insérer l'ESP32 dans le bon sens. Tous les composants sont côté dessus.
   Les castellations au pas de 2 mm demandent flux et fer fin.
6. Alimenter ensuite **uniquement par l'USB du DevKit**. Ne pas injecter
   simultanément une autre alimentation sur les barrettes. Brancher la
   charge 50 Ω avant toute émission ; vérifier absence d'échauffement.
7. Valider fréquence, excursion, spectre/harmoniques et décodage POCSAG avec
   le matériel de mesure approprié. Les contrôles CAO ne les garantissent pas.

Le PCB déborde sous l'extrémité USB : vérifier le passage mécanique du câble
avec les supports choisis. L'encoche doit laisser l'antenne PCB de l'ESP32
hors du support ; ne pas placer de métal ou de boîtier conducteur à proximité.
Les émissions à 466 MHz nécessitent les autorisations applicables : la faible
puissance ne constitue pas une exemption.

## Reproduction des exports

Sous Linux/WSL avec KiCad 9, ses bibliothèques d'empreintes et Python `pcbnew` :

```sh
# Ces commandes remplacent le placement/routage existant : ne pas les lancer
# sur une version modifiée manuellement sans en conserver une copie.
python3 generate.py
freerouting-cli -de starmeteo-carrier.dsn -do starmeteo-carrier.ses -mp 8 -mt 2
python3 generate.py --fill

# Pour réexporter le PCB existant, sans le rerouter :
python3 generate.py --export
```

Le routage initial utilise Freerouting CLI 2.6.0. L'export est interrompu si
l'ERC ou le DRC, **parité schéma/PCB comprise**, signale une violation.
Les plans de masse sont remplis dans le fichier livré. La génération complète
contrôle aussi les affectations de pastilles à partir de la netlist KiCad.
Les empreintes n'incluent pas de modèles 3D de composants.

## Références et attribution

- [Espressif : guide et brochage DevKitC V4](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html).
- [Espressif : dimensions](https://dl.espressif.com/dl/schematics/esp32_devkitc_v4_dimensions.pdf).
- [Ai-Thinker : fiche Ra-02 V1.1, distribuée par DigiKey](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8827/RA-02.pdf),
  page 2 : plage du module et mesures à 433/470 MHz.
- [Manuel Ra-01/Ra-02, distribué par Hestore](https://www.hestore.hu/prod_getfile.php?id=17168),
  pages 4–5 du PDF : brochage et mécanique ; le dessin donne la vue de dessus.
- [Microchip MCP1700](https://www.microchip.com/en-us/product/MCP1700),
  fiche 20001826 et variante **3302E/TO**, non interchangeable avec un 78L33.
- Empreintes dérivées des [bibliothèques KiCad 9.0.2](https://gitlab.com/kicad/libraries/kicad-footprints),
  sous [CC BY-SA 4.0 avec exception KiCad](https://www.kicad.org/libraries/license/).
  L'empreinte locale Ra-02 reprend les pastilles mécaniques `Ai-Thinker-Ra-01-LoRa`,
  avec identification corrigée ; son brochage électrique est celui du **Ra-02**.
  Les symboles locaux sont créés pour ce projet.
