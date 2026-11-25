# Changelog

All notable changes to **Friendly Namer** (`ha-friendly-namer`) are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-11-25

### Added
- **Extensible device profile engine** supporting:
  - `lixee_zlinky_tic`: Complete Enedis TIC register dictionary across Standard and Historical modes, single-phase and three-phase meters (Zigbee2MQTT and ZHA), with automatic contract detection (`Base`, `HP/HC`, `Tempo`) from `NGTF`/`LTARF`/`OPTARIF` entities and optional disabling of unused registers.
  - `solaredge_modbus`: Human-readable labels for SolarEdge Modbus Multi inverter registers (`ac_energy`, `ac_power`, phase currents/voltages, DC metrics, status, temperature, and power limits).
  - `zigbee2mqtt_generic`: Automatic disambiguation for multi-channel (`l1`–`l4`) and directional (`left`, `center`, `right`) Zigbee entities.
  - `custom_rules`: Validated line-by-line regular expression transformations (`pattern => replacement`).
  - `all`: Priority-ordered execution combining specialized hardware profiles ahead of generic rules.
- **Configurable naming styles and languages**:
  - `descriptive_with_code`, `human_only`, and `compact_with_code` in French (`fr`) and English (`en`).
- **Idempotent persistent backups & rollback**:
  - Versioned storage (`friendly_namer.backups`) preserving `original_name` and `original_disabled_by` prior to the first modification without ever mutating `entity_id` or `unique_id`.
  - Automatic Home Assistant Repair issue creation when a stored backup references a deleted entity.
- **Embedded Lovelace card (`custom:friendly-namer-card`)**:
  - Automatically served at `/friendly_namer/friendly-namer-card.js` via `StaticPathConfig`.
  - Real-time preview table with per-row and bulk selection, inline name overrides, status badges (`pending`, `applied`, `customized`), live counters, search/status/profile filters, and one-click apply/restore actions.
- **Home Assistant services & WebSocket API**:
  - `friendly_namer.preview` (`SupportsResponse.ONLY`), `friendly_namer.apply`, and `friendly_namer.restore`.
  - WebSocket commands `friendly_namer/preview`, `friendly_namer/apply`, and `friendly_namer/restore`.
- **Platinum Quality Scale compliance**:
  - Single-entry `ConfigFlow` with `reconfigure` and hot-reloading `OptionsFlow`.
  - Entry-level and device-level diagnostics (`diagnostics.py`).
  - Translated `HomeAssistantError` exceptions, service icons (`icons.json`), and complete `en` / `fr` UI localization.
  - Strict typing (`py.typed`, `mypy --strict`), Ruff linting, and 100% line and branch test coverage.
