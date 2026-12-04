[![English](https://img.shields.io/badge/Language-English-red)](README.md) [![Français](https://img.shields.io/badge/Langue-Fran%C3%A7ais-blue)](#)

<p align="center">
  <img src="custom_components/friendly_namer/brand/icon@2x.png" alt="Logo Friendly Namer" width="144" />
</p>

# Friendly Namer pour Home Assistant 🏷️
[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/Adrien40/ha-friendly-namer)](https://github.com/Adrien40/ha-friendly-namer/releases)
[![Licence : GPL v3](https://img.shields.io/badge/Licence-GPLv3-blue.svg)](https://github.com/Adrien40/ha-friendly-namer/blob/main/LICENSE)
[![Tests](https://img.shields.io/github/actions/workflow/status/Adrien40/ha-friendly-namer/tests.yaml?branch=main&label=tests)](https://github.com/Adrien40/ha-friendly-namer/actions/workflows/tests.yaml)
[![HACS](https://img.shields.io/github/actions/workflow/status/Adrien40/ha-friendly-namer/hacs.yaml?branch=main&label=hacs)](https://github.com/Adrien40/ha-friendly-namer/actions/workflows/hacs.yaml)
[![Hassfest](https://img.shields.io/github/actions/workflow/status/Adrien40/ha-friendly-namer/hassfest.yaml?branch=main&label=hassfest)](https://github.com/Adrien40/ha-friendly-namer/actions/workflows/hassfest.yaml)
[![Linting](https://img.shields.io/github/actions/workflow/status/Adrien40/ha-friendly-namer/ruff.yaml?branch=main&label=lint)](https://github.com/Adrien40/ha-friendly-namer/actions/workflows/ruff.yaml)
[![Typing](https://img.shields.io/github/actions/workflow/status/Adrien40/ha-friendly-namer/mypy.yaml?branch=main&label=mypy%20--strict)](https://github.com/Adrien40/ha-friendly-namer/actions/workflows/mypy.yaml)

**Friendly Namer** est une intégration Home Assistant 100 % locale accompagnée d'une carte Lovelace embarquée qui détecte les entités aux noms techniques cryptiques, prévisualise des noms conviviaux clairs, applique les renommages par lot en toute sécurité et restaure les noms d'origine en un clic — **sans jamais modifier `entity_id` ni `unique_id`**. 🛡️

Si ce projet vous est utile, vous pouvez soutenir son développement 🙏

<a href="https://www.buymeacoffee.com/adrien40"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" width="160"></a>

## Pourquoi Friendly Namer ?

Avec le modèle de nommage moderne de Home Assistant (`has_entity_name`), de nombreuses intégrations locales (Zigbee2MQTT, ZHA, Modbus, ESPHome) créent des entités portant des identifiants techniques (`sensor.zlinky_tic_east`, `sensor.zlinky_tic_easf01`, `switch.relay_l1`) tout en affichant un nom générique issu de leur `device_class` (`Énergie`, `Puissance`, `Commutateur`).

Friendly Namer met uniquement à jour la propriété `name` dans le registre des entités (plus la désactivation optionnelle `disabled_by` pour les registres inutilisés à zéro), en préservant intégralement l'historique Recorder, les statistiques long terme, les automatisations, les scripts et le tableau de bord Énergie.

---

## ⚡ En résumé

- 🛡️ **Zéro mutation d'identifiant** : ne modifie jamais `entity_id` ni `unique_id`.
- 💾 **Sauvegardes persistantes et idempotentes** : enregistre `original_name` et `original_disabled_by` dans `.storage/friendly_namer.backups` avant la toute première modification.
- ↩️ **Restauration en un clic** : rétablit chaque entité modifiée dans son état exact d'origine (y compris `name=None`).
- 🧩 **Profils intégrés** :
  - **LiXee ZLinky_TIC (`lixee_zlinky_tic`)** : dictionnaire complet TIC Enedis Standard & Historique (monophasé et triphasé, propriétés internes Zigbee2MQTT & codes TIC, ZHA, plus `Linkquality`), avec adaptation automatique au contrat (`Base`, `HP/HC`, `Tempo`) et à la topologie (monophasé sans « phase 1 »), et désactivation sécurisée des registres inutilisés à `0`.
  - **SolarEdge Modbus (`solaredge_modbus`)** : libellés clairs pour la puissance/énergie AC/DC, les tensions/courants par phase, la température, le statut et la limite de puissance.
  - **Zigbee2MQTT multi-canaux (`zigbee2mqtt_generic`)** : clarification des voies (`l1`–`l4`, `left`, `center`, `right`).
  - **Règles regex personnalisées (`custom_rules`)** : règles `motif_regex => remplacement` validées à la configuration.
  - **Tous les profils (`all`)** : exécute les profils matériels spécialisés avant les règles génériques et personnalisées.
- **Trois styles et deux langues (`fr` / `en`)** :
  - `human_only` *(par défaut)* : ex. `Énergie soutirée totale` / `Total imported energy`
  - `descriptive_with_code` : ex. `Énergie soutirée totale (EAST)` / `Total imported energy (EAST)`
  - `compact_with_code` : ex. `Soutirage total (EAST)` / `Total import (EAST)`
- **Préfixe optionnel (`name_prefix`)** : texte fixe ou jeton dynamique `{device}`.
- **Carte Lovelace embarquée (`custom:friendly-namer-card`)** : servie automatiquement sur `/friendly_namer/friendly-namer-card.js` avec éditeur visuel intégré et grille 24 colonnes par défaut.

---

## Installation

### Via HACS (recommandé)

1. Ouvrez **HACS** dans Home Assistant.
2. Allez dans **Intégrations**, ouvrez le menu (`⋮`) en haut à droite et sélectionnez **Dépôts personnalisés**.
3. Ajoutez `https://github.com/Adrien40/ha-friendly-namer` avec la catégorie **Intégration**.
4. Installez **Friendly Namer** et redémarrez Home Assistant.

### Installation manuelle

1. Copiez le dossier `custom_components/friendly_namer` dans `<config>/custom_components/`.
2. Redémarrez Home Assistant.

---

## Configuration & Carte Lovelace

1. Allez dans **Paramètres > Appareils et services > Ajouter une intégration** et sélectionnez **Friendly Namer**.
2. Pour la carte, ajoutez la ressource `/friendly_namer/friendly-namer-card.js` (**Module JavaScript**) dans **Paramètres > Tableaux de bord > Ressources**, puis ajoutez **Friendly Namer** depuis le sélecteur de cartes.

Voir aussi la [documentation anglaise complète](README.md) et le [journal des modifications](CHANGELOG.fr.md).

---

### 🌐 Langues supportées

L'intégration et la carte Lovelace embarquée sont entièrement disponibles en **Français** <img src="https://hatscripts.github.io/circle-flags/flags/fr.svg" width="16" valign="middle"> et en **Anglais** <img src="https://hatscripts.github.io/circle-flags/flags/gb.svg" width="16" valign="middle">.

Si vous souhaitez voir l'intégration traduite dans une autre langue ou contribuer à une traduction, n'hésitez pas à ouvrir une [issue](https://github.com/Adrien40/ha-friendly-namer/issues) ou à me contacter directement sur GitHub.

---

### 🤝 Contributions et Support

Pour signaler un bug ou proposer une fonctionnalité, merci d'ouvrir une [Issue](https://github.com/Adrien40/ha-friendly-namer/issues) sur ce dépôt.

### ⚖️ Licence et Avertissement

Ce projet est sous licence **GPLv3**. Il s'agit d'un projet open-source indépendant, sans affiliation officielle avec Enedis, LiXee, SolarEdge ou Zigbee2MQTT. L'utilisation de ce logiciel se fait à votre entière discrétion.

---

**Développé avec ❤️ par @Adrien40**

<a href="https://www.buymeacoffee.com/adrien40"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" width="180"></a>
