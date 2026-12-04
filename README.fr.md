<p align="center">
  <img src="custom_components/friendly_namer/brand/icon@2x.png" alt="Logo Friendly Namer" width="144" />
</p>

<p align="center">
  <a href="README.md">English</a> | <strong>Français</strong>
</p>

<p align="center">
  <a href="https://github.com/Adrien40/ha-friendly-namer/releases"><img src="https://img.shields.io/github/v/release/Adrien40/ha-friendly-namer?style=for-the-badge" alt="Version GitHub" /></a>
  <a href="https://github.com/hacs/integration"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg?style=for-the-badge" alt="HACS" /></a>
  <a href="https://www.home-assistant.io/"><img src="https://img.shields.io/badge/Home%20Assistant-2026.3%2B-41BDF5.svg?style=for-the-badge&logo=home-assistant" alt="Home Assistant" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/Adrien40/ha-friendly-namer?style=for-the-badge" alt="Licence" /></a>
</p>

# Friendly Namer (`ha-friendly-namer`)

**Friendly Namer** est une intégration Home Assistant 100 % locale accompagnée d'une carte Lovelace embarquée qui détecte les entités aux noms techniques cryptiques, prévisualise des noms conviviaux clairs, applique les renommages par lot en toute sécurité et restaure les noms d'origine en un clic — **sans jamais modifier `entity_id` ni `unique_id`**.

## Pourquoi Friendly Namer ?

Avec le modèle de nommage moderne de Home Assistant (`has_entity_name`), de nombreuses intégrations locales (Zigbee2MQTT, ZHA, Modbus, ESPHome) créent des entités portant des identifiants techniques (`sensor.zlinky_tic_east`, `sensor.zlinky_tic_easf01`, `switch.relay_l1`) tout en affichant un nom générique issu de leur `device_class` (`Énergie`, `Puissance`, `Commutateur`).

Friendly Namer met uniquement à jour la propriété `name` dans le registre des entités (plus la désactivation optionnelle `disabled_by` pour les registres inutilisés à zéro), en préservant intégralement l'historique Recorder, les statistiques long terme, les automatisations, les scripts et le tableau de bord Énergie.

---

## Fonctionnalités principales

- **Zéro mutation d'identifiant** : ne modifie jamais `entity_id` ni `unique_id`.
- **Sauvegardes persistantes et idempotentes** : enregistre `original_name` et `original_disabled_by` dans `.storage/friendly_namer.backups` avant la toute première modification.
- **Restauration en un clic** : rétablit chaque entité modifiée dans son état exact d'origine (y compris `name=None`).
- **Profils intégrés** :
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
