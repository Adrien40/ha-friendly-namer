"""The Friendly Namer integration."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.components.http import StaticPathConfig  # type: ignore[attr-defined]
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import Unauthorized
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.storage import Store

from .const import (
    ATTR_DISABLE_UNUSED,
    ATTR_ENTITY_IDS,
    ATTR_NAME_PREFIX,
    ATTR_OVERRIDES,
    ATTR_PROFILE,
    DATA_STATIC_PATH_REGISTERED,
    DOMAIN,
    FRONTEND_FILENAME,
    FRONTEND_URL_PATH,
    ISSUE_ORPHANED_BACKUPS,
    PROFILES,
    SERVICE_APPLY,
    SERVICE_PREVIEW,
    SERVICE_RESTORE,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from .engine import FriendlyNamerEngine
from .websocket_api import async_register_websocket_commands

if TYPE_CHECKING:
    from homeassistant.helpers.typing import ConfigType

type FriendlyNamerConfigEntry = ConfigEntry[FriendlyNamerEngine]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

PREVIEW_SERVICE_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_PROFILE): vol.In(PROFILES),
        vol.Optional(ATTR_NAME_PREFIX): cv.string,
        vol.Optional(ATTR_DISABLE_UNUSED): cv.boolean,
    }
)

APPLY_SERVICE_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_ENTITY_IDS): vol.All(cv.ensure_list, [cv.entity_id]),
        vol.Optional(ATTR_OVERRIDES): {cv.entity_id: cv.string},
        vol.Optional(ATTR_PROFILE): vol.In(PROFILES),
        vol.Optional(ATTR_NAME_PREFIX): cv.string,
        vol.Optional(ATTR_DISABLE_UNUSED): cv.boolean,
    }
)

RESTORE_SERVICE_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_ENTITY_IDS): vol.All(cv.ensure_list, [cv.entity_id]),
    }
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:  # noqa: ARG001
    """Set up the Friendly Namer domain."""
    async_register_websocket_commands(hass)
    return True


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FriendlyNamerConfigEntry,
) -> bool:
    """Set up Friendly Namer from a config entry."""
    async_register_websocket_commands(hass)

    engine = FriendlyNamerEngine(hass, entry)
    await engine.async_load()
    entry.runtime_data = engine

    await _async_register_frontend_static_path(hass)
    _async_register_services(hass, engine)

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_register_frontend_static_path(hass: HomeAssistant) -> None:
    """Expose the embedded Lovelace card JS bundle over Home Assistant HTTP."""
    if not hass.data.get(DATA_STATIC_PATH_REGISTERED):
        frontend_path = Path(__file__).parent / "frontend" / FRONTEND_FILENAME
        await hass.http.async_register_static_paths(
            [
                StaticPathConfig(
                    FRONTEND_URL_PATH,
                    str(frontend_path),
                    cache_headers=False,
                )
            ]
        )
        hass.data[DATA_STATIC_PATH_REGISTERED] = True


async def _async_ensure_admin(hass: HomeAssistant, call: ServiceCall) -> None:
    """Ensure user-initiated service calls come from an administrator."""
    if call.context.user_id:
        user = await hass.auth.async_get_user(call.context.user_id)
        if user is None or not user.is_admin:
            raise Unauthorized(context=call.context)


def _async_register_services(hass: HomeAssistant, engine: FriendlyNamerEngine) -> None:
    """Register domain services bound to the active FriendlyNamerEngine."""

    async def handle_preview(call: ServiceCall) -> ServiceResponse:
        await _async_ensure_admin(hass, call)
        return await engine.async_preview(
            profile=call.data.get(ATTR_PROFILE),
            name_prefix=call.data.get(ATTR_NAME_PREFIX),
            disable_unused=call.data.get(ATTR_DISABLE_UNUSED),
        )

    async def handle_apply(call: ServiceCall) -> None:
        await _async_ensure_admin(hass, call)
        await engine.async_apply(
            entity_ids=call.data.get(ATTR_ENTITY_IDS),
            overrides=call.data.get(ATTR_OVERRIDES),
            profile=call.data.get(ATTR_PROFILE),
            name_prefix=call.data.get(ATTR_NAME_PREFIX),
            disable_unused=call.data.get(ATTR_DISABLE_UNUSED),
        )

    async def handle_restore(call: ServiceCall) -> None:
        await _async_ensure_admin(hass, call)
        await engine.async_restore(
            entity_ids=call.data.get(ATTR_ENTITY_IDS),
        )

    hass.services.async_register(
        DOMAIN,
        SERVICE_PREVIEW,
        handle_preview,
        schema=PREVIEW_SERVICE_SCHEMA,  # type: ignore[arg-type]
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_APPLY,
        handle_apply,
        schema=APPLY_SERVICE_SCHEMA,  # type: ignore[arg-type]
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_RESTORE,
        handle_restore,
        schema=RESTORE_SERVICE_SCHEMA,  # type: ignore[arg-type]
    )


async def _async_update_listener(
    hass: HomeAssistant,
    entry: FriendlyNamerConfigEntry,
) -> None:
    """Reload the config entry when options are updated."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(
    hass: HomeAssistant,
    entry: FriendlyNamerConfigEntry,  # noqa: ARG001
) -> bool:
    """Unload a Friendly Namer config entry and unregister services."""
    for service_name in (SERVICE_PREVIEW, SERVICE_APPLY, SERVICE_RESTORE):
        hass.services.async_remove(DOMAIN, service_name)
    return True


async def async_remove_entry(
    hass: HomeAssistant,
    entry: FriendlyNamerConfigEntry,  # noqa: ARG001
) -> None:
    """Clean up repair issues and backup storage when the entry is deleted."""
    ir.async_delete_issue(hass, DOMAIN, ISSUE_ORPHANED_BACKUPS)
    store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
    await store.async_remove()
