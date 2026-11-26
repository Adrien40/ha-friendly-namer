"""Tests for the Friendly Namer config, reconfigure, and options flows."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.config_entries import SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType

from custom_components.friendly_namer.const import (
    CONF_CUSTOM_RULES,
    CONF_DISABLE_UNUSED,
    CONF_LANGUAGE,
    CONF_NAME_PREFIX,
    CONF_NAMING_STYLE,
    CONF_PROFILE,
    DOMAIN,
    ERROR_INVALID_REGEX,
    LANG_EN,
    LANG_FR,
    NAME,
    PROFILE_ALL,
    PROFILE_LIXEE_ZLINKY_TIC,
    STYLE_COMPACT_WITH_CODE,
    STYLE_DESCRIPTIVE_WITH_CODE,
    STYLE_HUMAN_ONLY,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from pytest_homeassistant_custom_component.common import MockConfigEntry


async def test_user_flow_creates_entry(hass: HomeAssistant) -> None:
    """Test initial user config flow from form display to entry creation."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_USER},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {}

    create_result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_PROFILE: PROFILE_ALL,
            CONF_NAMING_STYLE: STYLE_HUMAN_ONLY,
            CONF_LANGUAGE: LANG_FR,
            CONF_NAME_PREFIX: "  ZLinky TIC  ",
            CONF_DISABLE_UNUSED: False,
            CONF_CUSTOM_RULES: "# Ignore comment\n^Temp (\\d+)$ => Sonde \\1",
        },
    )
    assert create_result["type"] is FlowResultType.CREATE_ENTRY
    assert create_result["title"] == NAME
    assert create_result["data"] == {
        CONF_PROFILE: PROFILE_ALL,
        CONF_NAMING_STYLE: STYLE_HUMAN_ONLY,
        CONF_LANGUAGE: LANG_FR,
        CONF_NAME_PREFIX: "ZLinky TIC",
        CONF_DISABLE_UNUSED: False,
        CONF_CUSTOM_RULES: "# Ignore comment\n^Temp (\\d+)$ => Sonde \\1",
    }
    assert create_result["result"].unique_id == DOMAIN


async def test_user_flow_single_instance_abort(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test duplicate setup is blocked when an entry already exists."""
    mock_config_entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_USER},
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"


async def test_user_flow_invalid_regex_recovery(hass: HomeAssistant) -> None:
    """Test malformed custom rules report a translated validation error and recover."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_USER},
    )

    bad_result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_PROFILE: PROFILE_ALL,
            CONF_NAMING_STYLE: STYLE_HUMAN_ONLY,
            CONF_LANGUAGE: LANG_FR,
            CONF_NAME_PREFIX: "",
            CONF_DISABLE_UNUSED: False,
            CONF_CUSTOM_RULES: "[unclosed_group => Valid replacement",
        },
    )
    assert bad_result["type"] is FlowResultType.FORM
    assert bad_result["errors"] == {CONF_CUSTOM_RULES: ERROR_INVALID_REGEX}

    fixed_result = await hass.config_entries.flow.async_configure(
        bad_result["flow_id"],
        {
            CONF_PROFILE: PROFILE_LIXEE_ZLINKY_TIC,
            CONF_NAMING_STYLE: STYLE_HUMAN_ONLY,
            CONF_LANGUAGE: LANG_EN,
            CONF_NAME_PREFIX: "",
            CONF_DISABLE_UNUSED: True,
            CONF_CUSTOM_RULES: "",
        },
    )
    assert fixed_result["type"] is FlowResultType.CREATE_ENTRY
    assert fixed_result["data"][CONF_PROFILE] == PROFILE_LIXEE_ZLINKY_TIC


