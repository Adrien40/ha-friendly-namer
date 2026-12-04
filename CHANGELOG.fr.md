# Journal des modifications

Toutes les modifications notables de **Friendly Namer** (`ha-friendly-namer`) sont documentées dans ce fichier.

Le format suit [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/) et le projet respecte le [Gestionnaire sémantique de version](https://semver.org/lang/fr/).

## [0.1.0] - 2026-12-04

### Ajouté
- **Moteur de profils extensibles** (`lixee_zlinky_tic`, `solaredge_modbus`, `zigbee2mqtt_generic`, `custom_rules`, `all`) avec renommage 100 % non destructif (`entity_id` et `unique_id` jamais modifiés).
- **ZLinky_TIC** : dictionnaire complet TIC Enedis Standard & Historique, toutes les propriétés MQTT internes Zigbee2MQTT (`current_summ_delivered`, `apparent_power`, `rms_voltage`, etc.), `Linkquality`, suffixe court `_date` et détection via le libellé d'origine (`EAST`, `CCASN-1`, `IINST`, etc.).
- **Adaptation intelligente au contrat et à la topologie** : priorise le calendrier tarifaire (`NGTF`, `OPTARIF`) sur la période en cours (`LTARF`, `PTEC`), reconnaît les couleurs/périodes Tempo et retire « phase 1 » en monophasé (`Tension`, `Courant`, `Tension moyenne`).
- **Sauvegardes persistantes idempotentes & restauration en un clic** (`friendly_namer.backups`) avec détection des sauvegardes orphelines dans les Réparations.
- **Carte Lovelace embarquée (`custom:friendly-namer-card`)** servie sur `/friendly_namer/friendly-namer-card.js` avec éditeur visuel, grille 24 colonnes par défaut, surcharges en ligne et affichage de version (`0.1.0`).
- **Services Home Assistant & API WebSocket** (`preview`, `apply`, `restore`), diagnostics, traductions FR/EN, typage strict (`mypy --strict`), Ruff et 100 % de couverture de tests.

### Corrigé
- `disable_unused` ne propose plus de désactiver un index énergétique tant qu'il ne vaut pas exactement `0` (les index non nuls, `unknown` ou `unavailable` sont toujours conservés).
