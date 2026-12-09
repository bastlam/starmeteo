# StarMeteo V2

Version service/TUI de l'installation StarMeteo, déployée séparément dans
`/home/bastien/starmeteoV2`.

## Ce qui est conservé

- aucune planification StarMeteo dans `sudo crontab` ;
- encodeur POCSAG StarMeteo, fréquence `466206250` Hz, zone `75` ;
- envoi horaire puis prévisions avec 3 secondes de pause ;
- horaires par défaut `0,1 * * * *` ;
- répétition `1` pour l'heure et `4` pour les prévisions.

## Installation

Copier le dossier sur le Raspberry Pi dans `/home/bastien/starmeteoV2`, puis :

```sh
sudo /home/bastien/starmeteoV2/install.sh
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
sudo /home/bastien/starmeteoV2/starmeteo_v2.py --config /home/bastien/starmeteoV2/config.json transmit --frame both --dry-run
```

## Désinstallation

Pour arrêter et retirer uniquement le service, son unité systemd et le
lanceur de TUI, tout en conservant les sources et la configuration :

```sh
sudo /home/bastien/starmeteoV2/uninstall.sh
```

Pour supprimer également `/home/bastien/starmeteoV2`, y compris les binaires :

```sh
sudo /home/bastien/starmeteoV2/uninstall.sh --purge
```

Le dossier historique `/home/bastien/starmeteo` n'est jamais supprimé.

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