async def test_reconfigure_flow_updates_entry_and_clears_options(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test reconfiguration flow with invalid input recovery and stale options cleanup."""
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        mock_config_entry,
        options={CONF_LANGUAGE: LANG_FR},
    )
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    init_result = await mock_config_entry.start_reconfigure_flow(hass)
    assert init_result["type"] is FlowResultType.FORM
    assert init_result["step_id"] == "reconfigure"

    invalid_result = await hass.config_entries.flow.async_configure(
        init_result["flow_id"],
        {
            CONF_PROFILE: PROFILE_ALL,
            CONF_NAMING_STYLE: STYLE_COMPACT_WITH_CODE,
            CONF_LANGUAGE: LANG_EN,
            CONF_NAME_PREFIX: "",
            CONF_DISABLE_UNUSED: True,
            CONF_CUSTOM_RULES: "missing_separator_line",
        },
    )
    assert invalid_result["type"] is FlowResultType.FORM
    assert invalid_result["errors"] == {CONF_CUSTOM_RULES: ERROR_INVALID_REGEX}

    valid_result = await hass.config_entries.flow.async_configure(
        invalid_result["flow_id"],
        {
            CONF_PROFILE: PROFILE_LIXEE_ZLINKY_TIC,
            CONF_NAMING_STYLE: STYLE_COMPACT_WITH_CODE,
            CONF_LANGUAGE: LANG_EN,
            CONF_NAME_PREFIX: "{device} -",
            CONF_DISABLE_UNUSED: True,
            CONF_CUSTOM_RULES: "",
        },
    )
    assert valid_result["type"] is FlowResultType.ABORT
    assert valid_result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()

    assert mock_config_entry.options == {}
    assert mock_config_entry.data[CONF_LANGUAGE] == LANG_EN
    assert mock_config_entry.runtime_data.naming_style == STYLE_COMPACT_WITH_CODE
    assert mock_config_entry.runtime_data.name_prefix == "{device} -"

    # Exercise reconfigure again when options are already empty.
    second_init = await mock_config_entry.start_reconfigure_flow(hass)
    second_valid = await hass.config_entries.flow.async_configure(
        second_init["flow_id"],
        {
            CONF_PROFILE: PROFILE_ALL,
            CONF_NAMING_STYLE: STYLE_DESCRIPTIVE_WITH_CODE,
            CONF_LANGUAGE: LANG_FR,
            CONF_NAME_PREFIX: "",
            CONF_DISABLE_UNUSED: False,
            CONF_CUSTOM_RULES: "",
        },
    )
    assert second_valid["type"] is FlowResultType.ABORT
    assert second_valid["reason"] == "reconfigure_successful"


async def test_options_flow_validation_and_hot_reload(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test options flow validates custom regexes and reloads runtime configuration."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    opt_init = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    assert opt_init["type"] is FlowResultType.FORM
    assert opt_init["step_id"] == "init"

    opt_bad = await hass.config_entries.options.async_configure(
        opt_init["flow_id"],
        {
            CONF_PROFILE: PROFILE_ALL,
            CONF_NAMING_STYLE: STYLE_HUMAN_ONLY,
            CONF_LANGUAGE: LANG_EN,
            CONF_NAME_PREFIX: "",
            CONF_DISABLE_UNUSED: True,
            CONF_CUSTOM_RULES: "=> missing pattern",
        },
    )
    assert opt_bad["type"] is FlowResultType.FORM
    assert opt_bad["errors"] == {CONF_CUSTOM_RULES: ERROR_INVALID_REGEX}

    opt_ok = await hass.config_entries.options.async_configure(
        opt_bad["flow_id"],
        {
            CONF_PROFILE: PROFILE_ALL,
            CONF_NAMING_STYLE: STYLE_HUMAN_ONLY,
            CONF_LANGUAGE: LANG_EN,
            CONF_NAME_PREFIX: "Home",
            CONF_DISABLE_UNUSED: True,
            CONF_CUSTOM_RULES: "^esp_(\\w+)$ => ESP \\1",
        },
    )
    assert opt_ok["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    engine = mock_config_entry.runtime_data
    assert engine.naming_style == STYLE_HUMAN_ONLY
    assert engine.language == LANG_EN
    assert engine.name_prefix == "Home"
    assert engine.disable_unused is True
    assert len(engine.compiled_custom_rules) == 1
