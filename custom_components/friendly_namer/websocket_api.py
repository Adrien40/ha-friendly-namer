"""WebSocket API endpoints for Friendly Namer."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.websocket_api.decorators import (
    async_response,
    require_admin,
    websocket_command,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv

from .const import (
    ATTR_DISABLE_UNUSED,
    ATTR_ENTITY_IDS,
    ATTR_NAME_PREFIX,
    ATTR_OVERRIDES,
    ATTR_PROFILE,
    DATA_WS_REGISTERED,
    DOMAIN,
    ERROR_NOT_LOADED,
    PROFILES,
    WS_TYPE_APPLY,
    WS_TYPE_PREVIEW,
    WS_TYPE_RESTORE,
)

if TYPE_CHECKING:
    from homeassistant.components.websocket_api.connection import ActiveConnection

    from .engine import FriendlyNamerEngine


def _get_loaded_engine(
    hass: HomeAssistant,
    connection: ActiveConnection,
    msg_id: int,
) -> FriendlyNamerEngine | None:
    """Return the active FriendlyNamerEngine or send a translated 'not_loaded' WS error."""
    loaded_entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not loaded_entries:
        connection.send_error(
            msg_id,
            "not_loaded",
            "Friendly Namer integration is not loaded.",
            translation_key=ERROR_NOT_LOADED,
            translation_domain=DOMAIN,
        )
        return None
    engine: FriendlyNamerEngine = loaded_entries[0].runtime_data
    return engine


@callback
def async_register_websocket_commands(hass: HomeAssistant) -> None:
    """Register Friendly Namer WebSocket commands idempotently."""
    if hass.data.get(DATA_WS_REGISTERED):
        return
    websocket_api.async_register_command(hass, websocket_preview)
    websocket_api.async_register_command(hass, websocket_apply)
    websocket_api.async_register_command(hass, websocket_restore)
    hass.data[DATA_WS_REGISTERED] = True


@require_admin
@websocket_command(
    cast(
        "Any",
        {
            vol.Required("type"): WS_TYPE_PREVIEW,
            vol.Optional(ATTR_PROFILE): vol.In(PROFILES),
            vol.Optional(ATTR_NAME_PREFIX): cv.string,
            vol.Optional(ATTR_DISABLE_UNUSED): cv.boolean,
        },
    )
)
@async_response
async def websocket_preview(
    hass: HomeAssistant,
    connection: ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Handle 'friendly_namer/preview' WebSocket command."""
    engine = _get_loaded_engine(hass, connection, int(msg["id"]))
    if engine is None:
        return
    result = await engine.async_preview(
        profile=msg.get(ATTR_PROFILE),
        name_prefix=msg.get(ATTR_NAME_PREFIX),
        disable_unused=msg.get(ATTR_DISABLE_UNUSED),
    )
    connection.send_result(int(msg["id"]), result)


@require_admin
@websocket_command(
    cast(
        "Any",
        {
            vol.Required("type"): WS_TYPE_APPLY,
            vol.Optional(ATTR_ENTITY_IDS): vol.All(cv.ensure_list, [cv.entity_id]),
            vol.Optional(ATTR_OVERRIDES): {cv.entity_id: cv.string},
            vol.Optional(ATTR_PROFILE): vol.In(PROFILES),
            vol.Optional(ATTR_NAME_PREFIX): cv.string,
            vol.Optional(ATTR_DISABLE_UNUSED): cv.boolean,
        },
    )
)
@async_response
async def websocket_apply(
    hass: HomeAssistant,
    connection: ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Handle 'friendly_namer/apply' WebSocket command."""
    msg_id = int(msg["id"])
    engine = _get_loaded_engine(hass, connection, msg_id)
    if engine is None:
        return
    try:
        result = await engine.async_apply(
            entity_ids=msg.get(ATTR_ENTITY_IDS),
            overrides=msg.get(ATTR_OVERRIDES),
            profile=msg.get(ATTR_PROFILE),
            name_prefix=msg.get(ATTR_NAME_PREFIX),
            disable_unused=msg.get(ATTR_DISABLE_UNUSED),
        )
    except HomeAssistantError as err:
        connection.send_error(
            msg_id,
            "apply_failed",
            str(err),
            translation_key=err.translation_key,
            translation_domain=err.translation_domain,
            translation_placeholders=err.translation_placeholders,
        )
        return
    connection.send_result(msg_id, result)


@require_admin
@websocket_command(
    cast(
        "Any",
        {
            vol.Required("type"): WS_TYPE_RESTORE,
            vol.Optional(ATTR_ENTITY_IDS): vol.All(cv.ensure_list, [cv.entity_id]),
        },
    )
)
@async_response
async def websocket_restore(
    hass: HomeAssistant,
    connection: ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Handle 'friendly_namer/restore' WebSocket command."""
    msg_id = int(msg["id"])
    engine = _get_loaded_engine(hass, connection, msg_id)
    if engine is None:
        return
    try:
        result = await engine.async_restore(
            entity_ids=msg.get(ATTR_ENTITY_IDS),
        )
    except HomeAssistantError as err:
        connection.send_error(
            msg_id,
            "restore_failed",
            str(err),
            translation_key=err.translation_key,
            translation_domain=err.translation_domain,
            translation_placeholders=err.translation_placeholders,
        )
        return
    connection.send_result(msg_id, result)
