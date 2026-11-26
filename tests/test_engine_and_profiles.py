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
    is_zigbee_multichannel_entity,
    is_zlinky_entity,
    match_entity_proposal,
    match_register_suffix,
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

    # Static and {device} prefix handling
    assert apply_name_prefix("Tarif en cours", "", None) == "Tarif en cours"
    assert apply_name_prefix("Tarif en cours", "ZLinky TIC", None) == "ZLinky TIC Tarif en cours"
    assert apply_name_prefix("Tarif en cours", "{device} -", None) == "Tarif en cours"

    assert classify_tic_contract(["unknown", "unavailable", "", "BASE"]) == CONTRACT_BASE
    assert classify_tic_contract(["HPHC"]) == CONTRACT_HPHC
    assert classify_tic_contract(["Heures Creuses"]) == CONTRACT_HPHC
    assert classify_tic_contract(["BBRHCJB / TEMPO"]) == CONTRACT_TEMPO
    assert classify_tic_contract(["unrecognized_tariff"]) == CONTRACT_UNKNOWN

    rules = compile_custom_rules(
        "\n# Comment line\n^sensor\\.shelly_(\\w+)$ => Shelly \\1\ntemp_(\\d+) => Sonde \\1\n"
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
    zl_unknown = entity_reg.async_get_or_create(
        "sensor",
        "mqtt",
        "zl_lqi",
        suggested_object_id="compteur_linkquality",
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

    # Base contract single-phase vs three-phase unused detection
    prop_base_1p = match_entity_proposal(
        easf02,
        zlinky_dev,
        profile=PROFILE_LIXEE_ZLINKY_TIC,
        naming_style=STYLE_HUMAN_ONLY,
        language=LANG_FR,
        tic_contract=CONTRACT_BASE,
        is_three_phase=False,
    )
    assert prop_base_1p is not None
    assert prop_base_1p.unused_register is True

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
        "^sensor\\.shelly_em_power$ => Shelly Puissance\n"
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
