"""Config flow and options flow for Friendly Namer."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
)

from .const import (
    CONF_CUSTOM_RULES,
    CONF_DISABLE_UNUSED,
    CONF_LANGUAGE,
    CONF_NAME_PREFIX,
    CONF_NAMING_STYLE,
    CONF_PROFILE,
    DEFAULT_CUSTOM_RULES,
    DEFAULT_DISABLE_UNUSED,
    DEFAULT_LANGUAGE,
    DEFAULT_NAME_PREFIX,
    DEFAULT_NAMING_STYLE,
    DEFAULT_PROFILE,
    DOMAIN,
    ERROR_INVALID_REGEX,
    NAME,
    NAMING_STYLES,
    PROFILES,
    SUPPORTED_LANGUAGES,
)
from .profiles import CustomRuleValidationError, compile_custom_rules

if TYPE_CHECKING:
    from collections.abc import Mapping


def _build_settings_schema(defaults: Mapping[str, Any]) -> vol.Schema:
    """Build the Voluptuous schema shared by setup, reconfigure, and options steps."""
    return vol.Schema(
        {
            vol.Required(
                CONF_PROFILE,
                default=defaults.get(CONF_PROFILE, DEFAULT_PROFILE),
            ): SelectSelector(
                SelectSelectorConfig(
                    options=list(PROFILES),
                    mode=SelectSelectorMode.DROPDOWN,
                    translation_key=CONF_PROFILE,
                )
            ),
            vol.Required(
                CONF_NAMING_STYLE,
                default=defaults.get(CONF_NAMING_STYLE, DEFAULT_NAMING_STYLE),
            ): SelectSelector(
                SelectSelectorConfig(
                    options=list(NAMING_STYLES),
                    mode=SelectSelectorMode.DROPDOWN,
                    translation_key=CONF_NAMING_STYLE,
                )
            ),
            vol.Required(
                CONF_LANGUAGE,
                default=defaults.get(CONF_LANGUAGE, DEFAULT_LANGUAGE),
            ): SelectSelector(
                SelectSelectorConfig(
                    options=list(SUPPORTED_LANGUAGES),
                    mode=SelectSelectorMode.DROPDOWN,
                    translation_key=CONF_LANGUAGE,
                )
            ),
            vol.Optional(
                CONF_NAME_PREFIX,
                default=defaults.get(CONF_NAME_PREFIX, DEFAULT_NAME_PREFIX),
            ): TextSelector(),
            vol.Required(
                CONF_DISABLE_UNUSED,
                default=defaults.get(CONF_DISABLE_UNUSED, DEFAULT_DISABLE_UNUSED),
            ): BooleanSelector(),
            vol.Optional(
                CONF_CUSTOM_RULES,
                default=defaults.get(CONF_CUSTOM_RULES, DEFAULT_CUSTOM_RULES),
            ): TextSelector(TextSelectorConfig(multiline=True)),
        }
    )


def _validate_and_normalize_input(
    user_input: Mapping[str, Any],
) -> tuple[dict[str, Any], dict[str, str]]:
    """Normalize form values and validate any custom regular expression rules."""
    cleaned: dict[str, Any] = {
        CONF_PROFILE: str(user_input.get(CONF_PROFILE, DEFAULT_PROFILE)),
        CONF_NAMING_STYLE: str(user_input.get(CONF_NAMING_STYLE, DEFAULT_NAMING_STYLE)),
        CONF_LANGUAGE: str(user_input.get(CONF_LANGUAGE, DEFAULT_LANGUAGE)),
        CONF_NAME_PREFIX: str(user_input.get(CONF_NAME_PREFIX, DEFAULT_NAME_PREFIX)).strip(),
        CONF_DISABLE_UNUSED: bool(user_input.get(CONF_DISABLE_UNUSED, DEFAULT_DISABLE_UNUSED)),
        CONF_CUSTOM_RULES: str(user_input.get(CONF_CUSTOM_RULES, DEFAULT_CUSTOM_RULES)),
    }
    errors: dict[str, str] = {}
    try:
        compile_custom_rules(cleaned[CONF_CUSTOM_RULES])
    except CustomRuleValidationError:
        errors[CONF_CUSTOM_RULES] = ERROR_INVALID_REGEX
    return cleaned, errors


class FriendlyNamerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle configuration and reconfiguration flows for Friendly Namer."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: ConfigEntry[Any],  # noqa: ARG004
    ) -> FriendlyNamerOptionsFlow:
        """Create the options flow handler."""
        return FriendlyNamerOptionsFlow()

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Handle the initial UI setup step."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()

        defaults: Mapping[str, Any] = {}
        errors: dict[str, str] = {}

        if user_input is not None:
            cleaned, errors = _validate_and_normalize_input(user_input)
            if not errors:
                return self.async_create_entry(title=NAME, data=cleaned)
            defaults = cleaned

        return self.async_show_form(
            step_id="user",
            data_schema=_build_settings_schema(defaults),  # type: ignore[arg-type]
            errors=errors,
        )

    async def async_step_reconfigure(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Handle reconfiguration of the existing Friendly Namer entry."""
        reconfigure_entry = self._get_reconfigure_entry()
        current_values: dict[str, Any] = {
            **reconfigure_entry.data,
            **reconfigure_entry.options,
        }
        errors: dict[str, str] = {}

        if user_input is not None:
            cleaned, errors = _validate_and_normalize_input(user_input)
            if not errors:
                if reconfigure_entry.options:
                    self.hass.config_entries.async_update_entry(
                        reconfigure_entry,
                        options={},
                    )
                return self.async_update_reload_and_abort(
                    reconfigure_entry,
                    data_updates=cleaned,
                )
            current_values = cleaned

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_build_settings_schema(current_values),  # type: ignore[arg-type]
            errors=errors,
        )


class FriendlyNamerOptionsFlow(OptionsFlowWithReload):
    """Handle runtime options updates for Friendly Namer."""

    async def async_step_init(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Manage Friendly Namer options."""
        current_values: dict[str, Any] = {
            **self.config_entry.data,
            **self.config_entry.options,
        }
        errors: dict[str, str] = {}

        if user_input is not None:
            cleaned, errors = _validate_and_normalize_input(user_input)
            if not errors:
                return self.async_create_entry(title="", data=cleaned)
            current_values = cleaned

        return self.async_show_form(
            step_id="init",
            data_schema=_build_settings_schema(current_values),  # type: ignore[arg-type]
            errors=errors,
        )
