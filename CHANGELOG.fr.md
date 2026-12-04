# Journal des modifications

Toutes les modifications notables de **Friendly Namer** (`ha-friendly-namer`) sont documentées dans ce fichier.

Le format suit [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/) et le projet respecte le [Gestionnaire sémantique de version](https://semver.org/lang/fr/).

## [Non publié]

### Ajouté
- Éditeur visuel pour la carte Lovelace, disposition 24 colonnes par défaut, tuiles KPI colorées, pastilles de statut/profil traduites et affichage de la version (`CARD_VERSION`).
- Préfixe optionnel des noms conviviaux (`name_prefix`) avec texte fixe ou jeton `{device}`.
- Icônes locales `brand/` (`icon.png`, `icon@2x.png`, `logo.png`, `logo@2x.png`) pour Home Assistant 2026.3+.
- `ZLinky_TIC` : prise en charge de toutes les propriétés MQTT internes Zigbee2MQTT (`current_summ_delivered`, `apparent_power`, `rms_voltage`, etc.), `Linkquality`, suffixe court `_date` et détection via le libellé d'origine (`EAST`, `CCASN-1`, `IINST`, etc.).
- Documentation française (`README.fr.md`, `CHANGELOG.fr.md`) et `.gitattributes`.

### Modifié
- Libellés naturels et style `human_only` par défaut.
- `ZLinky_TIC` : en monophasé, `URMS1`/`IRMS1`/`UMOY1` deviennent `Tension`, `Courant`, `Tension moyenne` (sans « phase 1 »).
- `ZLinky_TIC` : la détection de contrat priorise le calendrier (`NGTF`, `OPTARIF`) sur la période en cours (`LTARF`, `PTEC`) et reconnaît les couleurs/périodes Tempo.
- `CCASN`, `CCASN-1`, `CCAIN`, `CCAIN-1` incluent `- Puissance` (`- Power`) pour rester trouvables par recherche.

### Corrigé
- Traduction complète des statuts, profils et erreurs WebSocket.
- `disable_unused` ne propose plus de désactiver un index énergétique tant qu'il ne vaut pas exactement `0` (les index non nuls, `unknown` ou `unavailable` sont conservés).

## [1.0.0] - 2026-11-25

### Ajouté
- Version initiale Platinum : moteur de profils (`lixee_zlinky_tic`, `solaredge_modbus`, `zigbee2mqtt_generic`, `custom_rules`, `all`), sauvegardes idempotentes, restauration en un clic, carte Lovelace embarquée, services, API WebSocket, diagnostics et 100 % de couverture de tests.
