"""Unit and integration tests for Friendly Namer models, profiles, and engine."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.friendly_namer.const import (
    CONF_CUSTOM_RULES,
    CONF_DISABLE_UNUSED,
    CONF_LANGUAGE,
    CONF_NAME_PREFIX,
    CONF_NAMING_STYLE,
    CONF_PROFILE,
    CONTRACT_BASE,
    CONTRACT_HPHC,
    CONTRACT_TEMPO,
    CONTRACT_UNKNOWN,
    DOMAIN,
    ERROR_ENTITY_NOT_FOUND,
    ISSUE_ORPHANED_BACKUPS,
    LANG_EN,
    LANG_FR,
    PROFILE_ALL,
    PROFILE_CUSTOM_RULES,
    PROFILE_LIXEE_ZLINKY_TIC,
    PROFILE_SOLAREDGE_MODBUS,
    PROFILE_ZIGBEE2MQTT_GENERIC,
    STATUS_APPLIED,
    STATUS_CUSTOMIZED,
    STATUS_PENDING,
    STYLE_COMPACT_WITH_CODE,
    STYLE_DESCRIPTIVE_WITH_CODE,
    STYLE_HUMAN_ONLY,
)
from custom_components.friendly_namer.engine import FriendlyNamerEngine
from custom_components.friendly_namer.models import EntityBackupRecord, RegisterDefinition
from custom_components.friendly_namer.profiles import (
    CustomRuleValidationError,
    apply_name_prefix,
    classify_tic_contract,
    compile_custom_rules,
    extract_object_id,
    is_solaredge_entity,
    is_zero_numeric_state,
    is_zigbee_multichannel_entity,
    is_zlinky_entity,
    match_entity_proposal,
    match_register_suffix,
    resolve_zlinky_register_key,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


def test_models_formatting_and_backup_serialization() -> None:
    """Test RegisterDefinition styles/languages and EntityBackupRecord round-trip."""
    east = RegisterDefinition(
        code="EAST",
        descriptive_fr="Énergie soutirée totale",
        descriptive_en="Total imported energy",
        compact_fr="Soutirage total",
        compact_en="Total import",
    )
    assert (
        east.format_name(STYLE_DESCRIPTIVE_WITH_CODE, LANG_FR) == "Énergie soutirée totale (EAST)"
    )
    assert east.format_name(STYLE_DESCRIPTIVE_WITH_CODE, LANG_EN) == "Total imported energy (EAST)"
    assert east.format_name(STYLE_HUMAN_ONLY, LANG_FR) == "Énergie soutirée totale"
    assert east.format_name(STYLE_HUMAN_ONLY, LANG_EN) == "Total imported energy"
    assert east.format_name(STYLE_COMPACT_WITH_CODE, LANG_FR) == "Soutirage total (EAST)"
    assert east.format_name(STYLE_COMPACT_WITH_CODE, LANG_EN) == "Total import (EAST)"

    no_code = RegisterDefinition(
        code="CUSTOM",
        descriptive_fr="Libellé sans code",
        descriptive_en="Label without code",
        compact_fr="Compact",
        compact_en="Compact EN",
        include_code=False,
    )
    assert no_code.format_name(STYLE_DESCRIPTIVE_WITH_CODE, LANG_FR) == "Libellé sans code"
    assert no_code.format_name(STYLE_COMPACT_WITH_CODE, LANG_EN) == "Compact EN"

    record_none = EntityBackupRecord.from_dict(
        {"entity_id": "sensor.test", "original_name": None, "original_disabled_by": None}
    )
    assert record_none.backed_up_at == ""
    assert record_none.original_name is None
    assert record_none.original_disabled_by is None

    record_full = EntityBackupRecord(
        entity_id="sensor.test_2",
        original_name="Initial",
        original_disabled_by="integration",
        backed_up_at="2026-11-25T12:00:00+00:00",
    )
    restored = EntityBackupRecord.from_dict(record_full.to_dict())
    assert restored == record_full


def test_profile_helpers_prefix_and_custom_rule_validation() -> None:
    """Test suffix extraction, prefix formatting, TIC contracts, and regex compilation."""
    assert extract_object_id("sensor.Compteur_Linky_EAST") == "compteur_linky_east"
    assert extract_object_id("standalone_object") == "standalone_object"
    assert match_register_suffix("east", ("east",)) == "east"
    assert match_register_suffix("zlinky_smaxsn_1", ("smaxsn_1", "smaxsn")) == "smaxsn_1"
    assert match_register_suffix("zlinky_linkquality", ("east", "sinsts")) is None

    # Z2M internal property aliases, short '_date', Linkquality, and original_name fallback
    assert resolve_zlinky_register_key("zlinky_tic_current_summ_delivered") == "east"
    assert resolve_zlinky_register_key("zlinky_tic_date") == "date"
    assert resolve_zlinky_register_key("zlinky_tic_current_date") == "date"
    assert resolve_zlinky_register_key("zlinky_tic_linkquality") == "linkquality"
    assert resolve_zlinky_register_key("zlinky_custom_sensor", "CCASN-1") == "ccasn_1"
    assert resolve_zlinky_register_key("zlinky_custom_sensor", "current_summ_received") == "eait"
    assert resolve_zlinky_register_key("zlinky_custom_sensor", "Energy") is None
    assert resolve_zlinky_register_key("zlinky_custom_sensor", None) is None
    # Exact TIC code label from Z2M wins over a shared property alias (historic mode)
    assert resolve_zlinky_register_key("zlinky_tic_rms_current", "IINST") == "iinst"
    assert resolve_zlinky_register_key("zlinky_tic_current_tier1_summ_delivered", "HCHC") == "hchc"

    # Confirmed-zero state detection helper (unknown/unavailable/missing are NOT zero)
    assert is_zero_numeric_state(None) is False
    assert is_zero_numeric_state("unknown") is False
    assert is_zero_numeric_state("unavailable") is False
    assert is_zero_numeric_state("nan") is False
    assert is_zero_numeric_state("9985.98") is False
    assert is_zero_numeric_state("0.00") is True

    # Static and {device} prefix handling
    assert apply_name_prefix("Tarif en cours", "", None) == "Tarif en cours"
    assert apply_name_prefix("Tarif en cours", "ZLinky TIC", None) == "ZLinky TIC Tarif en cours"
    assert apply_name_prefix("Tarif en cours", "{device} -", None) == "Tarif en cours"

    assert classify_tic_contract(["unknown", "unavailable", "", "BASE"]) == CONTRACT_BASE
    assert classify_tic_contract(["HPHC"]) == CONTRACT_HPHC
    assert classify_tic_contract(["Heures Creuses"]) == CONTRACT_HPHC
    assert classify_tic_contract(["BBRHCJB / TEMPO"]) == CONTRACT_TEMPO
    assert classify_tic_contract(["HC BLEU"]) == CONTRACT_TEMPO
    assert classify_tic_contract(["HPJR"]) == CONTRACT_TEMPO
    assert classify_tic_contract(["unrecognized_tariff"]) == CONTRACT_UNKNOWN
    assert classify_tic_contract(["TH.."]) == CONTRACT_BASE

    rules = compile_custom_rules(
        "\n# Comment line\nid:^sensor\\.shelly_(\\w+)$ => Shelly \\1\ntemp_(\\d+) => Sonde \\1\n"
    )
    assert len(rules) == 2
    assert rules[0].matches_full_entity_id is True
    assert rules[1].matches_full_entity_id is False

    with pytest.raises(CustomRuleValidationError) as err_missing_sep:
        compile_custom_rules("invalid line")
    assert err_missing_sep.value.line_number == 1

    with pytest.raises(CustomRuleValidationError):
        compile_custom_rules("   => Something")

    with pytest.raises(CustomRuleValidationError):
        compile_custom_rules("^foo$ =>   ")

    with pytest.raises(CustomRuleValidationError):
        compile_custom_rules("[broken => Valid")

    with pytest.raises(CustomRuleValidationError):
        compile_custom_rules("^(temp)_(\\d+)$ => \\3")

    with pytest.raises(CustomRuleValidationError):
        compile_custom_rules("^(temp)_(\\d+)$ => \\g<3>")

    with pytest.raises(CustomRuleValidationError):
        compile_custom_rules("^(?P<name>temp)$ => \\g<missing>")

    valid_named = compile_custom_rules("^(?P<n>temp)_(\\d+)$ => \\g<n> \\g<2>")
    assert len(valid_named) == 1

    valid_escapes = compile_custom_rules("^(temp)_(\\d+)$ => \\1\\n\\t\\\\")
    assert len(valid_escapes) == 1

    for bad_template in ("^foo$ => \\d", "^foo$ => \\q", "^foo$ => C:\\x", "^foo$ => trailing\\"):
        with pytest.raises(CustomRuleValidationError):
            compile_custom_rules(bad_template)


async def test_all_profiles_matching_and_edge_cases(hass: HomeAssistant) -> None:
    """Test ZLinky, SolarEdge, Zigbee2MQTT, prefixes, and custom rules matching branches."""
    source_entry = MockConfigEntry(domain="mqtt", title="MQTT")
    source_entry.add_to_hass(hass)
    device_reg = dr.async_get(hass)
    entity_reg = er.async_get(hass)

    zlinky_dev = device_reg.async_get_or_create(
        config_entry_id=source_entry.entry_id,
        identifiers={("mqtt", "zl_dev")},
        manufacturer="LiXee",
        model="ZLinky_TIC",
        name="Linky Salon",
    )
    generic_dev = device_reg.async_get_or_create(
        config_entry_id=source_entry.entry_id,
        identifiers={("esphome", "esp_dev")},
        manufacturer="Espressif",
        model="ESP32",
    )
    solaredge_dev = device_reg.async_get_or_create(
        config_entry_id=source_entry.entry_id,
        identifiers={("modbus", "se_dev")},
        manufacturer="SolarEdge",
        model="SE10K",
    )
    z2m_dev_via_identifier = device_reg.async_get_or_create(
        config_entry_id=source_entry.entry_id,
        identifiers={("zigbee2mqtt", "0xabc")},
        manufacturer="Aqara",
        model="Relay",
    )

    assert apply_name_prefix("Version TIC", "{device} -", zlinky_dev) == "Linky Salon - Version TIC"

    easf01 = entity_reg.async_get_or_create(
        "sensor",
        "mqtt",
        "zl_easf01",
        suggested_object_id="compteur_easf01",
        device_id=zlinky_dev.id,
    )
    easf02 = entity_reg.async_get_or_create(
        "sensor",
        "mqtt",
        "zl_easf02",
        suggested_object_id="compteur_easf02",
        device_id=zlinky_dev.id,
    )
    zl_lqi = entity_reg.async_get_or_create(
        "sensor",
        "mqtt",
        "zl_lqi",
        suggested_object_id="compteur_linkquality",
        device_id=zlinky_dev.id,
    )
    zl_urms1 = entity_reg.async_get_or_create(
        "sensor",
        "mqtt",
        "zl_urms1",
        suggested_object_id="compteur_rms_voltage",
        device_id=zlinky_dev.id,
    )
    zl_unknown = entity_reg.async_get_or_create(
        "sensor",
        "mqtt",
        "zl_unknown_attr",
        suggested_object_id="compteur_unrecognized_field",
        device_id=zlinky_dev.id,
    )
    fallback_linky = entity_reg.async_get_or_create(
        "sensor",
        "template",
        "manual_linky_east",
        suggested_object_id="mon_linky_east",
        device_id=generic_dev.id,
    )

    assert is_zlinky_entity(easf01, zlinky_dev) is True
    assert is_zlinky_entity(fallback_linky, generic_dev) is True

    # Base contract single-phase vs three-phase & non-zero historical index protection
    prop_base_1p = match_entity_proposal(
        easf02,
        zlinky_dev,
        profile=PROFILE_LIXEE_ZLINKY_TIC,
        naming_style=STYLE_HUMAN_ONLY,
        language=LANG_FR,
        tic_contract=CONTRACT_BASE,
        is_three_phase=False,
        entity_state="0.0",
    )
    assert prop_base_1p is not None
    assert prop_base_1p.unused_register is True

    prop_base_nonzero = match_entity_proposal(
        easf02,
        zlinky_dev,
        profile=PROFILE_LIXEE_ZLINKY_TIC,
        naming_style=STYLE_HUMAN_ONLY,
        language=LANG_FR,
        tic_contract=CONTRACT_BASE,
        is_three_phase=False,
        entity_state="9985.98",
    )
    assert prop_base_nonzero is not None
    assert prop_base_nonzero.unused_register is False

    prop_base_unavailable = match_entity_proposal(
        easf02,
        zlinky_dev,
        profile=PROFILE_LIXEE_ZLINKY_TIC,
        naming_style=STYLE_HUMAN_ONLY,
        language=LANG_FR,
        tic_contract=CONTRACT_BASE,
        is_three_phase=False,
        entity_state="unavailable",
    )
    assert prop_base_unavailable is not None
    assert prop_base_unavailable.unused_register is False

    prop_base_3p = match_entity_proposal(
        easf02,
        zlinky_dev,
        profile=PROFILE_LIXEE_ZLINKY_TIC,
        naming_style=STYLE_HUMAN_ONLY,
        language=LANG_FR,
        tic_contract=CONTRACT_BASE,
        is_three_phase=True,
    )
    assert prop_base_3p is not None
    assert prop_base_3p.unused_register is False

    # Single-phase vs three-phase voltage label adaptation + Linkquality support
    assert (
        match_entity_proposal(
            zl_urms1,
            zlinky_dev,
            profile=PROFILE_LIXEE_ZLINKY_TIC,
            naming_style=STYLE_HUMAN_ONLY,
            language=LANG_FR,
            is_three_phase=False,
        ).proposed_name  # type: ignore[union-attr]
        == "Tension"
    )
    assert (
        match_entity_proposal(
            zl_urms1,
            zlinky_dev,
            profile=PROFILE_LIXEE_ZLINKY_TIC,
            naming_style=STYLE_HUMAN_ONLY,
            language=LANG_FR,
            is_three_phase=True,
        ).proposed_name  # type: ignore[union-attr]
        == "Tension phase 1"
    )
    assert (
        match_entity_proposal(
            zl_lqi,
            zlinky_dev,
            profile=PROFILE_LIXEE_ZLINKY_TIC,
            naming_style=STYLE_HUMAN_ONLY,
            language=LANG_FR,
        ).proposed_name  # type: ignore[union-attr]
        == "Qualité du signal"
    )

    # Base, HP/HC, and Tempo contract label adaptation on EASF01
    assert (
        match_entity_proposal(
            easf01,
            zlinky_dev,
            profile=PROFILE_LIXEE_ZLINKY_TIC,
            naming_style=STYLE_HUMAN_ONLY,
            language=LANG_FR,
            tic_contract=CONTRACT_BASE,
        ).proposed_name  # type: ignore[union-attr]
        == "Index Base"
    )
    assert (
        match_entity_proposal(
            easf01,
            zlinky_dev,
            profile=PROFILE_LIXEE_ZLINKY_TIC,
            naming_style=STYLE_DESCRIPTIVE_WITH_CODE,
            language=LANG_FR,
            tic_contract=CONTRACT_HPHC,
        ).proposed_name  # type: ignore[union-attr]
        == "Index Heures Creuses (EASF01)"
    )
    assert (
        match_entity_proposal(
            easf01,
            zlinky_dev,
            profile=PROFILE_LIXEE_ZLINKY_TIC,
            naming_style=STYLE_HUMAN_ONLY,
            language=LANG_FR,
            tic_contract=CONTRACT_TEMPO,
        ).proposed_name  # type: ignore[union-attr]
        == "Index Tempo HC Bleu"
    )
    assert (
        match_entity_proposal(
            zl_unknown,
            zlinky_dev,
            profile=PROFILE_LIXEE_ZLINKY_TIC,
            naming_style=STYLE_HUMAN_ONLY,
            language=LANG_FR,
        )
        is None
    )

    # SolarEdge detection branches
    se_by_dev = entity_reg.async_get_or_create(
        "sensor",
        "modbus",
        "se_dc_power",
        suggested_object_id="inverter_dc_power",
        device_id=solaredge_dev.id,
    )
    se_by_obj = entity_reg.async_get_or_create(
        "sensor",
        "modbus",
        "se_temp",
        suggested_object_id="solaredge_temperature",
        device_id=generic_dev.id,
    )
    se_unknown = entity_reg.async_get_or_create(
        "sensor",
        "solaredge_modbus",
        "se_serial",
        suggested_object_id="solaredge_unknown_reg",
    )
    assert is_solaredge_entity(se_by_dev, solaredge_dev) is True
    assert is_solaredge_entity(se_by_obj, generic_dev) is True
    assert is_solaredge_entity(se_unknown, None) is True
    assert is_solaredge_entity(zl_unknown, None) is False
    assert (
        match_entity_proposal(
            se_by_dev,
            solaredge_dev,
            profile=PROFILE_SOLAREDGE_MODBUS,
            naming_style=STYLE_DESCRIPTIVE_WITH_CODE,
            language=LANG_EN,
        ).proposed_name  # type: ignore[union-attr]
        == "DC power (DC_POWER)"
    )
    assert (
        match_entity_proposal(
            se_unknown,
            None,
            profile=PROFILE_SOLAREDGE_MODBUS,
            naming_style=STYLE_HUMAN_ONLY,
            language=LANG_EN,
        )
        is None
    )

    # Zigbee2MQTT multi-channel branches
    z2m_l1 = entity_reg.async_get_or_create(
        "switch",
        "custom_zigbee",
        "0xabc_l1",
        suggested_object_id="relay_l1",
        device_id=z2m_dev_via_identifier.id,
    )
    z2m_unknown = entity_reg.async_get_or_create(
        "switch",
        "mqtt",
        "0xabc_power_on",
        suggested_object_id="relay_power_on_behavior",
    )
    esp_switch = entity_reg.async_get_or_create(
        "switch",
        "esphome",
        "esp_relay",
        suggested_object_id="esp_board_status",
        device_id=generic_dev.id,
        original_name="Board Temp 2",
    )
    esp_alone = entity_reg.async_get_or_create(
        "sensor",
        "esphome",
        "esp_alone",
        suggested_object_id="shelly_em_power",
    )
    assert is_zigbee_multichannel_entity(z2m_l1, z2m_dev_via_identifier) is True
    assert is_zigbee_multichannel_entity(esp_switch, generic_dev) is False
    assert is_zigbee_multichannel_entity(esp_alone, None) is False
    assert (
        match_entity_proposal(
            z2m_l1,
            z2m_dev_via_identifier,
            profile=PROFILE_ZIGBEE2MQTT_GENERIC,
            naming_style=STYLE_DESCRIPTIVE_WITH_CODE,
            language=LANG_FR,
        ).proposed_name  # type: ignore[union-attr]
        == "Voie 1 (L1)"
    )
    assert (
        match_entity_proposal(
            z2m_unknown,
            None,
            profile=PROFILE_ZIGBEE2MQTT_GENERIC,
            naming_style=STYLE_HUMAN_ONLY,
            language=LANG_FR,
        )
        is None
    )

    # Custom rules: source_name match, empty capture fallback, object_id/entity_id match, no match
    custom_compiled = compile_custom_rules(
        "(x)?Board Temp 2 => \\1\n"
        "Board Temp (\\d+) => Carte Sonde \\1\n"
        "(y)?shelly_em_power => \\1\n"
        "id:^sensor\\.shelly_em_power$ => Shelly Puissance\n"
    )
    matched_name = match_entity_proposal(
        esp_switch,
        generic_dev,
        profile=PROFILE_CUSTOM_RULES,
        naming_style=STYLE_HUMAN_ONLY,
        language=LANG_FR,
        name_prefix="ESP",
        custom_rules=custom_compiled,
    )
    assert matched_name is not None
    assert matched_name.proposed_name == "ESP Carte Sonde 2"

    matched_id = match_entity_proposal(
        esp_alone,
        None,
        profile=PROFILE_CUSTOM_RULES,
        naming_style=STYLE_HUMAN_ONLY,
        language=LANG_FR,
        custom_rules=custom_compiled,
    )
    assert matched_id is not None
    assert matched_id.proposed_name == "Shelly Puissance"

    unmatched_custom = match_entity_proposal(
        z2m_unknown,
        None,
        profile=PROFILE_CUSTOM_RULES,
        naming_style=STYLE_HUMAN_ONLY,
        language=LANG_FR,
        custom_rules=compile_custom_rules("^never_matches$ => Ignored"),
    )
    assert unmatched_custom is None

    assert (
        match_entity_proposal(
            esp_alone,
            None,
            profile=PROFILE_CUSTOM_RULES,
            naming_style=STYLE_HUMAN_ONLY,
            language=LANG_FR,
            custom_rules=(),
        )
        is None
    )

    # Priority in PROFILE_ALL: ZLinky hardware profile wins over generic custom rule
    priority_match = match_entity_proposal(
        easf01,
        zlinky_dev,
        profile=PROFILE_ALL,
        naming_style=STYLE_HUMAN_ONLY,
        language=LANG_FR,
        tic_contract=CONTRACT_BASE,
        custom_rules=compile_custom_rules("compteur_easf01 => Should Not Win"),
    )
    assert priority_match is not None
    assert priority_match.profile == PROFILE_LIXEE_ZLINKY_TIC
    assert priority_match.proposed_name == "Index Base"


async def test_engine_lifecycle_backups_overrides_orphans_and_errors(
    hass: HomeAssistant,
) -> None:
    """Test preview, apply, overrides, idempotent backups, disable_unused, restore, and repairs."""
    mqtt_entry = MockConfigEntry(domain="mqtt", title="MQTT")
    mqtt_entry.add_to_hass(hass)

    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Friendly Namer",
        unique_id=DOMAIN,
        data={
            CONF_PROFILE: PROFILE_ALL,
            CONF_NAMING_STYLE: STYLE_HUMAN_ONLY,
            CONF_LANGUAGE: LANG_FR,
            CONF_NAME_PREFIX: "",
            CONF_DISABLE_UNUSED: False,
            CONF_CUSTOM_RULES: "",
        },
    )
    entry.add_to_hass(hass)

    device_reg = dr.async_get(hass)
    entity_reg = er.async_get(hass)

    zlinky_device = device_reg.async_get_or_create(
        config_entry_id=mqtt_entry.entry_id,
        identifiers={("mqtt", "zlinky_main")},
        manufacturer="LiXee",
        model="ZLinky_TIC",
        name="Linky Maison",
    )
    zlinky_3p_device = device_reg.async_get_or_create(
        config_entry_id=mqtt_entry.entry_id,
        identifiers={("mqtt", "zlinky_3p")},
        manufacturer="LiXee",
        model="ZLinky_TIC",
        name="Linky Tri",
    )

    east = entity_reg.async_get_or_create(
        "sensor",
        "mqtt",
        "zl_east",
        suggested_object_id="zlinky_tic_east",
        device_id=zlinky_device.id,
        original_name="Energy",
    )
    easf02 = entity_reg.async_get_or_create(
        "sensor",
        "mqtt",
        "zl_easf02",
        suggested_object_id="zlinky_tic_easf02",
        device_id=zlinky_device.id,
        original_name="Energy",
    )
    easd01_nonzero = entity_reg.async_get_or_create(
        "sensor",
        "mqtt",
        "zl_easd01",
        suggested_object_id="zlinky_tic_active_energy_out_d01",
        device_id=zlinky_device.id,
        original_name="EASD01",
    )
    hass.states.async_set(easd01_nonzero.entity_id, "28069.75")
    hass.states.async_set(easf02.entity_id, "0")
    erq1_pre_disabled = entity_reg.async_get_or_create(
        "sensor",
        "mqtt",
        "zl_erq1",
        suggested_object_id="zlinky_tic_erq1",
        device_id=zlinky_device.id,
        original_name="Reactive",
        disabled_by=er.RegistryEntryDisabler.INTEGRATION,
    )
    entity_reg.async_get_or_create(
        "sensor",
        "mqtt",
        "zl_ngtf",
        suggested_object_id="zlinky_tic_current_tarif",
        device_id=zlinky_device.id,
        original_name="Tariff",
    )
    entity_reg.async_get_or_create(
        "sensor",
        "mqtt",
        "zl_urms2_zero",
        suggested_object_id="zlinky_tic_urms2",
        device_id=zlinky_device.id,
    )
    hass.states.async_set("sensor.zlinky_tic_current_tarif", "BASE")
    hass.states.async_set("sensor.zlinky_tic_urms2", "unavailable")

    # Three-phase meter with positive voltage on phase 2
    entity_reg.async_get_or_create(
        "sensor",
        "mqtt",
        "zl3p_ngtf",
        suggested_object_id="zlinky_3p_current_tarif",
        device_id=zlinky_3p_device.id,
    )
    entity_reg.async_get_or_create(
        "sensor",
        "mqtt",
        "zl3p_urms2",
        suggested_object_id="zlinky_3p_urms2",
        device_id=zlinky_3p_device.id,
    )
    hass.states.async_set("sensor.zlinky_3p_current_tarif", "BASE")
    hass.states.async_set("sensor.zlinky_3p_urms2", "232.4")

    unmatched = entity_reg.async_get_or_create(
        "sensor",
        "esphome",
        "esp_humidity",
        suggested_object_id="living_room_humidity",
        original_name="Humidity",
    )

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    engine = entry.runtime_data

    # Initial preview: human-only clean labels without technical codes
    preview = await engine.async_preview(disable_unused=True)
    by_id = {item["entity_id"]: item for item in preview["items"]}
    assert by_id[east.entity_id]["proposed_name"] == "Énergie soutirée totale"
    assert by_id["sensor.zlinky_tic_current_tarif"]["proposed_name"] == "Option tarifaire"
    assert by_id[east.entity_id]["status"] == STATUS_PENDING
    assert by_id[easf02.entity_id]["proposed_disable"] is True
    assert by_id[easd01_nonzero.entity_id]["proposed_name"] == "Index distributeur 01"
    assert by_id[easd01_nonzero.entity_id]["proposed_disable"] is False
    assert by_id[erq1_pre_disabled.entity_id]["proposed_disable"] is False

    # Preview with runtime name_prefix override
    prefixed_preview = await engine.async_preview(name_prefix="ZLinky TIC")
    prefixed_by_id = {item["entity_id"]: item for item in prefixed_preview["items"]}
    assert prefixed_by_id[east.entity_id]["proposed_name"] == "ZLinky TIC Énergie soutirée totale"

    # Error handling when applying to unknown entity_id or override
    with pytest.raises(HomeAssistantError) as err_missing_apply:
        await engine.async_apply(entity_ids=["sensor.does_not_exist"])
    assert err_missing_apply.value.translation_domain == DOMAIN
    assert err_missing_apply.value.translation_key == ERROR_ENTITY_NOT_FOUND

    with pytest.raises(HomeAssistantError):
        await engine.async_apply(overrides={"sensor.ghost_override": "Custom"})

    # Apply subset including disable_unused, whitespace-only override fallback, and unmatched entity
    apply_res = await engine.async_apply(
        entity_ids=[
            east.entity_id,
            easf02.entity_id,
            erq1_pre_disabled.entity_id,
            unmatched.entity_id,
        ],
        overrides={east.entity_id: "   "},
        disable_unused=True,
    )
    assert set(apply_res["updated"]) == {
        east.entity_id,
        easf02.entity_id,
        erq1_pre_disabled.entity_id,
    }
    assert apply_res["disabled"] == [easf02.entity_id]
    assert apply_res["backup_count"] == 3

    updated_easf02 = entity_reg.async_get(easf02.entity_id)
    assert updated_easf02 is not None
    assert updated_easf02.disabled_by is er.RegistryEntryDisabler.USER

    first_backup = engine.backups[east.entity_id]
    assert first_backup.original_name is None

    # Re-applying identical proposal is an idempotent no-op
    noop_res = await engine.async_apply(entity_ids=[east.entity_id])
    assert noop_res["updated"] == []

    # Second apply with custom override updates registry to 'customized' WITHOUT overwriting backup
    custom_res = await engine.async_apply(
        entity_ids=[east.entity_id],
        overrides={east.entity_id: "Compteur Général Soutiré"},
    )
    assert custom_res["updated"] == [east.entity_id]
    assert engine.backups[east.entity_id] == first_backup

    preview_after = await engine.async_preview()
    after_by_id = {item["entity_id"]: item for item in preview_after["items"]}
    assert after_by_id[east.entity_id]["status"] == STATUS_CUSTOMIZED
    assert after_by_id[easf02.entity_id]["status"] == STATUS_APPLIED

    # Full apply updates remaining matched entities
    full_apply = await engine.async_apply()
    assert "sensor.zlinky_tic_current_tarif" in full_apply["updated"]

    # Persistence reload check via a fresh engine instance reading Store
    reloaded_engine = FriendlyNamerEngine(hass, entry)
    await reloaded_engine.async_load()
    assert reloaded_engine.backup_count == engine.backup_count
    assert reloaded_engine.backups[east.entity_id].original_name is None
    assert (
        reloaded_engine.backups[erq1_pre_disabled.entity_id].original_disabled_by == "integration"
    )

    # Partial restore of east and pre-disabled erq1
    partial_restore = await engine.async_restore(
        entity_ids=[east.entity_id, erq1_pre_disabled.entity_id]
    )
    assert set(partial_restore["restored"]) == {east.entity_id, erq1_pre_disabled.entity_id}
    assert entity_reg.async_get(east.entity_id).name is None  # type: ignore[union-attr]
    assert (
        entity_reg.async_get(erq1_pre_disabled.entity_id).disabled_by  # type: ignore[union-attr]
        is er.RegistryEntryDisabler.INTEGRATION
    )

    # Restore error on non-existent entity_id
    with pytest.raises(HomeAssistantError) as err_missing_restore:
        await engine.async_restore(entity_ids=["sensor.unknown_restore_target"])
    assert err_missing_restore.value.translation_key == ERROR_ENTITY_NOT_FOUND

    # Orphaned backup detection & Repair issue creation
    entity_reg.async_remove(easf02.entity_id)
    hass.states.async_remove(easf02.entity_id)
    orphan_preview = await engine.async_preview()
    assert easf02.entity_id in orphan_preview["orphaned_backups"]
    issue_reg = ir.async_get(hass)
    assert issue_reg.async_get_issue(DOMAIN, ISSUE_ORPHANED_BACKUPS) is not None

    # Restore all remaining active backups while orphan remains tracked
    restore_all = await engine.async_restore()
    assert easf02.entity_id in restore_all["orphaned"]
    assert issue_reg.async_get_issue(DOMAIN, ISSUE_ORPHANED_BACKUPS) is not None

    # Calling restore again with only orphaned backup exercises backups_dirty=False branch
    restore_only_orphan = await engine.async_restore(entity_ids=[easf02.entity_id])
    assert restore_only_orphan["restored"] == []
    assert restore_only_orphan["orphaned"] == [easf02.entity_id]

    # Recreating the missing entity and restoring clears the Repair issue
    recreated = entity_reg.async_get_or_create(
        "sensor",
        "mqtt",
        "zl_easf02",
        suggested_object_id="zlinky_tic_easf02",
        device_id=zlinky_device.id,
        original_name="Energy",
    )
    assert recreated.entity_id == easf02.entity_id
    final_restore = await engine.async_restore()
    assert final_restore["restored"] == [easf02.entity_id]
    assert final_restore["backup_count"] == 0
    assert issue_reg.async_get_issue(DOMAIN, ISSUE_ORPHANED_BACKUPS) is None


async def test_full_z2m_zlinky_36_exposes_real_world_snapshot(hass: HomeAssistant) -> None:
    """Verify all 36 real-world Z2M ZLinky_TIC exposes match via properties or TIC codes."""
    mqtt_entry = MockConfigEntry(domain="mqtt", title="MQTT")
    mqtt_entry.add_to_hass(hass)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Friendly Namer",
        unique_id=DOMAIN,
        data={
            CONF_PROFILE: PROFILE_LIXEE_ZLINKY_TIC,
            CONF_NAMING_STYLE: STYLE_HUMAN_ONLY,
            CONF_LANGUAGE: LANG_FR,
            CONF_NAME_PREFIX: "",
            CONF_DISABLE_UNUSED: True,
            CONF_CUSTOM_RULES: "",
        },
    )
    entry.add_to_hass(hass)

    device_reg = dr.async_get(hass)
    entity_reg = er.async_get(hass)
    zlinky_device = device_reg.async_get_or_create(
        config_entry_id=mqtt_entry.entry_id,
        identifiers={("mqtt", "zlinky_real_36")},
        manufacturer="LiXee",
        model="ZLinky_TIC",
        name="ZLinky_TIC",
    )

    # Mix of Z2M internal MQTT property names and direct TIC code suffixes across all 36 exposes
    real_z2m_entities: list[tuple[str, str, str, str, bool]] = [
        ("current_summ_delivered", "EAST", "70479.44", "Énergie soutirée totale", False),
        ("current_summ_received", "EAIT", "4845.28", "Énergie injectée totale", False),
        ("current_tier1_summ_delivered", "EASF01", "60493.46", "Index Base", False),
        ("current_tier2_summ_delivered", "EASF02", "9985.98", "Index tarifaire 02", False),
        ("meter_serial_number", "ADSC", "021675614899", "Numéro de série", False),
        ("site_id", "PRM", "16473516532901", "Numéro PRM", False),
        ("available_power", "PREF", "9", "Puissance souscrite", False),
        ("power_threshold", "PCOUP", "9", "Puissance de coupure", False),
        ("software_revision", "VTIC", "2", "Version TIC", False),
        ("active_power", "CCASN", "1168", "Courbe de charge soutirée - Puissance", False),
        (
            "active_power_ph_b",
            "CCASN-1",
            "1160",
            "Courbe de charge soutirée précédente - Puissance",
            False,
        ),
        ("average_rms_voltage_meas_period", "UMOY1", "230", "Tension moyenne", False),
        ("total_reactive_power", "ERQ1", "536031", "Énergie réactive Q1", True),
        ("reactive_power", "ERQ2", "-13317", "Énergie réactive Q2", True),
        ("reactive_power_ph_b", "ERQ3", "11393", "Énergie réactive Q3", True),
        ("reactive_power_ph_c", "ERQ4", "-4885", "Énergie réactive Q4", True),
        ("rms_current", "IRMS1", "5", "Courant", False),
        ("rms_voltage", "URMS1", "229", "Tension", False),
        ("active_energy_out_d01", "EASD01", "28069.75", "Index distributeur 01", False),
        ("date", "DATE", "H261126225442", "Date du compteur", False),
        ("current_index_tarif", "NTARF", "1", "Numéro de tarif", False),
        ("current_price", "LTARF", "BASE", "Tarif en cours", False),
        ("current_tarif", "NGTF", "BASE", "Option tarifaire", False),
        ("injected_active_load_n", "CCAIN", "0", "Courbe de charge injectée - Puissance", False),
        (
            "injected_active_load_n1",
            "CCAIN-1",
            "0",
            "Courbe de charge injectée précédente - Puissance",
            False,
        ),
        ("injected_v_a", "SINSTI", "0", "Puissance injectée", False),
        ("injected_v_a_max_n", "SMAXIN", "620", "Puissance injectée max du jour", False),
        ("injected_v_a_max_n1", "SMAXIN-1", "1020", "Puissance injectée max de la veille", False),
        ("message1", "MSG1", "PAS DE MESSAGE", "Message 1", False),
        ("message2", "MSG2", "", "Message 2", False),
        ("relais", "RELAIS", "0", "État des relais", False),
        ("status_register", "STGE", "003A8101", "Registre d'état", False),
        ("active_power_max", "SMAXSN", "4350", "Puissance max du jour", False),
        ("apparent_power", "SINSTS", "1073", "Puissance soutirée", False),
        ("drawn_v_a_max_n1", "SMAXSN-1", "2270", "Puissance max de la veille", False),
        ("linkquality", "Linkquality", "132", "Qualité du signal", False),
    ]

    for suffix, z2m_label, state_val, _, _ in real_z2m_entities:
        reg_entry = entity_reg.async_get_or_create(
            "sensor",
            "mqtt",
            f"z2m_36_{suffix}",
            suggested_object_id=f"zlinky_tic_{suffix}",
            device_id=zlinky_device.id,
            original_name=z2m_label,
        )
        hass.states.async_set(reg_entry.entity_id, state_val)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    preview = await entry.runtime_data.async_preview()
    assert preview["total_count"] == 36
    by_id = {item["entity_id"]: item for item in preview["items"]}

    for suffix, _, _, expected_name, expected_disable in real_z2m_entities:
        entity_id = f"sensor.zlinky_tic_{suffix}"
        assert by_id[entity_id]["proposed_name"] == expected_name
        assert by_id[entity_id]["proposed_disable"] is expected_disable


async def test_contract_priority_prefers_calendar_over_period_label(hass: HomeAssistant) -> None:
    """NGTF (calendar) must win over LTARF (period label) regardless of registry order."""
    mqtt_entry = MockConfigEntry(domain="mqtt", title="MQTT")
    mqtt_entry.add_to_hass(hass)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Friendly Namer",
        unique_id=DOMAIN,
        data={
            CONF_PROFILE: PROFILE_LIXEE_ZLINKY_TIC,
            CONF_NAMING_STYLE: STYLE_HUMAN_ONLY,
            CONF_LANGUAGE: LANG_FR,
            CONF_NAME_PREFIX: "",
            CONF_DISABLE_UNUSED: False,
            CONF_CUSTOM_RULES: "",
        },
    )
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=mqtt_entry.entry_id,
        identifiers={("mqtt", "zlinky_tempo")},
        manufacturer="LiXee",
        model="ZLinky_TIC",
        name="ZLinky Tempo",
    )
    entity_reg = er.async_get(hass)
    # LTARF registered first with an ambiguous 'HC' label, NGTF second with the real calendar
    for suffix, label, state in (
        ("current_price", "LTARF", "HC BLEU"),
        ("current_tarif", "NGTF", "TEMPO"),
        ("current_tier1_summ_delivered", "EASF01", "1234.5"),
    ):
        reg_entry = entity_reg.async_get_or_create(
            "sensor",
            "mqtt",
            f"tempo_{suffix}",
            suggested_object_id=f"zlinky_tempo_{suffix}",
            device_id=device.id,
            original_name=label,
        )
        hass.states.async_set(reg_entry.entity_id, state)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    preview = await entry.runtime_data.async_preview()
    by_id = {item["entity_id"]: item for item in preview["items"]}
    easf01_id = "sensor.zlinky_tempo_current_tier1_summ_delivered"
    assert by_id[easf01_id]["proposed_name"] == "Index Tempo HC Bleu"


async def test_custom_rules_idempotent_with_preexisting_user_name(hass: HomeAssistant) -> None:
    """Custom rules keep pre-existing user-customized names and stay idempotent across applies."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Friendly Namer",
        unique_id=DOMAIN,
        data={
            CONF_PROFILE: PROFILE_CUSTOM_RULES,
            CONF_NAMING_STYLE: STYLE_HUMAN_ONLY,
            CONF_LANGUAGE: LANG_FR,
            CONF_NAME_PREFIX: "",
            CONF_DISABLE_UNUSED: False,
            CONF_CUSTOM_RULES: "^(.*)$ => Salon \\1",
        },
    )
    entry.add_to_hass(hass)

    entity_reg = er.async_get(hass)
    light_entry = entity_reg.async_get_or_create(
        "light",
        "hue",
        "hue_applique_1",
        suggested_object_id="applique",
        original_name="Applique",
    )
    entity_reg.async_update_entity(light_entry.entity_id, name="Ma Applique")

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    engine = entry.runtime_data

    # Before first apply: uses user's pre-existing custom name
    first_preview = await engine.async_preview()
    first_item = next(i for i in first_preview["items"] if i["entity_id"] == light_entry.entity_id)
    assert first_item["proposed_name"] == "Salon Ma Applique"
    assert first_item["status"] == STATUS_PENDING

    # First apply: renames to 'Salon Ma Applique' and backs up 'Ma Applique'
    first_apply = await engine.async_apply(entity_ids=[light_entry.entity_id])
    assert first_apply["updated"] == [light_entry.entity_id]
    assert entity_reg.async_get(light_entry.entity_id).name == "Salon Ma Applique"  # type: ignore[union-attr]

    # Second preview/apply: remains idempotent and applied
    second_preview = await engine.async_preview()
    second_item = next(
        i for i in second_preview["items"] if i["entity_id"] == light_entry.entity_id
    )
    assert second_item["proposed_name"] == "Salon Ma Applique"
    assert second_item["status"] == STATUS_APPLIED
    second_apply = await engine.async_apply(entity_ids=[light_entry.entity_id])
    assert second_apply["updated"] == []

    # Restore brings back exact user name 'Ma Applique'
    await engine.async_restore(entity_ids=[light_entry.entity_id])
    assert entity_reg.async_get(light_entry.entity_id).name == "Ma Applique"  # type: ignore[union-attr]


