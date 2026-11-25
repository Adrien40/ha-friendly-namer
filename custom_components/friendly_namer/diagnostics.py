"""Diagnostics support for Friendly Namer."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.helpers import entity_registry as er

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.device_registry import DeviceEntry

    from .engine import FriendlyNamerEngine


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,  # noqa: ARG001
    entry: ConfigEntry[FriendlyNamerEngine],
) -> dict[str, Any]:
    """Return diagnostics for the Friendly Namer config entry."""
    engine = entry.runtime_data
    preview = await engine.async_preview()
    backups = [record.to_dict() for record in engine.backups.values()]
    return {
        "entry": {
            "entry_id": entry.entry_id,
            "title": entry.title,
            "version": entry.version,
            "config": engine.config,
        },
        "summary": {
            "total_matched": preview["total_count"],
            "pending_count": preview["pending_count"],
            "applied_count": preview["applied_count"],
            "customized_count": preview["customized_count"],
            "backup_count": preview["backup_count"],
            "orphaned_backup_count": len(preview["orphaned_backups"]),
        },
        "orphaned_backups": preview["orphaned_backups"],
        "backups": backups,
        "preview_items": preview["items"],
    }


async def async_get_device_diagnostics(
    hass: HomeAssistant,
    entry: ConfigEntry[FriendlyNamerEngine],
    device: DeviceEntry,
) -> dict[str, Any]:
    """Return Friendly Namer diagnostics scoped to a specific device."""
    engine = entry.runtime_data
    preview = await engine.async_preview()
    entity_reg = er.async_get(hass)

    device_entries = er.async_entries_for_device(
        entity_reg,
        device.id,
        include_disabled_entities=True,
    )
    device_entity_ids = {reg_entry.entity_id for reg_entry in device_entries}

    matched_items = [item for item in preview["items"] if item["device_id"] == device.id]
    device_backups = [
        record.to_dict()
        for entity_id, record in engine.backups.items()
        if entity_id in device_entity_ids
    ]

    return {
        "device": {
            "id": device.id,
            "name": device.name_by_user or device.name,
            "manufacturer": device.manufacturer,
            "model": device.model,
            "entity_count": len(device_entries),
        },
        "summary": {
            "matched_count": len(matched_items),
            "backup_count": len(device_backups),
        },
        "backups": device_backups,
        "preview_items": matched_items,
    }
