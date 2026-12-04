"""Tests for Friendly Namer setup, services, WebSocket API, translations, and lifecycle."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.core import Context
from homeassistant.exceptions import ServiceValidationError, Unauthorized
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.friendly_namer.const import (
    ATTR_ENTITY_IDS,
    ATTR_OVERRIDES,
    DATA_STATIC_PATH_REGISTERED,
    DOMAIN,
    ERROR_ENTITY_NOT_FOUND,
    ERROR_NOT_LOADED,
    FRONTEND_FILENAME,
    FRONTEND_URL_PATH,
    ISSUE_ORPHANED_BACKUPS,
    SERVICE_APPLY,
    SERVICE_PREVIEW,
    SERVICE_RESTORE,
    WS_TYPE_APPLY,
    WS_TYPE_PREVIEW,
    WS_TYPE_RESTORE,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from pytest_homeassistant_custom_component.typing import WebSocketGenerator

PLACEHOLDER_PATTERN = re.compile(r"\{([a-zA-Z0-9_]+)\}")


def _flatten_json(data: dict[str, Any], prefix: str = "") -> dict[str, str]:
    """Flatten nested translation dictionaries into dot-separated key paths."""
    flattened: dict[str, str] = {}
    for key, value in data.items():
        full_key = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            flattened.update(_flatten_json(value, full_key))
        else:
            flattened[full_key] = str(value)
    return flattened


async def test_services_websocket_unload_and_remove(
    hass: HomeAssistant,
    hass_ws_client: WebSocketGenerator,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test domain setup, static path, services, WS commands, unload, and removal."""
    mqtt_entry = MockConfigEntry(domain="mqtt", title="MQTT")
    mqtt_entry.add_to_hass(hass)
    mock_config_entry.add_to_hass(hass)

    device_reg = dr.async_get(hass)
    entity_reg = er.async_get(hass)
    zlinky = device_reg.async_get_or_create(
        config_entry_id=mqtt_entry.entry_id,
        identifiers={("mqtt", "zl_ws")},
        manufacturer="LiXee",
        model="ZLinky_TIC",
        name="ZLinky WS",
    )
    east = entity_reg.async_get_or_create(
        "sensor",
        "mqtt",
        "zl_ws_east",
        suggested_object_id="zlinky_ws_east",
        device_id=zlinky.id,
        original_name="Energy",
    )
    sinsts = entity_reg.async_get_or_create(
        "sensor",
        "mqtt",
        "zl_ws_sinsts",
        suggested_object_id="zlinky_ws_sinsts",
        device_id=zlinky.id,
        original_name="Power",
    )

    assert await async_setup_component(hass, DOMAIN, {})
    await hass.async_block_till_done()

    assert hass.data[DATA_STATIC_PATH_REGISTERED] is True
    assert hass.services.has_service(DOMAIN, SERVICE_PREVIEW)
    assert hass.services.has_service(DOMAIN, SERVICE_APPLY)
    assert hass.services.has_service(DOMAIN, SERVICE_RESTORE)

    # Non-admin user is rejected on service calls, admin user succeeds
    non_admin = await hass.auth.async_create_user("viewer", group_ids=[])
    with pytest.raises(Unauthorized):
        await hass.services.async_call(
            DOMAIN,
            SERVICE_PREVIEW,
            {},
            blocking=True,
            return_response=True,
            context=Context(user_id=non_admin.id),
        )
    admin_user = await hass.auth.async_create_user("admin", group_ids=["system-admin"])
    admin_preview = await hass.services.async_call(
        DOMAIN,
        SERVICE_PREVIEW,
        {},
        blocking=True,
        return_response=True,
        context=Context(user_id=admin_user.id),
    )
    assert admin_preview is not None

    # Service calls: preview -> apply -> restore
    preview_resp = await hass.services.async_call(
        DOMAIN,
        SERVICE_PREVIEW,
        {},
        blocking=True,
        return_response=True,
    )
    assert preview_resp is not None
    assert preview_resp["total_count"] == 2

    await hass.services.async_call(
        DOMAIN,
        SERVICE_APPLY,
        {
            ATTR_ENTITY_IDS: [east.entity_id],
            ATTR_OVERRIDES: {east.entity_id: "Soutirage Maison"},
        },
        blocking=True,
    )
    assert entity_reg.async_get(east.entity_id).name == "Soutirage Maison"  # type: ignore[union-attr]

    await hass.services.async_call(
        DOMAIN,
        SERVICE_RESTORE,
        {ATTR_ENTITY_IDS: [east.entity_id]},
        blocking=True,
    )
    assert entity_reg.async_get(east.entity_id).name is None  # type: ignore[union-attr]

    # WebSocket nominal and translated error flows
    ws_client = await hass_ws_client(hass)

    await ws_client.send_json_auto_id({"type": WS_TYPE_PREVIEW})
    ws_preview = await ws_client.receive_json()
    assert ws_preview["success"] is True
    assert ws_preview["result"]["total_count"] == 2

    await ws_client.send_json_auto_id(
        {
            "type": WS_TYPE_APPLY,
            ATTR_ENTITY_IDS: [east.entity_id, sinsts.entity_id],
        }
    )
    ws_apply = await ws_client.receive_json()
    assert ws_apply["success"] is True
    assert len(ws_apply["result"]["updated"]) == 2

    # WS apply error on missing entity carries translation metadata
    await ws_client.send_json_auto_id(
        {
            "type": WS_TYPE_APPLY,
            ATTR_ENTITY_IDS: ["sensor.missing_ws_entity"],
        }
    )
    ws_apply_err = await ws_client.receive_json()
    assert ws_apply_err["success"] is False
    assert ws_apply_err["error"]["code"] == "apply_failed"
    assert ws_apply_err["error"]["translation_domain"] == DOMAIN
    assert ws_apply_err["error"]["translation_key"] == ERROR_ENTITY_NOT_FOUND

    # WS restore nominal + error on missing entity
    await ws_client.send_json_auto_id(
        {
            "type": WS_TYPE_RESTORE,
            ATTR_ENTITY_IDS: [east.entity_id],
        }
    )
    ws_restore = await ws_client.receive_json()
    assert ws_restore["success"] is True
    assert ws_restore["result"]["restored"] == [east.entity_id]

    await ws_client.send_json_auto_id(
        {
            "type": WS_TYPE_RESTORE,
            ATTR_ENTITY_IDS: ["sensor.missing_ws_restore"],
        }
    )
    ws_restore_err = await ws_client.receive_json()
    assert ws_restore_err["success"] is False
    assert ws_restore_err["error"]["code"] == "restore_failed"
    assert ws_restore_err["error"]["translation_key"] == ERROR_ENTITY_NOT_FOUND

    # Trigger an orphaned backup issue before unloading and removing entry
    entity_reg.async_remove(sinsts.entity_id)
    await mock_config_entry.runtime_data.async_preview()
    issue_reg = ir.async_get(hass)
    assert issue_reg.async_get_issue(DOMAIN, ISSUE_ORPHANED_BACKUPS) is not None

    # Unload config entry: domain actions remain registered (action-setup) and
    # raise a translated ServiceValidationError while unloaded (action-exceptions);
    # WS commands also return translated 'not_loaded'.
    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert hass.services.has_service(DOMAIN, SERVICE_PREVIEW)
    assert hass.services.has_service(DOMAIN, SERVICE_APPLY)
    assert hass.services.has_service(DOMAIN, SERVICE_RESTORE)

    with pytest.raises(ServiceValidationError) as preview_err:
        await hass.services.async_call(
            DOMAIN,
            SERVICE_PREVIEW,
            {},
            blocking=True,
            return_response=True,
        )
    assert preview_err.value.translation_domain == DOMAIN
    assert preview_err.value.translation_key == ERROR_NOT_LOADED

    with pytest.raises(ServiceValidationError) as apply_err:
        await hass.services.async_call(DOMAIN, SERVICE_APPLY, {}, blocking=True)
    assert apply_err.value.translation_key == ERROR_NOT_LOADED

    with pytest.raises(ServiceValidationError) as restore_err:
        await hass.services.async_call(DOMAIN, SERVICE_RESTORE, {}, blocking=True)
    assert restore_err.value.translation_key == ERROR_NOT_LOADED

    for cmd_type in (WS_TYPE_PREVIEW, WS_TYPE_APPLY, WS_TYPE_RESTORE):
        await ws_client.send_json_auto_id({"type": cmd_type})
        unloaded_resp = await ws_client.receive_json()
        assert unloaded_resp["success"] is False
        assert unloaded_resp["error"]["code"] == "not_loaded"
        assert unloaded_resp["error"]["translation_key"] == ERROR_NOT_LOADED

    # Remove config entry: cleans up Repair issues and backup storage
    await hass.config_entries.async_remove(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert issue_reg.async_get_issue(DOMAIN, ISSUE_ORPHANED_BACKUPS) is None


async def test_static_path_idempotent_registration_across_reload(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test static path is registered once and skipped on subsequent entry reloads."""
    assert await async_setup_component(hass, "http", {})
    await hass.async_block_till_done()

    mock_http = MagicMock()
    mock_http.async_register_static_paths = AsyncMock()
    original_http = hass.http
    hass.http = mock_http
    hass.data.pop(DATA_STATIC_PATH_REGISTERED, None)
    mock_config_entry.add_to_hass(hass)

    try:
        assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()
        mock_http.async_register_static_paths.assert_awaited_once()
        registered_cfg = mock_http.async_register_static_paths.call_args[0][0][0]
        assert registered_cfg.url_path == FRONTEND_URL_PATH

        assert await hass.config_entries.async_reload(mock_config_entry.entry_id)
        await hass.async_block_till_done()
        mock_http.async_register_static_paths.assert_awaited_once()
    finally:
        hass.http = original_http


def test_backend_and_frontend_translations_parity() -> None:
    """Ensure FR/EN translation files and Lovelace card i18n dictionaries are complete."""
    component_dir = Path(__file__).resolve().parent.parent / "custom_components" / "friendly_namer"
    strings_data = _flatten_json(
        json.loads((component_dir / "strings.json").read_text(encoding="utf-8"))
    )
    en_data = _flatten_json(
        json.loads((component_dir / "translations" / "en.json").read_text(encoding="utf-8"))
    )
    fr_data = _flatten_json(
        json.loads((component_dir / "translations" / "fr.json").read_text(encoding="utf-8"))
    )

    assert set(strings_data) == set(en_data) == set(fr_data)
    for key, base_text in strings_data.items():
        assert fr_data[key].strip() != ""
        assert en_data[key].strip() != ""
        base_placeholders = set(PLACEHOLDER_PATTERN.findall(base_text))
        en_placeholders = set(PLACEHOLDER_PATTERN.findall(en_data[key]))
        fr_placeholders = set(PLACEHOLDER_PATTERN.findall(fr_data[key]))
        assert base_placeholders == en_placeholders == fr_placeholders

    card_js = (component_dir / "frontend" / FRONTEND_FILENAME).read_text(encoding="utf-8")
    assert "this._statusLabel(item.status)" in card_js
    assert "friendly-namer-card-editor" in card_js
    assert "getConfigElement()" in card_js
    assert "columns: 24" in card_js
    assert ">\n                ${escapeHtml(item.status)}" not in card_js
    assert "(pending)" not in card_js
    assert "(applied)" not in card_js
    assert "(customized)" not in card_js

    brand_dir = component_dir / "brand"
    for filename, expected_px in (
        ("icon.png", 256),
        ("icon@2x.png", 512),
        ("logo.png", 256),
        ("logo@2x.png", 512),
    ):
        asset_bytes = (brand_dir / filename).read_bytes()
        assert asset_bytes[:8] == b"\x89PNG\r\n\x1a\n"
        width = int.from_bytes(asset_bytes[16:20], "big")
        height = int.from_bytes(asset_bytes[20:24], "big")
        color_type = asset_bytes[25]
        assert (width, height) == (expected_px, expected_px)
        assert color_type == 6  # Truecolor with alpha (RGBA)
