# Friendly Namer - Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.1.3] — 2026-12-29

# 🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️

### 🐛 Bug fixes
- **Multi-part device identifiers**: fixed a `ValueError` in `is_zigbee_multichannel_entity` when any device in Home Assistant has a 3-part identifier tuple (could break preview, apply, and diagnostics under the `all` profile).
- **Custom regex rules**: invalid replacement escapes (such as `\d`) are now rejected during configuration instead of failing at preview time.

### 📚 Documentation
- Clarified in both READMEs and option descriptions that `disable_unused` keeps non-zero tariff indexes (`EASF02`–`EASF10`, `EASD01`–`EASD04`) while always flagging reactive energy registers (`ERQ1`–`ERQ4`) on single-phase Base contracts.

### 🧰 Maintenance
- Added `"categories": ["helpers"]` to `manifest.json`.

# 🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️

## [0.1.2] — 2026-12-04

# 🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️

### 🧰 Maintenance
- **Platinum Integration Quality Scale**: declared `"quality_scale": "platinum"` in `manifest.json`, added `quality_scale.yaml` covering all 54 rules and automated guard tests (`tests/test_quality_scale.py`).
- **Action lifecycle (`action-setup` & `action-exceptions`)**: registered domain services once in `async_setup()`, kept them registered across unload, and raised a translated `ServiceValidationError` (`integration_not_loaded`) when no config entry is loaded.
- **Options reload**: switched `FriendlyNamerOptionsFlow` to `OptionsFlowWithReload` to avoid duplicate reloads on reconfigure.

### 📚 Documentation
- Added *Supported Integrations & Devices*, *Use Cases*, *Automation Examples*, *Known Limitations*, and *Uninstalling* sections to both READMEs, plus the Platinum Quality Scale badge and *Open in HACS* button.
- Removed the duplicate License section from `README.md`.

# 🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️

## [0.1.1] — 2026-12-04

# 🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️

### 🐛 Bug fixes
- **Admin-only access**: enforced `@require_admin` on all WebSocket commands and `user.is_admin` checks on all service calls.
- **Custom regex rules**: validated replacement backreferences (`\N`, `\g<name>`) at config time, made rule evaluation idempotent from `original_name`, and replaced the `.` heuristic with explicit `id:` prefix for full `entity_id` matching.
- **Atomic backup persistence**: `async_apply` now saves backups inside a `try/finally` block.
- **TIC Base contract**: recognized `TH..` (`PTEC`) as `CONTRACT_BASE`.

# 🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️

## [0.1.0] — 2026-12-04

# 🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️

### ✨ New features
- **Extensible device profile engine** (`lixee_zlinky_tic`, `solaredge_modbus`, `zigbee2mqtt_generic`, `custom_rules`, `all`) with 100% non-destructive renaming (`entity_id` and `unique_id` are never modified).
- **ZLinky_TIC**: complete Enedis TIC Standard & Historical dictionary, all Zigbee2MQTT internal MQTT property names (`current_summ_delivered`, `apparent_power`, `rms_voltage`, `injected_v_a_max_n1`, etc.), `Linkquality`, short `_date` suffix, and detection from integration-provided labels (`EAST`, `CCASN-1`, `IINST`, etc.).
- **Smart contract & topology adaptation**: prioritizes the tariff calendar (`NGTF`, `OPTARIF`) over the current period label (`LTARF`, `PTEC`), recognizes Tempo colors/periods, and omits "phase 1" on single-phase meters (`Tension`, `Courant`, `Tension moyenne`).
- **Idempotent persistent backups & one-click rollback** (`friendly_namer.backups`) with Repair issue detection for orphaned backups.
- **Embedded Lovelace card (`custom:friendly-namer-card`)** served at `/friendly_namer/friendly-namer-card.js` with visual UI editor, 24-column default grid, inline overrides, and version display (`0.1.0`).
- **Home Assistant services & WebSocket API** (`preview`, `apply`, `restore`), diagnostics, FR/EN localization, strict typing (`mypy --strict`), Ruff linting, and 100% line/branch test coverage.

### 🐛 Bug fixes
- `disable_unused` only flags an energy index when it reports exactly `0` (non-zero, `unknown`, or `unavailable` indexes are always preserved).

# 🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️🏷️