async def test_three_part_device_identifier_does_not_break_preview(hass: HomeAssistant) -> None:
    """Devices with 3-part identifier tuples must not crash preview under 'all'."""
    other_entry = MockConfigEntry(domain="custom_hub", title="Custom Hub")
    other_entry.add_to_hass(hass)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Friendly Namer",
        unique_id=DOMAIN,
        data={
            CONF_PROFILE: PROFILE_ALL,
            CONF_NAMING_STYLE: STYLE_HUMAN_ONLY,
            CONF_LANGUAGE: LANG_FR,
            CONF_NAME_PREFIX: "",
            CONF_DISABLE_UNUSED: False,
            CONF_CUSTOM_RULES: "",
        },
    )
    entry.add_to_hass(hass)

    device_reg = dr.async_get(hass)
    three_part_device = device_reg.async_get_or_create(
        config_entry_id=other_entry.entry_id,
        identifiers={("custom_hub", "sub_domain", "device_42")},  # type: ignore[arg-type]
        name="Three Part Device",
    )
    z2m_three_part = device_reg.async_get_or_create(
        config_entry_id=other_entry.entry_id,
        identifiers={("zigbee2mqtt", "bridge", "0xdef")},  # type: ignore[arg-type]
        name="Aqara Double",
    )
    entity_reg = er.async_get(hass)
    entity_reg.async_get_or_create(
        "sensor",
        "custom_hub",
        "tp_sensor",
        suggested_object_id="three_part_sensor",
        device_id=three_part_device.id,
        original_name="Status",
    )
    z2m_switch = entity_reg.async_get_or_create(
        "switch",
        "custom_hub",
        "z2m_tp_l1",
        suggested_object_id="aqara_double_l1",
        device_id=z2m_three_part.id,
        original_name="l1",
    )

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    preview = await entry.runtime_data.async_preview()
    matched_ids = {item["entity_id"] for item in preview["items"]}
    assert z2m_switch.entity_id in matched_ids
