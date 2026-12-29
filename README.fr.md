[![English](https://img.shields.io/badge/Language-English-red)](README.md) [![Français](https://img.shields.io/badge/Langue-Fran%C3%A7ais-blue)](#)

<p align="center">
  <img src="custom_components/friendly_namer/brand/icon@2x.png" alt="Logo Friendly Namer" width="144" />
</p>

# Friendly Namer pour Home Assistant 🏷️
[![hacs_badge](https://img.shields.io/badge/HACS-Custom-26A69A.svg)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/Adrien40/ha-friendly-namer)](https://github.com/Adrien40/ha-friendly-namer/releases)
[![Licence : GPL v3](https://img.shields.io/badge/Licence-GPLv3-blue.svg)](https://github.com/Adrien40/ha-friendly-namer/blob/main/LICENSE)
[![Quality Scale](https://img.shields.io/badge/HA%20Quality%20Scale-Platinum-e5e4e2)](https://github.com/Adrien40/ha-friendly-namer/blob/main/custom_components/friendly_namer/quality_scale.yaml)

[![Tests](https://img.shields.io/github/actions/workflow/status/Adrien40/ha-friendly-namer/tests.yaml?branch=main&label=tests)](https://github.com/Adrien40/ha-friendly-namer/actions/workflows/tests.yaml)
[![Linting](https://img.shields.io/github/actions/workflow/status/Adrien40/ha-friendly-namer/ruff.yaml?branch=main&label=lint)](https://github.com/Adrien40/ha-friendly-namer/actions/workflows/ruff.yaml)
[![Typing](https://img.shields.io/github/actions/workflow/status/Adrien40/ha-friendly-namer/mypy.yaml?branch=main&label=mypy%20--strict)](https://github.com/Adrien40/ha-friendly-namer/actions/workflows/mypy.yaml)
[![HACS](https://img.shields.io/github/actions/workflow/status/Adrien40/ha-friendly-namer/hacs.yaml?branch=main&label=hacs)](https://github.com/Adrien40/ha-friendly-namer/actions/workflows/hacs.yaml)
[![Hassfest](https://img.shields.io/github/actions/workflow/status/Adrien40/ha-friendly-namer/hassfest.yaml?branch=main&label=hassfest)](https://github.com/Adrien40/ha-friendly-namer/actions/workflows/hassfest.yaml)
[![CodeQL](https://img.shields.io/github/actions/workflow/status/Adrien40/ha-friendly-namer/codeql.yaml?branch=main&label=codeql)](https://github.com/Adrien40/ha-friendly-namer/actions/workflows/codeql.yaml)

**Friendly Namer** est une intégration Home Assistant 100 % locale accompagnée d'une carte Lovelace embarquée qui détecte les entités aux noms techniques cryptiques, prévisualise des noms conviviaux clairs, applique les renommages par lot en toute sécurité et restaure les noms d'origine en un clic — **sans jamais modifier `entity_id` ni `unique_id`**. 🛡️

Si ce projet vous est utile, vous pouvez soutenir son développement 🙏

<a href="https://www.buymeacoffee.com/adrien40"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" width="160"></a>

---

## ⚡ En résumé

- 🛡️ **Zéro mutation d'identifiant** : ne modifie jamais `entity_id` ni `unique_id`.
- 💾 **Sauvegardes persistantes et idempotentes** : enregistre `original_name` et `original_disabled_by` dans `.storage/friendly_namer.backups` avant la toute première modification ; les éditions suivantes n'écrasent jamais la sauvegarde initiale.
- ↩️ **Restauration en un clic** : rétablit chaque entité modifiée dans son état exact d'origine (y compris `name=None` pour revenir au nom par défaut de l'intégration source).
- 🧩 **Profils intégrés** :
  - **LiXee ZLinky_TIC (`lixee_zlinky_tic`)** : dictionnaire complet TIC Enedis Standard & Historique (monophasé et triphasé, propriétés internes Zigbee2MQTT & codes TIC, ZHA, plus `Linkquality`), avec adaptation automatique au contrat (`Base`, `HP/HC`, `Tempo`) et à la topologie (monophasé sans « phase 1 »), et désactivation sécurisée des registres inutilisés à `0`.
  - **SolarEdge Modbus (`solaredge_modbus`)** : libellés clairs pour la puissance/énergie AC/DC, les tensions/courants par phase, la température, le statut et la limite de puissance.
  - **Zigbee2MQTT multi-canaux (`zigbee2mqtt_generic`)** : clarification des voies numérotées (`l1`–`l4`) et directionnelles (`left`, `center`, `right`).
  - **Règles regex personnalisées (`custom_rules`)** : règles ligne par ligne `motif_regex => remplacement` validées dès la configuration.
  - **Tous les profils (`all`)** : exécute les profils matériels spécialisés avant les règles génériques et personnalisées.
- 🎨 **Trois styles et deux langues (`fr` / `en`)** :
  - `human_only` *(par défaut)* : ex. `Énergie soutirée totale` / `Total imported energy`
  - `descriptive_with_code` : ex. `Énergie soutirée totale (EAST)` / `Total imported energy (EAST)`
  - `compact_with_code` : ex. `Soutirage total (EAST)` / `Total import (EAST)`
- 🏷️ **Préfixe optionnel (`name_prefix`)** : texte fixe ou jeton dynamique `{device}`.
- 🖥️ **Carte Lovelace embarquée (`custom:friendly-namer-card`)** : servie directement sur `/friendly_namer/friendly-namer-card.js` avec éditeur visuel intégré et grille 24 colonnes par défaut.
- 🔧 **Réparations & Diagnostics** : crée automatiquement une alerte de réparation si une entité sauvegardée est supprimée, et fournit les diagnostics d'entrée et d'appareil.

---

## ✅ Intégrations et appareils pris en charge

- **LiXee ZLinky_TIC** (via **Zigbee2MQTT** ou **ZHA**, TIC Enedis Standard & Historique, monophasé et triphasé, contrats Base / HP-HC / Tempo)
- **Onduleurs SolarEdge Modbus** (puissances/énergies AC/DC, tensions/courants par phase, température, statut, limites de puissance)
- **Appareils multi-canaux Zigbee2MQTT / ZHA** (voies numérotées `l1`–`l4` et directionnelles `left`/`center`/`right`)
- **Toute intégration Home Assistant** via les **Règles regex personnalisées (`custom_rules`)**

---

## 🚀 Installation

### Via HACS (recommandé)

[![Ouvrir votre instance Home Assistant et ouvrir un dépôt dans le Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Adrien40&repository=ha-friendly-namer&category=integration)

1. Cliquez sur le bouton ci-dessus (ou ouvrez **HACS > Intégrations > `⋮` > Dépôts personnalisés** et ajoutez `https://github.com/Adrien40/ha-friendly-namer` avec la catégorie **Intégration**).
2. Installez **Friendly Namer** et redémarrez Home Assistant.

### Installation manuelle

1. Copiez le dossier `custom_components/friendly_namer` dans `<config>/custom_components/`.
2. Redémarrez Home Assistant.

---

## ⚙️ Configuration

1. Allez dans **Paramètres > Appareils et services > Ajouter une intégration**.
2. Recherchez **Friendly Namer** et sélectionnez-le.
3. Choisissez vos paramètres :
   - **Profil actif** : `all` (recommandé), `lixee_zlinky_tic`, `solaredge_modbus`, `zigbee2mqtt_generic` ou `custom_rules`.
   - **Style de nommage** : `human_only`, `descriptive_with_code` ou `compact_with_code`.
   - **Langue de nommage** : Français (`fr`) ou Anglais (`en`).
   - **Préfixe des noms** : texte optionnel ou `{device}`.
   - **Désactiver les registres inutilisés** : marque les registres inutilisés en contrat Base monophasé pour désactivation lors de l'application : les index tarifaires (`EASF02`–`EASF10`, `EASD01`–`EASD04`) uniquement s'ils valent exactement `0` (tout index non nul, `unknown` ou `unavailable` est conservé), et les registres d'énergie réactive (`ERQ1`–`ERQ4`, non facturés aux particuliers) quelle que soit leur valeur.
   - **Règles regex personnalisées** : règles `motif => remplacement` séparées par des retours à la ligne (ex. `^Temp (\d+)$ => Sonde \1`).

Tous les réglages sont modifiables à chaud via **Configurer** ou **Reconfigurer** sans jamais perdre les sauvegardes existantes.

---

## 🖥️ Configuration de la carte Lovelace embarquée

Friendly Namer enregistre automatiquement `/friendly_namer/friendly-namer-card.js` au démarrage.

### 1. Ajouter la ressource au tableau de bord

1. Allez dans **Paramètres > Tableaux de bord > Ressources** (menu `⋮` en haut à droite).
2. Cliquez sur **Ajouter une ressource** :
   - **URL** : `/friendly_namer/friendly-namer-card.js`
   - **Type de ressource** : **Module JavaScript**

### 2. Ajouter la carte à une vue

Ajoutez la carte **Friendly Namer** depuis le sélecteur de cartes ou en YAML :

```yaml
type: custom:friendly-namer-card
title: Friendly Namer
```

Depuis la carte, vous pouvez :
- Filtrer par texte (`entity_id`, appareil ou libellé), par statut (`En attente`, `Appliqué`, `Personnalisé`) ou par profil.
- Suivre les compteurs en direct (`Total`, `En attente`, `Appliqué`, `Sauvegardes`).
- Modifier n'importe quel nom proposé directement dans le tableau avant application.
- Sélectionner des lignes ou tout cocher, puis cliquer sur **Appliquer la sélection** ou **Restaurer les noms d'origine**.

---

## 🛠️ Services

### `friendly_namer.preview`

Génère une prévisualisation non destructive (`SupportsResponse.ONLY`) listant les entités détectées, les noms actuels vs proposés, les statuts et le nombre de sauvegardes actives.

```yaml
action: friendly_namer.preview
data:
  profile: all
```

### `friendly_namer.apply`

Applique les noms proposés (et les surcharges manuelles éventuelles) à toutes les entités ou à une liste ciblée `entity_ids`. Lève une `HomeAssistantError` traduite si un `entity_id` demandé n'existe pas.

```yaml
action: friendly_namer.apply
data:
  profile: lixee_zlinky_tic
  entity_ids:
    - sensor.zlinky_tic_east
    - sensor.zlinky_tic_sinsts
  overrides:
    sensor.zlinky_tic_east: "Compteur principal — Index soutiré (EAST)"
  disable_unused: true
```

### `friendly_namer.restore`

Restaure toutes les entités sauvegardées (ou une liste ciblée `entity_ids`) dans leur état exact d'origine.

```yaml
action: friendly_namer.restore
data:
  entity_ids:
    - sensor.zlinky_tic_east
```

---

## 🔌 API WebSocket

La carte embarquée communique via trois commandes WebSocket enregistrées :

- `friendly_namer/preview`
- `friendly_namer/apply`
- `friendly_namer/restore`

---

## 🎯 Cas d'usage

- **Tableau de bord Énergie propre** : remplacer les codes techniques ZLinky TIC (`EAST`, `EASF01`, `SINSTS`) par des libellés clairs en français ou en anglais sans casser les statistiques long terme.
- **Interrupteurs Zigbee multi-canaux** : différencier immédiatement les voies `l1`–`l4` ou `left`/`right` dans vos automatisations et assistants vocaux.
- **Modifications sans risque** : prévisualiser chaque renommage avant application, ajuster certains noms en ligne et revenir aux noms d'origine exacts en un clic si besoin.

---

## 🤖 Exemples d'automatisations

Prévisualiser les renommages en attente dans un script avec `response_variable` et notifier l'administrateur dès que de nouvelles entités techniques apparaissent :

```yaml
script:
  check_friendly_namer_pending:
    alias: Vérifier les entités Friendly Namer en attente
    sequence:
      - action: friendly_namer.preview
        data:
          profile: all
        response_variable: preview_result
      - condition: template
        value_template: "{{ preview_result.pending_count > 0 }}"
      - action: notify.persistent_notification
        data:
          title: Friendly Namer
          message: "{{ preview_result.pending_count }} entité(s) prête(s) à être renommée(s)."
```

---

## ⚠️ Limites connues

- **Actions réservées aux administrateurs** : tous les services (`preview`, `apply`, `restore`) et les commandes WebSocket nécessitent un compte administrateur Home Assistant.
- **Portée limitée au registre d'entités** : Friendly Namer modifie uniquement les attributs `name` et (en option) `disabled_by` dans le registre d'entités ; il ne modifie jamais les `entity_id`, `unique_id` ou noms d'appareils.
- **Ajout manuel de la ressource Lovelace** : Home Assistant impose d'ajouter une fois `/friendly_namer/friendly-namer-card.js` dans **Paramètres > Tableaux de bord > Ressources** pour utiliser la carte embarquée.

---

## 🗑️ Désinstallation

1. *(Optionnel)* Si vous souhaitez d'abord rétablir les noms d'origine, lancez `friendly_namer.restore` (ou cliquez sur **Restaurer les noms d'origine** dans la carte).
2. Supprimez l'intégration **Friendly Namer** dans **Paramètres > Appareils et services** (cela supprime automatiquement les alertes de réparation et le fichier `.storage/friendly_namer.backups`).
3. Retirez `/friendly_namer/friendly-namer-card.js` dans **Paramètres > Tableaux de bord > Ressources** et retirez la carte de vos tableaux de bord.
4. Désinstallez **Friendly Namer** dans **HACS** (ou supprimez `<config>/custom_components/friendly_namer`) puis redémarrez Home Assistant.

---

## 🐛 Dépannage

- **La carte affiche `Custom element doesn't exist: friendly-namer-card`** :
  Vérifiez que l'intégration Friendly Namer est bien configurée dans **Paramètres > Appareils et services**, que `/friendly_namer/friendly-namer-card.js` est ajouté en tant que **Module JavaScript**, puis videz le cache du navigateur (`Ctrl+F5`).
- **Notification de réparation pour sauvegardes orphelines** :
  Apparaît lorsqu'une entité renommée par Friendly Namer a été supprimée de Home Assistant alors que sa sauvegarde existe toujours. Recréer l'entité puis lancer `friendly_namer.restore` efface l'alerte.
- **Les libellés tarifaires ZLinky_TIC restent génériques** :
  Vérifiez que votre ZLinky expose au moins un capteur de contrat (`current_tarif` / `NGTF`, `current_price` / `LTARF`, ou `optarif`) avec un état valide pour détecter `Base`, `HP/HC` ou `Tempo`.

---

## 🧪 Développement & Contrôles qualité

```bash
ruff check .
ruff format --check .
mypy custom_components tests
pytest --cov=custom_components.friendly_namer --cov-branch --cov-report=term-missing --cov-fail-under=100
```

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
