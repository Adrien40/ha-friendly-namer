"""Immutable data models for Friendly Namer."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from .const import (
    LANG_EN,
    STYLE_COMPACT_WITH_CODE,
    STYLE_HUMAN_ONLY,
)

if TYPE_CHECKING:
    from collections.abc import Mapping


@dataclass(frozen=True, slots=True)
class RegisterDefinition:
    """Definition of a hardware or protocol register naming template."""

    code: str
    descriptive_fr: str
    descriptive_en: str
    compact_fr: str
    compact_en: str
    include_code: bool = True

    def format_name(self, naming_style: str, language: str) -> str:
        """Render the friendly name for the requested style and language."""
        use_english = language == LANG_EN
        if naming_style == STYLE_COMPACT_WITH_CODE:
            base = self.compact_en if use_english else self.compact_fr
            return f"{base} ({self.code})" if self.include_code else base

        base = self.descriptive_en if use_english else self.descriptive_fr
        if naming_style == STYLE_HUMAN_ONLY or not self.include_code:
            return base
        return f"{base} ({self.code})"


@dataclass(frozen=True, slots=True)
class EntityBackupRecord:
    """Persistent snapshot of an entity's original registry attributes."""

    entity_id: str
    original_name: str | None
    original_disabled_by: str | None
    backed_up_at: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize the backup record to a JSON-compatible dictionary."""
        return {
            "entity_id": self.entity_id,
            "original_name": self.original_name,
            "original_disabled_by": self.original_disabled_by,
            "backed_up_at": self.backed_up_at,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> EntityBackupRecord:
        """Deserialize a backup record from stored JSON mapping data."""
        raw_name = data.get("original_name")
        raw_disabled = data.get("original_disabled_by")
        raw_backed_up_at = data.get("backed_up_at")
        return cls(
            entity_id=str(data["entity_id"]),
            original_name=str(raw_name) if raw_name is not None else None,
            original_disabled_by=str(raw_disabled) if raw_disabled is not None else None,
            backed_up_at=str(raw_backed_up_at) if raw_backed_up_at is not None else "",
        )


@dataclass(frozen=True, slots=True)
class EntityPreviewItem:
    """Computed preview proposal for a single entity registry entry."""

    entity_id: str
    device_id: str | None
    device_name: str | None
    profile: str
    current_name: str | None
    default_name: str | None
    proposed_name: str
    status: str
    has_backup: bool
    unused_register: bool
    currently_disabled: bool
    proposed_disable: bool

    def to_dict(self) -> dict[str, Any]:
        """Serialize the preview item to a JSON-compatible dictionary."""
        return {
            "entity_id": self.entity_id,
            "device_id": self.device_id,
            "device_name": self.device_name,
            "profile": self.profile,
            "current_name": self.current_name,
            "default_name": self.default_name,
            "proposed_name": self.proposed_name,
            "status": self.status,
            "has_backup": self.has_backup,
            "unused_register": self.unused_register,
            "currently_disabled": self.currently_disabled,
            "proposed_disable": self.proposed_disable,
        }
