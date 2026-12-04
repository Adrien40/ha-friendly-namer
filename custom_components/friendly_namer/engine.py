"""Core asynchronous naming engine and backup manager for Friendly Namer."""

from __future__ import annotations

import asyncio
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_CUSTOM_RULES,
    CONF_DISABLE_UNUSED,
    CONF_LANGUAGE,
    CONF_NAME_PREFIX,
    CONF_NAMING_STYLE,
    CONF_PROFILE,
    CONTRACT_UNKNOWN,
    DEFAULT_CUSTOM_RULES,
    DEFAULT_DISABLE_UNUSED,
    DEFAULT_LANGUAGE,
    DEFAULT_NAME_PREFIX,
    DEFAULT_NAMING_STYLE,
    DEFAULT_PROFILE,
    DOMAIN,
    ERROR_ENTITY_NOT_FOUND,
    ISSUE_ORPHANED_BACKUPS,
    STATUS_APPLIED,
    STATUS_CUSTOMIZED,
    STATUS_PENDING,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from .models import EntityBackupRecord, EntityPreviewItem
from .profiles import (
    ZLINKY_CONTRACT_PRIORITY,
    ZLINKY_THREE_PHASE_REGISTERS,
    CompiledCustomRule,
    EntityMatchProposal,
    classify_tic_contract,
    compile_custom_rules,
    extract_object_id,
    is_zlinky_entity,
    match_entity_proposal,
    resolve_zlinky_register_key,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant


class FriendlyNamerEngine:
    """Coordinate entity preview, batch renaming, backups, and restoration."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry[FriendlyNamerEngine]) -> None:
        """Initialize the engine for the active configuration entry."""
        self._hass = hass
        self._entry = entry
        self._lock = asyncio.Lock()
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._backups: dict[str, EntityBackupRecord] = {}

    @property
    def config(self) -> dict[str, Any]:
        """Return effective configuration with options merged over initial data."""
        return {**self._entry.data, **self._entry.options}

    @property
    def active_profile(self) -> str:
        """Return the configured active profile identifier."""
        return str(self.config.get(CONF_PROFILE, DEFAULT_PROFILE))

    @property
    def naming_style(self) -> str:
        """Return the configured naming style."""
        return str(self.config.get(CONF_NAMING_STYLE, DEFAULT_NAMING_STYLE))

    @property
    def language(self) -> str:
        """Return the configured naming language."""
        return str(self.config.get(CONF_LANGUAGE, DEFAULT_LANGUAGE))

    @property
    def name_prefix(self) -> str:
        """Return the optional configured friendly-name prefix."""
        return str(self.config.get(CONF_NAME_PREFIX, DEFAULT_NAME_PREFIX))

    @property
    def disable_unused(self) -> bool:
        """Return whether unused registers should be marked for disabling."""
        return bool(self.config.get(CONF_DISABLE_UNUSED, DEFAULT_DISABLE_UNUSED))

    @property
    def custom_rules_raw(self) -> str:
        """Return raw newline-delimited custom regex rules."""
        return str(self.config.get(CONF_CUSTOM_RULES, DEFAULT_CUSTOM_RULES))

    @property
    def compiled_custom_rules(self) -> tuple[CompiledCustomRule, ...]:
        """Return validated compiled custom regex rules."""
        return compile_custom_rules(self.custom_rules_raw)

    @property
    def backup_count(self) -> int:
        """Return the number of stored entity backup records."""
        return len(self._backups)

    @property
    def backups(self) -> Mapping[str, EntityBackupRecord]:
        """Expose a read-only view of stored backup records."""
        return MappingProxyType(self._backups)

    async def async_load(self) -> None:
        """Load persistent backups from Home Assistant storage."""
        async with self._lock:
            stored = await self._store.async_load()
            self._backups.clear()
            if stored is not None:
                for entity_id, record_data in stored.get("backups", {}).items():
                    payload = {"entity_id": entity_id, **record_data}
                    record = EntityBackupRecord.from_dict(payload)
                    self._backups[record.entity_id] = record
            self._sync_orphaned_backups_issue()

    async def _async_save_backups(self) -> None:
        """Persist current backup records to versioned storage."""
        serialized = {
            entity_id: record.to_dict() for entity_id, record in sorted(self._backups.items())
        }
        await self._store.async_save({"backups": serialized})

    def _find_orphaned_backup_ids(self, entity_reg: er.EntityRegistry) -> list[str]:
        """Return sorted entity IDs present in backups but absent from the registry."""
        return sorted(
            entity_id for entity_id in self._backups if entity_reg.async_get(entity_id) is None
        )

    def _sync_orphaned_backups_issue(self) -> list[str]:
        """Create or clear the orphaned backup Repair issue as needed."""
        entity_reg = er.async_get(self._hass)
        orphaned = self._find_orphaned_backup_ids(entity_reg)
        if orphaned:
            ir.async_create_issue(
                self._hass,
                DOMAIN,
                ISSUE_ORPHANED_BACKUPS,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=ISSUE_ORPHANED_BACKUPS,
                translation_placeholders={
                    "count": str(len(orphaned)),
                    "entities": ", ".join(orphaned),
                },
            )
        else:
            ir.async_delete_issue(self._hass, DOMAIN, ISSUE_ORPHANED_BACKUPS)
        return orphaned

    def _compute_zlinky_device_context(
        self,
        entity_reg: er.EntityRegistry,
        device_reg: dr.DeviceRegistry,
    ) -> dict[str, tuple[str, bool]]:
        """Detect Enedis TIC contract and three-phase topology per ZLinky group."""
        grouped_contract_states: dict[str, list[tuple[int, str]]] = {}
        grouped_three_phase: dict[str, bool] = {}

        for entry in entity_reg.entities.values():
            raw_device = device_reg.async_get(entry.device_id) if entry.device_id else None
            device = raw_device if isinstance(raw_device, dr.DeviceEntry) else None
            if not is_zlinky_entity(entry, device):
                continue

            group_key = entry.device_id or "__standalone__"
            grouped_contract_states.setdefault(group_key, [])
            grouped_three_phase.setdefault(group_key, False)

            object_id = extract_object_id(entry.entity_id)
            canonical_key = resolve_zlinky_register_key(object_id, entry.original_name)
            state_obj = self._hass.states.get(entry.entity_id)

            if canonical_key in ZLINKY_CONTRACT_PRIORITY and state_obj is not None:
                priority = ZLINKY_CONTRACT_PRIORITY.index(canonical_key)
                grouped_contract_states[group_key].append((priority, state_obj.state))

            if (
                canonical_key in ZLINKY_THREE_PHASE_REGISTERS
                and entry.disabled_by is None
                and state_obj is not None
                and _has_positive_numeric_state(state_obj.state)
            ):
                grouped_three_phase[group_key] = True

        return {
            group_key: (
                classify_tic_contract([raw for _, raw in sorted(prioritized_states)]),
                grouped_three_phase[group_key],
            )
            for group_key, prioritized_states in grouped_contract_states.items()
        }

    def _collect_proposals(
        self,
        *,
        profile: str,
        name_prefix: str,
        disable_unused: bool,
    ) -> tuple[list[EntityPreviewItem], dict[str, EntityMatchProposal]]:
        """Build preview items and raw match proposals across the entity registry."""
        entity_reg = er.async_get(self._hass)
        device_reg = dr.async_get(self._hass)
        zlinky_context = self._compute_zlinky_device_context(entity_reg, device_reg)
        custom_rules = self.compiled_custom_rules
        naming_style = self.naming_style
        language = self.language

        items: list[EntityPreviewItem] = []
        proposals: dict[str, EntityMatchProposal] = {}

        sorted_entries = sorted(
            entity_reg.entities.values(),
            key=lambda candidate: candidate.entity_id,
        )
        for entry in sorted_entries:
            raw_device = device_reg.async_get(entry.device_id) if entry.device_id else None
            device = raw_device if isinstance(raw_device, dr.DeviceEntry) else None
            group_key = entry.device_id or "__standalone__"
            tic_contract, is_three_phase = zlinky_context.get(
                group_key,
                (CONTRACT_UNKNOWN, False),
            )
            backup = self._backups.get(entry.entity_id)
            state_obj = self._hass.states.get(entry.entity_id)
            proposal = match_entity_proposal(
                entry,
                device,
                profile=profile,
                naming_style=naming_style,
                language=language,
                name_prefix=name_prefix,
                tic_contract=tic_contract,
                is_three_phase=is_three_phase,
                entity_state=state_obj.state if state_obj is not None else None,
                original_name=(
                    backup.original_name or entry.original_name
                    if backup is not None
                    else entry.name or entry.original_name
                ),
                custom_rules=custom_rules,
            )
            if proposal is None:
                continue

            proposals[entry.entity_id] = proposal
            has_backup = backup is not None
            currently_disabled = entry.disabled_by is not None
            proposed_disable = (
                disable_unused and proposal.unused_register and not currently_disabled
            )
            effective_name = entry.name if entry.name is not None else entry.original_name

            if effective_name == proposal.proposed_name and not proposed_disable:
                status = STATUS_APPLIED
            elif (
                backup is not None
                and entry.name is not None
                and entry.name != backup.original_name
                and not proposed_disable
            ):
                status = STATUS_CUSTOMIZED
            else:
                status = STATUS_PENDING

            device_name = (device.name_by_user or device.name) if device is not None else None
            items.append(
                EntityPreviewItem(
                    entity_id=entry.entity_id,
                    device_id=entry.device_id,
                    device_name=device_name,
                    profile=proposal.profile,
                    current_name=entry.name,
                    default_name=entry.original_name,
                    proposed_name=proposal.proposed_name,
                    status=status,
                    has_backup=has_backup,
                    unused_register=proposal.unused_register,
                    currently_disabled=currently_disabled,
                    proposed_disable=proposed_disable,
                )
            )

        return items, proposals

    async def async_preview(
        self,
        *,
        profile: str | None = None,
        name_prefix: str | None = None,
        disable_unused: bool | None = None,
    ) -> dict[str, Any]:
        """Generate a structured preview of proposed friendly-name changes."""
        async with self._lock:
            effective_profile = profile if profile is not None else self.active_profile
            effective_prefix = name_prefix if name_prefix is not None else self.name_prefix
            effective_disable = (
                disable_unused if disable_unused is not None else self.disable_unused
            )
            orphaned = self._sync_orphaned_backups_issue()
            items, _ = self._collect_proposals(
                profile=effective_profile,
                name_prefix=effective_prefix,
                disable_unused=effective_disable,
            )
            serialized_items = [item.to_dict() for item in items]
            pending_count = sum(1 for item in items if item.status == STATUS_PENDING)
            applied_count = sum(1 for item in items if item.status == STATUS_APPLIED)
            customized_count = sum(1 for item in items if item.status == STATUS_CUSTOMIZED)

            return {
                "items": serialized_items,
                "total_count": len(serialized_items),
                "pending_count": pending_count,
                "applied_count": applied_count,
                "customized_count": customized_count,
                "backup_count": len(self._backups),
                "orphaned_backups": orphaned,
                "config": {
                    CONF_PROFILE: effective_profile,
                    CONF_NAMING_STYLE: self.naming_style,
                    CONF_LANGUAGE: self.language,
                    CONF_NAME_PREFIX: effective_prefix,
                    CONF_DISABLE_UNUSED: effective_disable,
                },
            }

    def _validate_and_clean_overrides(
        self,
        entity_reg: er.EntityRegistry,
        overrides: Mapping[str, str] | None,
    ) -> dict[str, str]:
        """Validate override target IDs and return non-empty stripped overrides."""
        cleaned: dict[str, str] = {}
        if overrides is None:
            return cleaned
        for override_entity_id, override_name in overrides.items():
            if entity_reg.async_get(override_entity_id) is None:
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key=ERROR_ENTITY_NOT_FOUND,
                    translation_placeholders={"entity_id": override_entity_id},
                )
            stripped_override = override_name.strip()
            if stripped_override:
                cleaned[override_entity_id] = stripped_override
        return cleaned

    def _validate_requested_entities(
        self,
        entity_reg: er.EntityRegistry,
        entity_ids: Sequence[str] | None,
    ) -> None:
        """Ensure every explicitly requested entity_id exists in the registry."""
        if entity_ids is None:
            return
        for requested_id in entity_ids:
            if entity_reg.async_get(requested_id) is None:
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key=ERROR_ENTITY_NOT_FOUND,
                    translation_placeholders={"entity_id": requested_id},
                )

    def _apply_single_entity(
        self,
        entity_reg: er.EntityRegistry,
        target_id: str,
        desired_name: str,
        proposal: EntityMatchProposal | None,
        *,
        effective_disable: bool,
    ) -> tuple[bool, bool, bool]:
        """Apply rename and optional disable to one entity."""
        entry = entity_reg.entities[target_id]
        should_disable = (
            effective_disable
            and proposal is not None
            and proposal.unused_register
            and entry.disabled_by is None
        )
        if entry.name == desired_name and not should_disable:
            return False, False, False

        backed_up = False
        if target_id not in self._backups:
            self._backups[target_id] = EntityBackupRecord(
                entity_id=target_id,
                original_name=entry.name,
                original_disabled_by=(
                    entry.disabled_by.value if entry.disabled_by is not None else None
                ),
                backed_up_at=dt_util.utcnow().isoformat(),
            )
            backed_up = True

        if should_disable:
            entity_reg.async_update_entity(
                target_id,
                name=desired_name,
                disabled_by=er.RegistryEntryDisabler.USER,
            )
            return True, True, backed_up

        entity_reg.async_update_entity(target_id, name=desired_name)
        return True, False, backed_up

    async def async_apply(
        self,
        *,
        entity_ids: Sequence[str] | None = None,
        overrides: Mapping[str, str] | None = None,
        profile: str | None = None,
        name_prefix: str | None = None,
        disable_unused: bool | None = None,
    ) -> dict[str, Any]:
        """Apply friendly-name proposals and optional manual overrides."""
        async with self._lock:
            entity_reg = er.async_get(self._hass)
            cleaned_overrides = self._validate_and_clean_overrides(entity_reg, overrides)
            self._validate_requested_entities(entity_reg, entity_ids)

            effective_profile = profile if profile is not None else self.active_profile
            effective_prefix = name_prefix if name_prefix is not None else self.name_prefix
            effective_disable = (
                disable_unused if disable_unused is not None else self.disable_unused
            )
            _, proposals = self._collect_proposals(
                profile=effective_profile,
                name_prefix=effective_prefix,
                disable_unused=effective_disable,
            )

            target_ids = (
                list(dict.fromkeys(entity_ids))
                if entity_ids is not None
                else list(dict.fromkeys([*proposals.keys(), *cleaned_overrides.keys()]))
            )

            updated_ids: list[str] = []
            disabled_ids: list[str] = []
            backups_dirty = False

            try:
                for target_id in target_ids:
                    proposal = proposals.get(target_id)
                    desired_name = cleaned_overrides.get(target_id) or (
                        proposal.proposed_name if proposal is not None else None
                    )
                    if desired_name is None:
                        continue

                    updated, disabled, backed_up = self._apply_single_entity(
                        entity_reg,
                        target_id,
                        desired_name,
                        proposal,
                        effective_disable=effective_disable,
                    )
                    if updated:
                        updated_ids.append(target_id)
                    if disabled:
                        disabled_ids.append(target_id)
                    backups_dirty = backups_dirty or backed_up
            finally:
                if backups_dirty:
                    await self._async_save_backups()
                self._sync_orphaned_backups_issue()

            return {
                "updated": updated_ids,
                "disabled": disabled_ids,
                "backup_count": len(self._backups),
            }

    async def async_restore(
        self,
        *,
        entity_ids: Sequence[str] | None = None,
    ) -> dict[str, Any]:
        """Restore backed-up entities to their exact original registry state."""
        async with self._lock:
            entity_reg = er.async_get(self._hass)

            if entity_ids is not None:
                deduped = list(dict.fromkeys(entity_ids))
                for requested_id in deduped:
                    if (
                        entity_reg.async_get(requested_id) is None
                        and requested_id not in self._backups
                    ):
                        raise HomeAssistantError(
                            translation_domain=DOMAIN,
                            translation_key=ERROR_ENTITY_NOT_FOUND,
                            translation_placeholders={"entity_id": requested_id},
                        )
                target_ids = [eid for eid in deduped if eid in self._backups]
            else:
                target_ids = list(self._backups.keys())

            restored_ids: list[str] = []
            orphaned_ids: list[str] = []
            backups_dirty = False

            for target_id in target_ids:
                record = self._backups[target_id]
                entry = entity_reg.async_get(target_id)
                if entry is None:
                    orphaned_ids.append(target_id)
                    continue

                restored_disabler = (
                    er.RegistryEntryDisabler(record.original_disabled_by)
                    if record.original_disabled_by is not None
                    else None
                )
                entity_reg.async_update_entity(
                    target_id,
                    name=record.original_name,
                    disabled_by=restored_disabler,
                )
                del self._backups[target_id]
                backups_dirty = True
                restored_ids.append(target_id)

            if backups_dirty:
                await self._async_save_backups()
            self._sync_orphaned_backups_issue()

            return {
                "restored": restored_ids,
                "orphaned": orphaned_ids,
                "backup_count": len(self._backups),
            }


def _has_positive_numeric_state(raw_state: str) -> bool:
    """Return True when a state string parses as a strictly positive number."""
    try:
        return float(raw_state) > 0
    except ValueError:
        return False
