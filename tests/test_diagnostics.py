"""Tests for Friendly Namer config entry and device diagnostics."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.friendly_namer.diagnostics import (
    async_get_config_entry_diagnostics,
    async_get_device_diagnostics,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


async def test_entry_and_device_diagnostics(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test diagnostics exports at both config entry and device levels."""
    other_entry = MockConfigEntry(domain="mqtt", title="MQTT")
    other_entry.add_to_hass(hass)
    mock_config_entry.add_to_hass(hass)

    device_reg = dr.async_get(hass)
    entity_reg = er.async_get(hass)

    zlinky_device = device_reg.async_get_or_create(
        config_entry_id=other_entry.entry_id,
        identifiers={("mqtt", "zlinky_001")},
        manufacturer="LiXee",
        model="ZLinky_TIC",
        name="Compteur Linky",
    )
    solaredge_device = device_reg.async_get_or_create(
        config_entry_id=other_entry.entry_id,
        identifiers={("solaredge", "se_001")},
        manufacturer="SolarEdge",
        model="SE5000H",
        name="Onduleur PV",
    )

    east_entry = entity_reg.async_get_or_create(
        "sensor",
        "mqtt",
        "zlinky_001_east",
        suggested_object_id="zlinky_tic_east",
        device_id=zlinky_device.id,
        original_name="Energy",
    )
    entity_reg.async_get_or_create(
        "sensor",
        "mqtt",
        "zlinky_001_adsc",
        suggested_object_id="zlinky_tic_meter_serial_number",
        device_id=zlinky_device.id,
        original_name="ADSC",
    )
    hass.states.async_set("sensor.zlinky_tic_meter_serial_number", "012345678901")

    entity_reg.async_get_or_create(
        "sensor",
        "solaredge_modbus",
        "se_001_ac_power",
        suggested_object_id="solaredge_ac_power",
        device_id=solaredge_device.id,
        original_name="Power",
    )

    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    engine = mock_config_entry.runtime_data
    await engine.async_apply(entity_ids=[east_entry.entity_id])

    entry_diag = await async_get_config_entry_diagnostics(hass, mock_config_entry)
    assert entry_diag["entry"]["entry_id"] == mock_config_entry.entry_id
    assert entry_diag["summary"]["total_matched"] == 3
    assert entry_diag["summary"]["backup_count"] == 1
    assert entry_diag["summary"]["applied_count"] == 1
    assert entry_diag["summary"]["pending_count"] == 2
    assert "012345678901" not in str(entry_diag)

    zlinky_diag = await async_get_device_diagnostics(hass, mock_config_entry, zlinky_device)
    assert zlinky_diag["device"]["id"] == zlinky_device.id
    assert zlinky_diag["device"]["manufacturer"] == "LiXee"
    assert zlinky_diag["device"]["entity_count"] == 2
    assert zlinky_diag["summary"]["matched_count"] == 2
    assert zlinky_diag["summary"]["backup_count"] == 1
    assert len(zlinky_diag["backups"]) == 1
    assert zlinky_diag["backups"][0]["entity_id"] == east_entry.entity_id

    solaredge_diag = await async_get_device_diagnostics(
        hass,
        mock_config_entry,
        solaredge_device,
    )
    assert solaredge_diag["summary"]["matched_count"] == 1
    assert solaredge_diag["summary"]["backup_count"] == 0
