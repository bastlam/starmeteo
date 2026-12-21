# StarMeteo V2

Service de transmission POCSAG pour station météo StarMeteo sur Raspberry Pi.
Il récupère les prévisions sur Open-Meteo, encode les trames avec `rf-tools`,
les émet avec `rpitx` et pilote l'ensemble via un service systemd.

La planification est gérée directement par le service et reste configurable
dans la TUI. Aucune entrée `crontab` n'est nécessaire.

## Journaux

Le journal systemd conserve uniquement les événements du service et une ligne
résumée avec la date et les trames de chaque transmission :

```sh
journalctl -u starmeteo-v2.service
```

Le détail technique complet de la dernière transmission est conservé dans
`logs/last-transmission.log`. Ce fichier est remplacé à chaque envoi et contient
les commandes, la trame encodée, les prévisions et la sortie de `pocsag`.

Dans `starmeteo-config`, utilisez la touche `0` pour le consulter.

## Câblage de l'antenne

`rpitx` utilise le signal **GPIO 4**, soit la **broche physique 7** du
connecteur 40 broches, comme sortie RF. Selon le modèle de Raspberry Pi, le
repérage peut être contrôlé avec le schéma de brochage BCM
([schéma](https://elinux.org/RPi_Low-level_peripherals#General_Purpose_Input.2FOutput_.28GPIO.29)) :

- coupez l'alimentation du Raspberry Pi ;
- repérez la broche physique **7 (GPIO 4, BCM 4 / GPCLK0)**, à côté du +5 V et
  de la masse, sans la confondre avec une autre broche 3,3 V ;
- connectez sur cette seule broche un court fil conducteur servant d'antenne ;
- le fil n'a pas besoin d'être relié à la masse ;
- redémarrez le Raspberry Pi après le câblage.

![Antenne filaire reliée au GPIO 4 du Raspberry Pi 3B](docs/rpbi3b.jpg)

La longueur optimale dépend de la fréquence. Quelques centimètres suffisent
pour les essais locaux indiqués par le projet
[f5oeo/rpitx](https://github.com/f5oeo/rpitx#hardware). Pour une installation
permanente, utilisez un filtre passe-bande adapté et une antenne accordée afin
de limiter les harmoniques et les rayonnements hors bande. `rpitx` est un
émetteur expérimental : vérifiez les limites de puissance, de fréquence et
d'autorisation applicables dans votre pays avant toute émission.

## Installation

Copier le dossier sur le Raspberry Pi dans
`/home/VOTRE_UTILISATEUR/starmeteoV2`, puis adapter et exécuter :

```sh
sudo /home/VOTRE_UTILISATEUR/starmeteoV2/install.sh
```

L'installation :

1. compile l'encodeur `starmeteo` depuis la version de `jfdelnero/rf-tools`
   épinglée dans `vendor/rf-tools` ;
2. compile `pocsag` et `librpitx` depuis les versions rpitx épinglées ;
3. crée `config.json` uniquement s'il n'existe pas ;
4. active le service systemd `starmeteo-v2.service`, qui assure seul la
   planification automatique sans entrée crontab.

## Configuration

```sh
starmeteo-config
```

La TUI configure la localisation GPS, le fuseau horaire, le modèle météo, les
deux planifications cron, la zone, la fréquence et le nombre de répétitions.
La configuration est enregistrée atomiquement dans `config.json` et le service
la relit automatiquement. La TUI permet aussi de suspendre ou de réactiver les
émissions automatiques.

Le menu `4` configure séparément le serveur HTTP : activation, port, nom
d'utilisateur et mot de passe. Lorsque le serveur est activé, ouvrez
`http://ADRESSE_DU_RASPBERRY_PI:PORT/` et authentifiez-vous avec ces
identifiants. Le serveur est intégré au démon systemd et ne nécessite aucun
service ni paquet supplémentaire.

L'interface web permet de modifier toutes les options de la TUI, à l'exception
des paramètres HTTP eux-mêmes. Elle donne également accès aux
prévisualisations, aux émissions manuelles et au détail de la dernière
transmission. Les identifiants sont stockés dans `config.json`, dont les droits
doivent rester limités à l'utilisateur d'installation (le fichier est créé en
mode `0640`). HTTP Basic n'est pas chiffré : limitez donc l'accès au réseau local
de confiance ou placez le service derrière un proxy HTTPS.

Les commandes de prévisualisation ne déclenchent aucune émission RF. Elles
permettent de vérifier les prévisions récupérées et les arguments générés avant
un test sur la station.

Les planifications sont des expressions cron à cinq champs :

```text
minute heure jour-du-mois mois jour-de-semaine
0,1    *    *           *    *
```

## Commandes utiles

```sh
systemctl status starmeteo-v2.service
journalctl -u starmeteo-v2.service -f
sudo systemctl restart starmeteo-v2.service
/home/VOTRE_UTILISATEUR/starmeteoV2/starmeteo_v2.py --config /home/VOTRE_UTILISATEUR/starmeteoV2/config.json transmit --frame both --dry-run
```

## Désinstallation

Pour arrêter et retirer uniquement le service, son unité systemd et le
lanceur de TUI, tout en conservant les sources et la configuration :

```sh
sudo /home/VOTRE_UTILISATEUR/starmeteoV2/uninstall.sh
```

Pour supprimer également `/home/VOTRE_UTILISATEUR/starmeteoV2`, y compris les
binaires :

```sh
sudo /home/VOTRE_UTILISATEUR/starmeteoV2/uninstall.sh --purge
```

Le dossier historique `/home/VOTRE_UTILISATEUR/starmeteo`, s'il existe, n'est
jamais supprimé.

Le `dry-run` récupère les prévisions et génère les commandes sans émission RF.
L'émission manuelle sans `--dry-run` nécessite les privilèges root.

## Compatibilité rf-tools

La version amont récente ajoute un bloc de probabilités de pluie et attend les
codes pictogrammes en hexadécimal. V2 convertit les codes Open-Meteo en
hexadécimal et utilise `-norain` pour conserver le format cinq jours validé sur
la station.

## Sources du transmetteur

Les sources nécessaires de `f5oeo/rpitx` et `f5oeo/librpitx` sont épinglées
dans `vendor/rpitx`. Le binaire `pocsag` est compilé localement sur le
Raspberry Pi pendant l'installation ; aucun binaire ARM n'est publié dans le
dépôt.

## Mise en service

Les essais d'émission RF doivent rester courts et conformes aux contraintes
réglementaires locales. Pour valider la réception, réinitialiser la station,
attendre qu'elle passe en écoute POCSAG, puis déclencher une seule émission avec
la TUI.
