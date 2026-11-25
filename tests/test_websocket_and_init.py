"""Tests for Friendly Namer setup, services, WebSocket API, unloading, and removal."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, MagicMock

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

    # WebSocket nominal and error flows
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

    # WS apply error on missing entity
    await ws_client.send_json_auto_id(
        {
            "type": WS_TYPE_APPLY,
            ATTR_ENTITY_IDS: ["sensor.missing_ws_entity"],
        }
    )
    ws_apply_err = await ws_client.receive_json()
    assert ws_apply_err["success"] is False
    assert ws_apply_err["error"]["code"] == "apply_failed"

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

    # Trigger an orphaned backup issue before unloading and removing entry
    entity_reg.async_remove(sinsts.entity_id)
    await mock_config_entry.runtime_data.async_preview()
    issue_reg = ir.async_get(hass)
    assert issue_reg.async_get_issue(DOMAIN, ISSUE_ORPHANED_BACKUPS) is not None

    # Unload config entry: services removed and WS commands return 'not_loaded'
    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert not hass.services.has_service(DOMAIN, SERVICE_PREVIEW)
    assert not hass.services.has_service(DOMAIN, SERVICE_APPLY)
    assert not hass.services.has_service(DOMAIN, SERVICE_RESTORE)

    for cmd_type in (WS_TYPE_PREVIEW, WS_TYPE_APPLY, WS_TYPE_RESTORE):
        await ws_client.send_json_auto_id({"type": cmd_type})
        unloaded_resp = await ws_client.receive_json()
        assert unloaded_resp["success"] is False
        assert unloaded_resp["error"]["code"] == "not_loaded"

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
