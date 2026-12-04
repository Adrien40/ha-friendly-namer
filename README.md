[![Français](https://img.shields.io/badge/Langue-Fran%C3%A7ais-blue)](README.fr.md) [![English](https://img.shields.io/badge/Language-English-red)](#)

<p align="center">
  <img src="custom_components/friendly_namer/brand/icon@2x.png" alt="Friendly Namer Logo" width="144" />
</p>

# Friendly Namer for Home Assistant 🏷️
[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/Adrien40/ha-friendly-namer)](https://github.com/Adrien40/ha-friendly-namer/releases)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://github.com/Adrien40/ha-friendly-namer/blob/main/LICENSE)
[![Tests](https://img.shields.io/github/actions/workflow/status/Adrien40/ha-friendly-namer/tests.yaml?branch=main&label=tests)](https://github.com/Adrien40/ha-friendly-namer/actions/workflows/tests.yaml)
[![HACS](https://img.shields.io/github/actions/workflow/status/Adrien40/ha-friendly-namer/hacs.yaml?branch=main&label=hacs)](https://github.com/Adrien40/ha-friendly-namer/actions/workflows/hacs.yaml)
[![Hassfest](https://img.shields.io/github/actions/workflow/status/Adrien40/ha-friendly-namer/hassfest.yaml?branch=main&label=hassfest)](https://github.com/Adrien40/ha-friendly-namer/actions/workflows/hassfest.yaml)
[![Linting](https://img.shields.io/github/actions/workflow/status/Adrien40/ha-friendly-namer/ruff.yaml?branch=main&label=lint)](https://github.com/Adrien40/ha-friendly-namer/actions/workflows/ruff.yaml)
[![Typing](https://img.shields.io/github/actions/workflow/status/Adrien40/ha-friendly-namer/mypy.yaml?branch=main&label=mypy%20--strict)](https://github.com/Adrien40/ha-friendly-namer/actions/workflows/mypy.yaml)

**Friendly Namer** is a 100% local Home Assistant integration and embedded Lovelace card that detects cryptic technical entities, previews clear friendly names, applies batch updates safely, and restores original names in a single click — **without ever touching `entity_id` or `unique_id`**. 🛡️

If you find this project useful, you can support its development 🙏

<a href="https://www.buymeacoffee.com/adrien40"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" width="160"></a>

## Why Friendly Namer?

With Home Assistant's modern entity naming (`has_entity_name`), many local integrations (Zigbee2MQTT, ZHA, Modbus, ESPHome) create entities whose technical IDs contain register codes (`sensor.zlinky_tic_east`, `sensor.zlinky_tic_easf01`, `switch.relay_l1`) while displaying generic friendly names derived solely from their device class (`Energy`, `Power`, `Switch`).

Selecting the right sensor in the Energy dashboard, automations, or Lovelace cards quickly becomes guesswork. Friendly Namer updates only the `name` attribute in the Home Assistant Entity Registry (plus optional `disabled_by` cleanup for unused registers), keeping Recorder history, long-term statistics, automations, scripts, and dashboards completely intact.

---

## ⚡ Overview

- 🛡️ **Zero Identifier Mutation**: Never alters `entity_id` or `unique_id`.
- 💾 **Idempotent Versioned Backups**: Saves `original_name` and `original_disabled_by` in `.storage/friendly_namer.backups` before the very first change; subsequent edits never overwrite the initial snapshot.
- ↩️ **One-Click Rollback**: Restores every modified entity back to its exact pre-intervention state (including `name=None` to revert to integration defaults).
- 🧩 **Built-In Profiles**:
  - **LiXee ZLinky_TIC (`lixee_zlinky_tic`)**: Complete Enedis TIC Standard & Historical dictionary (single-phase and three-phase, Zigbee2MQTT internal properties & TIC codes, ZHA, plus `Linkquality`), with automatic contract & phase adaptation (`Base`, `HP/HC`, `Tempo`) and safe optional disabling of zero-valued unused registers.
  - **SolarEdge Modbus (`solaredge_modbus`)**: Clear labels for AC/DC power, energy, phase currents/voltages, temperature, inverter status, and active power limits.
  - **Zigbee2MQTT Multi-Channel (`zigbee2mqtt_generic`)**: Disambiguates numbered channels (`l1`–`l4`) and directional endpoints (`left`, `center`, `right`).
  - **Custom Regex Rules (`custom_rules`)**: Line-by-line `regex_pattern => replacement` rules validated at configuration time.
  - **All Active Profiles (`all`)**: Runs hardware-specific profiles first, followed by generic and custom rules.
- **Three Naming Styles & Two Naming Languages (`fr` / `en`)**:
  - `descriptive_with_code`: e.g. `Énergie soutirée totale (EAST)` / `Total imported energy (EAST)`
  - `human_only` (default): e.g. `Énergie soutirée totale` / `Total imported energy`
  - `compact_with_code`: e.g. `Soutirage total (EAST)` / `Total import (EAST)`
- **Embedded Lovelace Card (`custom:friendly-namer-card`)**: Served directly by the integration at `/friendly_namer/friendly-namer-card.js` — no separate HACS frontend plugin required.
- **Repair Issues & Diagnostics**: Automatically raises a Home Assistant Repair issue if a backed-up entity is deleted, and provides config-entry and device diagnostics.

---

## Installation

### Via HACS (Recommended)

1. Open **HACS** in Home Assistant.
2. Go to **Integrations**, open the top-right menu (`⋮`), and select **Custom repositories**.
3. Add `https://github.com/Adrien40/ha-friendly-namer` with category **Integration**.
4. Install **Friendly Namer** and restart Home Assistant.

### Manual Installation

1. Copy the `custom_components/friendly_namer` directory into your Home Assistant `<config>/custom_components/` folder.
2. Restart Home Assistant.

---

## Configuration

1. Navigate to **Settings > Devices & services > Add integration**.
2. Search for **Friendly Namer** and select it.
3. Choose your preferred settings:
   - **Active profile**: `all` (recommended), `lixee_zlinky_tic`, `solaredge_modbus`, `zigbee2mqtt_generic`, or `custom_rules`.
   - **Naming style**: `descriptive_with_code`, `human_only`, or `compact_with_code`.
   - **Naming language**: French (`fr`) or English (`en`).
   - **Disable unused registers**: When enabled, marks unused registers on a single-phase Base contract (`EASF02`–`EASF10`, `EASD01`–`EASD04`, `ERQ1`–`ERQ4`) for clean disabling during apply. Energy indexes are only flagged when they report exactly `0`; any non-zero, `unknown`, or `unavailable` index is kept to protect historical data.
   - **Custom regex rules**: Optional newline-separated `pattern => replacement` rules (for example `^Temp (\d+)$ => Temperature Sensor \1`).

All settings can be updated at any time via **Configure** (Options Flow) or **Reconfigure** without losing existing backups.

---

## Embedded Lovelace Card Setup

Friendly Namer automatically registers `/friendly_namer/friendly-namer-card.js` when loaded.

### 1. Register the Dashboard Resource

1. Go to **Settings > Dashboards > Resources** (top-right `⋮` menu).
2. Click **Add resource**:
   - **URL**: `/friendly_namer/friendly-namer-card.js`
   - **Resource type**: **JavaScript Module**

### 2. Add the Card to a View

Add a manual card with the following YAML (or select **Friendly Namer Card** from the card picker):

```yaml
type: custom:friendly-namer-card
title: Friendly Namer
```

From the card you can:
- Filter entities by text (`entity_id`, device name, or label), status (`pending`, `applied`, `customized`), or matched profile.
- Inspect live counters (`Total`, `Pending`, `Backups`).
- Edit any proposed friendly name inline before applying.
- Select individual rows or toggle all visible rows, then click **Apply selection** or **Restore originals**.

---

## Services

### `friendly_namer.preview`

Generates a non-destructive preview response (`SupportsResponse.ONLY`) listing matched entities, current vs. proposed names, statuses, and active backup count.

```yaml
action: friendly_namer.preview
data:
  profile: all
```

### `friendly_namer.apply`

Applies proposed friendly names (and optional manual overrides) to all matched entities or a specific list of `entity_ids`. Raises a translated `HomeAssistantError` if any requested `entity_id` does not exist in the Entity Registry.

```yaml
action: friendly_namer.apply
data:
  profile: lixee_zlinky_tic
  entity_ids:
    - sensor.zlinky_tic_east
    - sensor.zlinky_tic_sinsts
  overrides:
    sensor.zlinky_tic_east: "Compteur principal — Index soutiré (EAST)"
  disable_unused: false
```

### `friendly_namer.restore`

Restores backed-up entities (all or a targeted subset) to their original `name` and `disabled_by` state, pruning orphan backup entries if any target entity was removed from Home Assistant.

```yaml
action: friendly_namer.restore
data:
  entity_ids:
    - sensor.zlinky_tic_east
```

---

## Troubleshooting

- **Card displays `Custom element doesn't exist: friendly-namer-card`**:
  Verify that the Friendly Namer integration is configured under **Settings > Devices & services**, confirm `/friendly_namer/friendly-namer-card.js` is added as a **JavaScript Module** resource, and reload your browser cache (`Ctrl+F5`).
- **Repair issue about orphaned backup entities**:
  This notification appears when a device or entity previously renamed by Friendly Namer was deleted from Home Assistant while its backup record is still retained. Recreating the entity and running `friendly_namer.restore` restores its original name and clears the issue; if the device was permanently retired, removing and re-adding Friendly Namer (after restoring any active entities you wish to revert) clears the stale backup storage.
- **ZLinky_TIC tariff labels stay generic**:
  Ensure your ZLinky exposes at least one contract sensor (`current_tarif` / `NGTF`, `current_price` / `LTARF`, or `optarif`) with a valid state in Home Assistant so Friendly Namer can detect `Base`, `HP/HC`, or `Tempo`.

---

## Development & Quality Checks

```bash
ruff check .
ruff format --check .
mypy custom_components tests
pytest --cov=custom_components.friendly_namer --cov-branch --cov-report=term-missing --cov-fail-under=100
```

## License

Distributed under the **GNU General Public License v3.0 or later** (`GPL-3.0-or-later`). See [LICENSE](LICENSE) for details.

---

### 🌐 Supported Languages

The integration and embedded Lovelace card are fully available in **French** <img src="https://hatscripts.github.io/circle-flags/flags/fr.svg" width="16" valign="middle"> and **English** <img src="https://hatscripts.github.io/circle-flags/flags/gb.svg" width="16" valign="middle">.

If you would like to see the integration translated into another language or contribute to a translation, feel free to open an [issue](https://github.com/Adrien40/ha-friendly-namer/issues) or contact me directly on GitHub.

---

### 🤝 Contributions and Support

For bug reports or feature requests, please open an [Issue](https://github.com/Adrien40/ha-friendly-namer/issues) on this repository.

### ⚖️ License and Disclaimer

This project is licensed under the **GPLv3**. It is an independent, open-source project and is not officially affiliated with Enedis, LiXee, SolarEdge, or Zigbee2MQTT. Use of this software is at your own discretion.

---

**Developed with ❤️ by @Adrien40**

<a href="https://www.buymeacoffee.com/adrien40"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" width="180"></a>
