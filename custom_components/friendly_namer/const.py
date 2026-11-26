"""Constants for the Friendly Namer integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "friendly_namer"
NAME: Final = "Friendly Namer"

# Configuration keys
CONF_PROFILE: Final = "profile"
CONF_NAMING_STYLE: Final = "naming_style"
CONF_LANGUAGE: Final = "language"
CONF_NAME_PREFIX: Final = "name_prefix"
CONF_DISABLE_UNUSED: Final = "disable_unused"
CONF_CUSTOM_RULES: Final = "custom_rules"

# Profiles
PROFILE_ALL: Final = "all"
PROFILE_LIXEE_ZLINKY_TIC: Final = "lixee_zlinky_tic"
PROFILE_SOLAREDGE_MODBUS: Final = "solaredge_modbus"
PROFILE_ZIGBEE2MQTT_GENERIC: Final = "zigbee2mqtt_generic"
PROFILE_CUSTOM_RULES: Final = "custom_rules"

PROFILES: Final[tuple[str, ...]] = (
    PROFILE_ALL,
    PROFILE_LIXEE_ZLINKY_TIC,
    PROFILE_SOLAREDGE_MODBUS,
    PROFILE_ZIGBEE2MQTT_GENERIC,
    PROFILE_CUSTOM_RULES,
)

ORDERED_SPECIFIC_PROFILES: Final[tuple[str, ...]] = (
    PROFILE_LIXEE_ZLINKY_TIC,
    PROFILE_SOLAREDGE_MODBUS,
    PROFILE_ZIGBEE2MQTT_GENERIC,
    PROFILE_CUSTOM_RULES,
)

# Naming styles (human-only without register codes is first and default)
STYLE_HUMAN_ONLY: Final = "human_only"
STYLE_DESCRIPTIVE_WITH_CODE: Final = "descriptive_with_code"
STYLE_COMPACT_WITH_CODE: Final = "compact_with_code"

NAMING_STYLES: Final[tuple[str, ...]] = (
    STYLE_HUMAN_ONLY,
    STYLE_DESCRIPTIVE_WITH_CODE,
    STYLE_COMPACT_WITH_CODE,
)

# Naming languages
LANG_FR: Final = "fr"
LANG_EN: Final = "en"

SUPPORTED_LANGUAGES: Final[tuple[str, ...]] = (
    LANG_FR,
    LANG_EN,
)

# Defaults
DEFAULT_PROFILE: Final = PROFILE_ALL
DEFAULT_NAMING_STYLE: Final = STYLE_HUMAN_ONLY
DEFAULT_LANGUAGE: Final = LANG_FR
DEFAULT_NAME_PREFIX: Final = ""
DEFAULT_DISABLE_UNUSED: Final = False
DEFAULT_CUSTOM_RULES: Final = ""

# Preview item statuses
STATUS_PENDING: Final = "pending"
STATUS_APPLIED: Final = "applied"
STATUS_CUSTOMIZED: Final = "customized"

# Detected Enedis TIC contract types
CONTRACT_BASE: Final = "base"
CONTRACT_HPHC: Final = "hphc"
CONTRACT_TEMPO: Final = "tempo"
CONTRACT_UNKNOWN: Final = "unknown"

# Persistent backup storage
STORAGE_KEY: Final = "friendly_namer.backups"
STORAGE_VERSION: Final = 1

# Embedded Lovelace frontend asset
FRONTEND_URL_PATH: Final = "/friendly_namer/friendly-namer-card.js"
FRONTEND_FILENAME: Final = "friendly-namer-card.js"
DATA_STATIC_PATH_REGISTERED: Final = f"{DOMAIN}_static_path_registered"
DATA_WS_REGISTERED: Final = f"{DOMAIN}_ws_registered"

# Service names and attributes
SERVICE_PREVIEW: Final = "preview"
SERVICE_APPLY: Final = "apply"
SERVICE_RESTORE: Final = "restore"

ATTR_ENTITY_IDS: Final = "entity_ids"
ATTR_OVERRIDES: Final = "overrides"
ATTR_PROFILE: Final = "profile"
ATTR_NAME_PREFIX: Final = "name_prefix"
ATTR_DISABLE_UNUSED: Final = "disable_unused"

# WebSocket command types
WS_TYPE_PREVIEW: Final = "friendly_namer/preview"
WS_TYPE_APPLY: Final = "friendly_namer/apply"
WS_TYPE_RESTORE: Final = "friendly_namer/restore"

# Repair issues & error translation keys
ISSUE_ORPHANED_BACKUPS: Final = "orphaned_backups"
ERROR_ENTITY_NOT_FOUND: Final = "entity_not_found"
ERROR_INVALID_REGEX: Final = "invalid_regex"
ERROR_NOT_LOADED: Final = "integration_not_loaded"
