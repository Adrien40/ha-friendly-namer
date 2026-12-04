# Changelog

All notable changes to **Friendly Namer** (`ha-friendly-namer`) are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-04

### Added
- **Extensible device profile engine** (`lixee_zlinky_tic`, `solaredge_modbus`, `zigbee2mqtt_generic`, `custom_rules`, `all`) with 100% non-destructive renaming (`entity_id` and `unique_id` are never modified).
- **ZLinky_TIC**: complete Enedis TIC Standard & Historical dictionary, all Zigbee2MQTT internal MQTT property names (`current_summ_delivered`, `apparent_power`, `rms_voltage`, `injected_v_a_max_n1`, etc.), `Linkquality`, short `_date` suffix, and detection from integration-provided labels (`EAST`, `CCASN-1`, `IINST`, etc.).
- **Smart contract & topology adaptation**: prioritizes the tariff calendar (`NGTF`, `OPTARIF`) over the current period label (`LTARF`, `PTEC`), recognizes Tempo colors/periods, and omits "phase 1" on single-phase meters (`Tension`, `Courant`, `Tension moyenne`).
- **Idempotent persistent backups & one-click rollback** (`friendly_namer.backups`) with Repair issue detection for orphaned backups.
- **Embedded Lovelace card (`custom:friendly-namer-card`)** served at `/friendly_namer/friendly-namer-card.js` with visual UI editor, 24-column default grid, inline overrides, and version display (`0.1.0`).
- **Home Assistant services & WebSocket API** (`preview`, `apply`, `restore`), diagnostics, FR/EN localization, strict typing (`mypy --strict`), Ruff linting, and 100% line/branch test coverage.

### Fixed
- `disable_unused` only flags an energy index when it reports exactly `0` (non-zero, `unknown`, or `unavailable` indexes are always preserved).
