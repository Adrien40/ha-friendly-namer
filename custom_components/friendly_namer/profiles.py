"""Device and register matching profiles for Friendly Namer."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

from .const import (
    CONTRACT_BASE,
    CONTRACT_HPHC,
    CONTRACT_TEMPO,
    CONTRACT_UNKNOWN,
    ORDERED_SPECIFIC_PROFILES,
    PROFILE_ALL,
    PROFILE_CUSTOM_RULES,
    PROFILE_LIXEE_ZLINKY_TIC,
    PROFILE_SOLAREDGE_MODBUS,
    PROFILE_ZIGBEE2MQTT_GENERIC,
)
from .models import RegisterDefinition

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from homeassistant.helpers.device_registry import DeviceEntry
    from homeassistant.helpers.entity_registry import RegistryEntry

RULE_SEPARATOR: Final = "=>"
RULE_ID_PREFIX: Final = "id:"
BACKREF_NUM_RE: Final = re.compile(r"(?<!\\)\\([1-9]\d*)")
BACKREF_NAMED_RE: Final = re.compile(r"(?<!\\)\\g<([^>]+)>")
DEVICE_TOKEN_RE: Final = re.compile(r"\{device\}", re.IGNORECASE)
TRAILING_EMPTY_SEP_RE: Final = re.compile(r"^[\s\-—:|/]+|[\s\-—:|/]+$")
REGISTER_TOKEN_RE: Final = re.compile(r"[^a-z0-9]+")
TEMPO_TOKENS: Final[tuple[str, ...]] = ("tempo", "bbr", "bleu", "blanc", "rouge")
TEMPO_PERIOD_RE: Final = re.compile(r"h[cp]j[bwr]")


class CustomRuleValidationError(ValueError):
    """Raised when a custom regular expression rule is malformed."""

    def __init__(self, line_number: int, message: str) -> None:
        """Initialize the validation error with line metadata."""
        super().__init__(f"Line {line_number}: {message}")
        self.line_number = line_number


@dataclass(frozen=True, slots=True)
class CompiledCustomRule:
    """Validated regular expression rule for custom entity naming."""

    pattern: re.Pattern[str]
    replacement: str
    matches_full_entity_id: bool


@dataclass(frozen=True, slots=True)
class EntityMatchProposal:
    """Result returned when a profile matches an entity."""

    profile: str
    proposed_name: str
    unused_register: bool = False


# ---------------------------------------------------------------------------
# LiXee ZLinky_TIC canonical register definitions (natural human labels, FR & EN)
# ---------------------------------------------------------------------------

ZLINKY_REGISTERS: Final[dict[str, RegisterDefinition]] = {
    # Energy registers
    "east": RegisterDefinition(
        code="EAST",
        descriptive_fr="Énergie soutirée totale",
        descriptive_en="Total imported energy",
        compact_fr="Soutirage total",
        compact_en="Total import",
    ),
    "eait": RegisterDefinition(
        code="EAIT",
        descriptive_fr="Énergie injectée totale",
        descriptive_en="Total exported energy",
        compact_fr="Injection totale",
        compact_en="Total export",
    ),
    "easf01": RegisterDefinition(
        code="EASF01",
        descriptive_fr="Index tarifaire 01",
        descriptive_en="Tariff index 01",
        compact_fr="Index 01",
        compact_en="Index 01",
    ),
    "easf02": RegisterDefinition(
        code="EASF02",
        descriptive_fr="Index tarifaire 02",
        descriptive_en="Tariff index 02",
        compact_fr="Index 02",
        compact_en="Index 02",
    ),
    "easf03": RegisterDefinition(
        code="EASF03",
        descriptive_fr="Index tarifaire 03",
        descriptive_en="Tariff index 03",
        compact_fr="Index 03",
        compact_en="Index 03",
    ),
    "easf04": RegisterDefinition(
        code="EASF04",
        descriptive_fr="Index tarifaire 04",
        descriptive_en="Tariff index 04",
        compact_fr="Index 04",
        compact_en="Index 04",
    ),
    "easf05": RegisterDefinition(
        code="EASF05",
        descriptive_fr="Index tarifaire 05",
        descriptive_en="Tariff index 05",
        compact_fr="Index 05",
        compact_en="Index 05",
    ),
    "easf06": RegisterDefinition(
        code="EASF06",
        descriptive_fr="Index tarifaire 06",
        descriptive_en="Tariff index 06",
        compact_fr="Index 06",
        compact_en="Index 06",
    ),
    "easf07": RegisterDefinition(
        code="EASF07",
        descriptive_fr="Index tarifaire 07",
        descriptive_en="Tariff index 07",
        compact_fr="Index 07",
        compact_en="Index 07",
    ),
    "easf08": RegisterDefinition(
        code="EASF08",
        descriptive_fr="Index tarifaire 08",
        descriptive_en="Tariff index 08",
        compact_fr="Index 08",
        compact_en="Index 08",
    ),
    "easf09": RegisterDefinition(
        code="EASF09",
        descriptive_fr="Index tarifaire 09",
        descriptive_en="Tariff index 09",
        compact_fr="Index 09",
        compact_en="Index 09",
    ),
    "easf10": RegisterDefinition(
        code="EASF10",
        descriptive_fr="Index tarifaire 10",
        descriptive_en="Tariff index 10",
        compact_fr="Index 10",
        compact_en="Index 10",
    ),
    "easd01": RegisterDefinition(
        code="EASD01",
        descriptive_fr="Index distributeur 01",
        descriptive_en="Distributor index 01",
        compact_fr="Distributeur 01",
        compact_en="Distributor 01",
    ),
    "easd02": RegisterDefinition(
        code="EASD02",
        descriptive_fr="Index distributeur 02",
        descriptive_en="Distributor index 02",
        compact_fr="Distributeur 02",
        compact_en="Distributor 02",
    ),
    "easd03": RegisterDefinition(
        code="EASD03",
        descriptive_fr="Index distributeur 03",
        descriptive_en="Distributor index 03",
        compact_fr="Distributeur 03",
        compact_en="Distributor 03",
    ),
    "easd04": RegisterDefinition(
        code="EASD04",
        descriptive_fr="Index distributeur 04",
        descriptive_en="Distributor index 04",
        compact_fr="Distributeur 04",
        compact_en="Distributor 04",
    ),
    "base": RegisterDefinition(
        code="BASE",
        descriptive_fr="Index Base",
        descriptive_en="Base index",
        compact_fr="Index Base",
        compact_en="Base index",
    ),
    "hchc": RegisterDefinition(
        code="HCHC",
        descriptive_fr="Index Heures Creuses",
        descriptive_en="Off-Peak index",
        compact_fr="Heures Creuses",
        compact_en="Off-Peak",
    ),
    "hchp": RegisterDefinition(
        code="HCHP",
        descriptive_fr="Index Heures Pleines",
        descriptive_en="Peak index",
        compact_fr="Heures Pleines",
        compact_en="Peak",
    ),
    "bbrhcjb": RegisterDefinition(
        code="BBRHCJB",
        descriptive_fr="Index Tempo HC Bleu",
        descriptive_en="Tempo Blue Off-Peak index",
        compact_fr="Tempo HC Bleu",
        compact_en="Tempo Blue Off-Peak",
    ),
    "bbrhpjb": RegisterDefinition(
        code="BBRHPJB",
        descriptive_fr="Index Tempo HP Bleu",
        descriptive_en="Tempo Blue Peak index",
        compact_fr="Tempo HP Bleu",
        compact_en="Tempo Blue Peak",
    ),
    "bbrhcjw": RegisterDefinition(
        code="BBRHCJW",
        descriptive_fr="Index Tempo HC Blanc",
        descriptive_en="Tempo White Off-Peak index",
        compact_fr="Tempo HC Blanc",
        compact_en="Tempo White Off-Peak",
    ),
    "bbrhpjw": RegisterDefinition(
        code="BBRHPJW",
        descriptive_fr="Index Tempo HP Blanc",
        descriptive_en="Tempo White Peak index",
        compact_fr="Tempo HP Blanc",
        compact_en="Tempo White Peak",
    ),
    "bbrhcjr": RegisterDefinition(
        code="BBRHCJR",
        descriptive_fr="Index Tempo HC Rouge",
        descriptive_en="Tempo Red Off-Peak index",
        compact_fr="Tempo HC Rouge",
        compact_en="Tempo Red Off-Peak",
    ),
    "bbrhpjr": RegisterDefinition(
        code="BBRHPJR",
        descriptive_fr="Index Tempo HP Rouge",
        descriptive_en="Tempo Red Peak index",
        compact_fr="Tempo HP Rouge",
        compact_en="Tempo Red Peak",
    ),
    # Power registers
    "sinsts": RegisterDefinition(
        code="SINSTS",
        descriptive_fr="Puissance soutirée",
        descriptive_en="Imported power",
        compact_fr="Puissance soutirée",
        compact_en="Imported power",
    ),
    "sinsts1": RegisterDefinition(
        code="SINSTS1",
        descriptive_fr="Puissance soutirée phase 1",
        descriptive_en="Imported power phase 1",
        compact_fr="Puissance P1",
        compact_en="Imported power P1",
    ),
    "sinsts2": RegisterDefinition(
        code="SINSTS2",
        descriptive_fr="Puissance soutirée phase 2",
        descriptive_en="Imported power phase 2",
        compact_fr="Puissance P2",
        compact_en="Imported power P2",
    ),
    "sinsts3": RegisterDefinition(
        code="SINSTS3",
        descriptive_fr="Puissance soutirée phase 3",
        descriptive_en="Imported power phase 3",
        compact_fr="Puissance P3",
        compact_en="Imported power P3",
    ),
    "sinsti": RegisterDefinition(
        code="SINSTI",
        descriptive_fr="Puissance injectée",
        descriptive_en="Exported power",
        compact_fr="Puissance injectée",
        compact_en="Exported power",
    ),
    "smaxsn": RegisterDefinition(
        code="SMAXSN",
        descriptive_fr="Puissance max du jour",
        descriptive_en="Daily max imported power",
        compact_fr="Max soutiré jour",
        compact_en="Daily peak import",
    ),
    "smaxsn2": RegisterDefinition(
        code="SMAXSN2",
        descriptive_fr="Puissance max du jour phase 2",
        descriptive_en="Daily max imported power phase 2",
        compact_fr="Max soutiré jour P2",
        compact_en="Daily peak import P2",
    ),
    "smaxsn3": RegisterDefinition(
        code="SMAXSN3",
        descriptive_fr="Puissance max du jour phase 3",
        descriptive_en="Daily max imported power phase 3",
        compact_fr="Max soutiré jour P3",
        compact_en="Daily peak import P3",
    ),
    "smaxsn_1": RegisterDefinition(
        code="SMAXSN-1",
        descriptive_fr="Puissance max de la veille",
        descriptive_en="Yesterday max imported power",
        compact_fr="Max soutiré veille",
        compact_en="Prev. peak import",
    ),
    "smaxin": RegisterDefinition(
        code="SMAXIN",
        descriptive_fr="Puissance injectée max du jour",
        descriptive_en="Daily max exported power",
        compact_fr="Max injecté jour",
        compact_en="Daily peak export",
    ),
    "smaxin_1": RegisterDefinition(
        code="SMAXIN-1",
        descriptive_fr="Puissance injectée max de la veille",
        descriptive_en="Yesterday max exported power",
        compact_fr="Max injecté veille",
        compact_en="Prev. peak export",
    ),
    "ccasn": RegisterDefinition(
        code="CCASN",
        descriptive_fr="Courbe de charge soutirée - Puissance",
        descriptive_en="Imported load curve - Power",
        compact_fr="Courbe soutirée - Puissance",
        compact_en="Load curve import - Power",
    ),
    "ccasn_1": RegisterDefinition(
        code="CCASN-1",
        descriptive_fr="Courbe de charge soutirée précédente - Puissance",
        descriptive_en="Previous imported load curve - Power",
        compact_fr="Courbe soutirée N-1 - Puissance",
        compact_en="Load curve import N-1 - Power",
    ),
    "ccain": RegisterDefinition(
        code="CCAIN",
        descriptive_fr="Courbe de charge injectée - Puissance",
        descriptive_en="Exported load curve - Power",
        compact_fr="Courbe injectée - Puissance",
        compact_en="Load curve export - Power",
    ),
    "ccain_1": RegisterDefinition(
        code="CCAIN-1",
        descriptive_fr="Courbe de charge injectée précédente - Puissance",
        descriptive_en="Previous exported load curve - Power",
        compact_fr="Courbe injectée N-1 - Puissance",
        compact_en="Load curve export N-1 - Power",
    ),
    "papp": RegisterDefinition(
        code="PAPP",
        descriptive_fr="Puissance apparente",
        descriptive_en="Apparent power",
        compact_fr="Puissance apparente",
        compact_en="Apparent power",
    ),
    # Electrical registers (3-phase defaults; 1-phase uses ZLINKY_SINGLE_PHASE_OVERRIDES)
    "urms1": RegisterDefinition(
        code="URMS1",
        descriptive_fr="Tension phase 1",
        descriptive_en="Voltage phase 1",
        compact_fr="Tension P1",
        compact_en="Voltage P1",
    ),
    "urms2": RegisterDefinition(
        code="URMS2",
        descriptive_fr="Tension phase 2",
        descriptive_en="Voltage phase 2",
        compact_fr="Tension P2",
        compact_en="Voltage P2",
    ),
    "urms3": RegisterDefinition(
        code="URMS3",
        descriptive_fr="Tension phase 3",
        descriptive_en="Voltage phase 3",
        compact_fr="Tension P3",
        compact_en="Voltage P3",
    ),
    "irms1": RegisterDefinition(
        code="IRMS1",
        descriptive_fr="Courant phase 1",
        descriptive_en="Current phase 1",
        compact_fr="Courant P1",
        compact_en="Current P1",
    ),
    "irms2": RegisterDefinition(
        code="IRMS2",
        descriptive_fr="Courant phase 2",
        descriptive_en="Current phase 2",
        compact_fr="Courant P2",
        compact_en="Current P2",
    ),
    "irms3": RegisterDefinition(
        code="IRMS3",
        descriptive_fr="Courant phase 3",
        descriptive_en="Current phase 3",
        compact_fr="Courant P3",
        compact_en="Current P3",
    ),
    "umoy1": RegisterDefinition(
        code="UMOY1",
        descriptive_fr="Tension moyenne phase 1",
        descriptive_en="Average voltage phase 1",
        compact_fr="Tension moy. P1",
        compact_en="Avg voltage P1",
    ),
    "umoy2": RegisterDefinition(
        code="UMOY2",
        descriptive_fr="Tension moyenne phase 2",
        descriptive_en="Average voltage phase 2",
        compact_fr="Tension moy. P2",
        compact_en="Avg voltage P2",
    ),
    "umoy3": RegisterDefinition(
        code="UMOY3",
        descriptive_fr="Tension moyenne phase 3",
        descriptive_en="Average voltage phase 3",
        compact_fr="Tension moy. P3",
        compact_en="Avg voltage P3",
    ),
    "iinst": RegisterDefinition(
        code="IINST",
        descriptive_fr="Courant instantané",
        descriptive_en="Instantaneous current",
        compact_fr="Courant inst.",
        compact_en="Inst. current",
    ),
    "imax": RegisterDefinition(
        code="IMAX",
        descriptive_fr="Courant max",
        descriptive_en="Max current",
        compact_fr="Courant max",
        compact_en="Max current",
    ),
    # Contract and tariff registers
    "pref": RegisterDefinition(
        code="PREF",
        descriptive_fr="Puissance souscrite",
        descriptive_en="Subscribed power",
        compact_fr="Puissance souscrite",
        compact_en="Subscribed power",
    ),
    "pcoup": RegisterDefinition(
        code="PCOUP",
        descriptive_fr="Puissance de coupure",
        descriptive_en="Cut-off power",
        compact_fr="Puissance coupure",
        compact_en="Cut-off power",
    ),
    "ngtf": RegisterDefinition(
        code="NGTF",
        descriptive_fr="Option tarifaire",
        descriptive_en="Tariff option",
        compact_fr="Option tarifaire",
        compact_en="Tariff option",
    ),
    "ltarf": RegisterDefinition(
        code="LTARF",
        descriptive_fr="Tarif en cours",
        descriptive_en="Current tariff",
        compact_fr="Tarif en cours",
        compact_en="Current tariff",
    ),
    "ntarf": RegisterDefinition(
        code="NTARF",
        descriptive_fr="Numéro de tarif",
        descriptive_en="Tariff number",
        compact_fr="N° tarif",
        compact_en="Tariff #",
    ),
    "optarif": RegisterDefinition(
        code="OPTARIF",
        descriptive_fr="Option tarifaire",
        descriptive_en="Tariff option",
        compact_fr="Option tarifaire",
        compact_en="Tariff option",
    ),
    "ptec": RegisterDefinition(
        code="PTEC",
        descriptive_fr="Période tarifaire",
        descriptive_en="Current tariff period",
        compact_fr="Période en cours",
        compact_en="Current period",
    ),
    # Diagnostic, reactive, and radio signal registers
    "adsc": RegisterDefinition(
        code="ADSC",
        descriptive_fr="Numéro de série",
        descriptive_en="Serial number",
        compact_fr="N° série",
        compact_en="Serial #",
    ),
    "prm": RegisterDefinition(
        code="PRM",
        descriptive_fr="Numéro PRM",
        descriptive_en="PRM number",
        compact_fr="PRM",
        compact_en="PRM",
    ),
    "vtic": RegisterDefinition(
        code="VTIC",
        descriptive_fr="Version TIC",
        descriptive_en="TIC version",
        compact_fr="Version TIC",
        compact_en="TIC version",
    ),
    "date": RegisterDefinition(
        code="DATE",
        descriptive_fr="Date du compteur",
        descriptive_en="Meter date",
        compact_fr="Date compteur",
        compact_en="Meter date",
    ),
    "msg1": RegisterDefinition(
        code="MSG1",
        descriptive_fr="Message 1",
        descriptive_en="Message 1",
        compact_fr="Message 1",
        compact_en="Message 1",
    ),
    "msg2": RegisterDefinition(
        code="MSG2",
        descriptive_fr="Message 2",
        descriptive_en="Message 2",
        compact_fr="Message 2",
        compact_en="Message 2",
    ),
    "relais": RegisterDefinition(
        code="RELAIS",
        descriptive_fr="État des relais",
        descriptive_en="Relays state",
        compact_fr="Relais",
        compact_en="Relays",
    ),
    "stge": RegisterDefinition(
        code="STGE",
        descriptive_fr="Registre d'état",
        descriptive_en="Status register",
        compact_fr="État compteur",
        compact_en="Status",
    ),
    "erq1": RegisterDefinition(
        code="ERQ1",
        descriptive_fr="Énergie réactive Q1",
        descriptive_en="Reactive energy Q1",
        compact_fr="Réactif Q1",
        compact_en="Reactive Q1",
    ),
    "erq2": RegisterDefinition(
        code="ERQ2",
        descriptive_fr="Énergie réactive Q2",
        descriptive_en="Reactive energy Q2",
        compact_fr="Réactif Q2",
        compact_en="Reactive Q2",
    ),
    "erq3": RegisterDefinition(
        code="ERQ3",
        descriptive_fr="Énergie réactive Q3",
        descriptive_en="Reactive energy Q3",
        compact_fr="Réactif Q3",
        compact_en="Reactive Q3",
    ),
    "erq4": RegisterDefinition(
        code="ERQ4",
        descriptive_fr="Énergie réactive Q4",
        descriptive_en="Reactive energy Q4",
        compact_fr="Réactif Q4",
        compact_en="Reactive Q4",
    ),
    "linkquality": RegisterDefinition(
        code="LQI",
        descriptive_fr="Qualité du signal",
        descriptive_en="Signal quality",
        compact_fr="Signal",
        compact_en="Signal",
    ),
}

# Zigbee2MQTT internal MQTT property names -> canonical TIC register keys
ZLINKY_ALIASES: Final[dict[str, str]] = {
    "current_summ_delivered": "east",
    "current_summ_received": "eait",
    "current_tier1_summ_delivered": "easf01",
    "current_tier2_summ_delivered": "easf02",
    "current_tier3_summ_delivered": "easf03",
    "current_tier4_summ_delivered": "easf04",
    "current_tier5_summ_delivered": "easf05",
    "current_tier6_summ_delivered": "easf06",
    "current_tier7_summ_delivered": "easf07",
    "current_tier8_summ_delivered": "easf08",
    "current_tier9_summ_delivered": "easf09",
    "current_tier10_summ_delivered": "easf10",
    "active_energy_out_d01": "easd01",
    "active_energy_out_d02": "easd02",
    "active_energy_out_d03": "easd03",
    "active_energy_out_d04": "easd04",
    "apparent_power": "sinsts",
    "apparent_power_ph_b": "sinsts2",
    "apparent_power_ph_c": "sinsts3",
    "injected_v_a": "sinsti",
    "active_power_max": "smaxsn",
    "drawn_v_a_max_n": "smaxsn",
    "active_power_max_ph_b": "smaxsn2",
    "active_power_max_ph_c": "smaxsn3",
    "drawn_v_a_max_n1": "smaxsn_1",
    "injected_v_a_max_n": "smaxin",
    "injected_v_a_max_n1": "smaxin_1",
    "active_power": "ccasn",
    "active_power_ph_b": "ccasn_1",
    "injected_active_load_n": "ccain",
    "injected_active_load_n1": "ccain_1",
    "rms_voltage": "urms1",
    "rms_voltage_ph_b": "urms2",
    "rms_voltage_ph_c": "urms3",
    "rms_current": "irms1",
    "rms_current_ph_b": "irms2",
    "rms_current_ph_c": "irms3",
    "average_rms_voltage_meas_period": "umoy1",
    "average_rms_voltage_measure_period_ph_b": "umoy2",
    "average_rms_voltage_meas_period_ph_b": "umoy2",
    "average_rms_voltage_meas_period_ph_c": "umoy3",
    "average_rms_voltage_measure_period_ph_c": "umoy3",
    "rms_current_max": "imax",
    "available_power": "pref",
    "power_threshold": "pcoup",
    "current_tarif": "ngtf",
    "current_price": "ltarf",
    "current_index_tarif": "ntarf",
    "schedule_register_tier_delivered": "ptec",
    "meter_serial_number": "adsc",
    "site_id": "prm",
    "software_revision": "vtic",
    "current_date": "date",
    "message1": "msg1",
    "message2": "msg2",
    "status_register": "stge",
    "total_reactive_power": "erq1",
    "reactive_power": "erq2",
    "reactive_power_ph_b": "erq3",
    "reactive_power_ph_c": "erq4",
    "lqi": "linkquality",
}

# Cleaner labels without "phase 1" when the meter is single-phase
ZLINKY_SINGLE_PHASE_OVERRIDES: Final[dict[str, RegisterDefinition]] = {
    "urms1": RegisterDefinition(
        code="URMS1",
        descriptive_fr="Tension",
        descriptive_en="Voltage",
        compact_fr="Tension",
        compact_en="Voltage",
    ),
    "irms1": RegisterDefinition(
        code="IRMS1",
        descriptive_fr="Courant",
        descriptive_en="Current",
        compact_fr="Courant",
        compact_en="Current",
    ),
    "umoy1": RegisterDefinition(
        code="UMOY1",
        descriptive_fr="Tension moyenne",
        descriptive_en="Average voltage",
        compact_fr="Tension moy.",
        compact_en="Avg voltage",
    ),
}

ZLINKY_CONTRACT_OVERRIDES: Final[dict[str, dict[str, RegisterDefinition]]] = {
    CONTRACT_BASE: {
        "easf01": RegisterDefinition(
            code="EASF01",
            descriptive_fr="Index Base",
            descriptive_en="Base index",
            compact_fr="Index Base",
            compact_en="Base index",
        ),
    },
    CONTRACT_HPHC: {
        "easf01": RegisterDefinition(
            code="EASF01",
            descriptive_fr="Index Heures Creuses",
            descriptive_en="Off-Peak index",
            compact_fr="Heures Creuses",
            compact_en="Off-Peak",
        ),
        "easf02": RegisterDefinition(
            code="EASF02",
            descriptive_fr="Index Heures Pleines",
            descriptive_en="Peak index",
            compact_fr="Heures Pleines",
            compact_en="Peak",
        ),
    },
    CONTRACT_TEMPO: {
        "easf01": RegisterDefinition(
            code="EASF01",
            descriptive_fr="Index Tempo HC Bleu",
            descriptive_en="Tempo Blue Off-Peak index",
            compact_fr="Tempo HC Bleu",
            compact_en="Tempo Blue Off-Peak",
        ),
        "easf02": RegisterDefinition(
            code="EASF02",
            descriptive_fr="Index Tempo HP Bleu",
            descriptive_en="Tempo Blue Peak index",
            compact_fr="Tempo HP Bleu",
            compact_en="Tempo Blue Peak",
        ),
        "easf03": RegisterDefinition(
            code="EASF03",
            descriptive_fr="Index Tempo HC Blanc",
            descriptive_en="Tempo White Off-Peak index",
            compact_fr="Tempo HC Blanc",
            compact_en="Tempo White Off-Peak",
        ),
        "easf04": RegisterDefinition(
            code="EASF04",
            descriptive_fr="Index Tempo HP Blanc",
            descriptive_en="Tempo White Peak index",
            compact_fr="Tempo HP Blanc",
            compact_en="Tempo White Peak",
        ),
        "easf05": RegisterDefinition(
            code="EASF05",
            descriptive_fr="Index Tempo HC Rouge",
            descriptive_en="Tempo Red Off-Peak index",
            compact_fr="Tempo HC Rouge",
            compact_en="Tempo Red Off-Peak",
        ),
        "easf06": RegisterDefinition(
            code="EASF06",
            descriptive_fr="Index Tempo HP Rouge",
            descriptive_en="Tempo Red Peak index",
            compact_fr="Tempo HP Rouge",
            compact_en="Tempo Red Peak",
        ),
    },
}

# Contract-bearing registers, most reliable first (calendar name before current period label)
ZLINKY_CONTRACT_PRIORITY: Final[tuple[str, ...]] = ("ngtf", "optarif", "ltarf", "ptec")

ZLINKY_THREE_PHASE_REGISTERS: Final[frozenset[str]] = frozenset(
    {
        "urms2",
        "urms3",
        "irms2",
        "irms3",
        "sinsts2",
        "sinsts3",
        "smaxsn2",
        "smaxsn3",
        "umoy2",
        "umoy3",
    }
)

ZLINKY_NONZERO_PROTECTED_INDEXES: Final[frozenset[str]] = frozenset(
    {
        "easf02",
        "easf03",
        "easf04",
        "easf05",
        "easf06",
        "easf07",
        "easf08",
        "easf09",
        "easf10",
        "easd01",
        "easd02",
        "easd03",
        "easd04",
    }
)

ZLINKY_BASE_UNUSED_REGISTERS: Final[frozenset[str]] = ZLINKY_NONZERO_PROTECTED_INDEXES | frozenset(
    {"erq1", "erq2", "erq3", "erq4"}
)

# ---------------------------------------------------------------------------
# SolarEdge Modbus register definitions
# ---------------------------------------------------------------------------

SOLAREDGE_REGISTERS: Final[dict[str, RegisterDefinition]] = {
    "ac_energy": RegisterDefinition(
        code="AC_ENERGY",
        descriptive_fr="Énergie AC totale",
        descriptive_en="Total AC energy",
        compact_fr="Énergie AC",
        compact_en="AC energy",
    ),
    "ac_energy_kwh": RegisterDefinition(
        code="AC_ENERGY",
        descriptive_fr="Énergie AC totale",
        descriptive_en="Total AC energy",
        compact_fr="Énergie AC",
        compact_en="AC energy",
    ),
    "ac_power": RegisterDefinition(
        code="AC_POWER",
        descriptive_fr="Puissance AC",
        descriptive_en="AC power",
        compact_fr="Puissance AC",
        compact_en="AC power",
    ),
    "ac_current": RegisterDefinition(
        code="AC_CURRENT",
        descriptive_fr="Courant AC",
        descriptive_en="AC current",
        compact_fr="Courant AC",
        compact_en="AC current",
    ),
    "ac_current_a": RegisterDefinition(
        code="AC_CURRENT_A",
        descriptive_fr="Courant AC phase A",
        descriptive_en="AC current phase A",
        compact_fr="Courant AC ph. A",
        compact_en="AC current A",
    ),
    "ac_current_b": RegisterDefinition(
        code="AC_CURRENT_B",
        descriptive_fr="Courant AC phase B",
        descriptive_en="AC current phase B",
        compact_fr="Courant AC ph. B",
        compact_en="AC current B",
    ),
    "ac_current_c": RegisterDefinition(
        code="AC_CURRENT_C",
        descriptive_fr="Courant AC phase C",
        descriptive_en="AC current phase C",
        compact_fr="Courant AC ph. C",
        compact_en="AC current C",
    ),
    "ac_voltage_an": RegisterDefinition(
        code="AC_VOLTAGE_AN",
        descriptive_fr="Tension AC phase A",
        descriptive_en="AC voltage phase A",
        compact_fr="Tension AC A-N",
        compact_en="AC voltage A-N",
    ),
    "ac_voltage_bn": RegisterDefinition(
        code="AC_VOLTAGE_BN",
        descriptive_fr="Tension AC phase B",
        descriptive_en="AC voltage phase B",
        compact_fr="Tension AC B-N",
        compact_en="AC voltage B-N",
    ),
    "ac_voltage_cn": RegisterDefinition(
        code="AC_VOLTAGE_CN",
        descriptive_fr="Tension AC phase C",
        descriptive_en="AC voltage phase C",
        compact_fr="Tension AC C-N",
        compact_en="AC voltage C-N",
    ),
    "ac_voltage_ab": RegisterDefinition(
        code="AC_VOLTAGE_AB",
        descriptive_fr="Tension AC A-B",
        descriptive_en="AC voltage A-B",
        compact_fr="Tension AC A-B",
        compact_en="AC voltage A-B",
    ),
    "ac_voltage_bc": RegisterDefinition(
        code="AC_VOLTAGE_BC",
        descriptive_fr="Tension AC B-C",
        descriptive_en="AC voltage B-C",
        compact_fr="Tension AC B-C",
        compact_en="AC voltage B-C",
    ),
    "ac_voltage_ca": RegisterDefinition(
        code="AC_VOLTAGE_CA",
        descriptive_fr="Tension AC C-A",
        descriptive_en="AC voltage C-A",
        compact_fr="Tension AC C-A",
        compact_en="AC voltage C-A",
    ),
    "dc_power": RegisterDefinition(
        code="DC_POWER",
        descriptive_fr="Puissance DC",
        descriptive_en="DC power",
        compact_fr="Puissance DC",
        compact_en="DC power",
    ),
    "dc_voltage": RegisterDefinition(
        code="DC_VOLTAGE",
        descriptive_fr="Tension DC",
        descriptive_en="DC voltage",
        compact_fr="Tension DC",
        compact_en="DC voltage",
    ),
    "dc_current": RegisterDefinition(
        code="DC_CURRENT",
        descriptive_fr="Courant DC",
        descriptive_en="DC current",
        compact_fr="Courant DC",
        compact_en="DC current",
    ),
    "temperature": RegisterDefinition(
        code="TEMP",
        descriptive_fr="Température onduleur",
        descriptive_en="Inverter temperature",
        compact_fr="Temp. onduleur",
        compact_en="Inverter temp.",
    ),
    "status": RegisterDefinition(
        code="STATUS",
        descriptive_fr="État onduleur",
        descriptive_en="Inverter status",
        compact_fr="État onduleur",
        compact_en="Inverter status",
    ),
    "active_power_limit": RegisterDefinition(
        code="POWER_LIMIT",
        descriptive_fr="Limite de puissance",
        descriptive_en="Power limit",
        compact_fr="Limite puissance",
        compact_en="Power limit",
    ),
}

# ---------------------------------------------------------------------------
# Zigbee2MQTT / generic multi-channel register definitions
# ---------------------------------------------------------------------------

Z2M_CHANNEL_REGISTERS: Final[dict[str, RegisterDefinition]] = {
    "l1": RegisterDefinition(
        code="L1",
        descriptive_fr="Voie 1",
        descriptive_en="Channel 1",
        compact_fr="Voie 1",
        compact_en="Ch. 1",
    ),
    "l2": RegisterDefinition(
        code="L2",
        descriptive_fr="Voie 2",
        descriptive_en="Channel 2",
        compact_fr="Voie 2",
        compact_en="Ch. 2",
    ),
    "l3": RegisterDefinition(
        code="L3",
        descriptive_fr="Voie 3",
        descriptive_en="Channel 3",
        compact_fr="Voie 3",
        compact_en="Ch. 3",
    ),
    "l4": RegisterDefinition(
        code="L4",
        descriptive_fr="Voie 4",
        descriptive_en="Channel 4",
        compact_fr="Voie 4",
        compact_en="Ch. 4",
    ),
    "left": RegisterDefinition(
        code="LEFT",
        descriptive_fr="Voie gauche",
        descriptive_en="Left channel",
        compact_fr="Gauche",
        compact_en="Left",
    ),
    "center": RegisterDefinition(
        code="CENTER",
        descriptive_fr="Voie centrale",
        descriptive_en="Center channel",
        compact_fr="Centre",
        compact_en="Center",
    ),
    "right": RegisterDefinition(
        code="RIGHT",
        descriptive_fr="Voie droite",
        descriptive_en="Right channel",
        compact_fr="Droite",
        compact_en="Right",
    ),
}


def _sorted_keys_desc(keys: Sequence[str] | Mapping[str, object]) -> tuple[str, ...]:
    """Sort register keys by descending length so specific suffixes match first."""
    return tuple(sorted(keys, key=len, reverse=True))


_ZLINKY_ALL_KEYS_DESC: Final[tuple[str, ...]] = _sorted_keys_desc(
    tuple({*ZLINKY_REGISTERS.keys(), *ZLINKY_ALIASES.keys()})
)
_SOLAREDGE_KEYS_DESC: Final[tuple[str, ...]] = _sorted_keys_desc(SOLAREDGE_REGISTERS)
_Z2M_KEYS_DESC: Final[tuple[str, ...]] = _sorted_keys_desc(Z2M_CHANNEL_REGISTERS)


def extract_object_id(entity_id: str) -> str:
    """Return the lowercase object_id part after the domain dot."""
    _, _, object_id = entity_id.lower().partition(".")
    return object_id or entity_id.lower()


def match_register_suffix(object_id: str, ordered_keys: Sequence[str]) -> str | None:
    """Return the longest matching register key suffix in object_id."""
    for key in ordered_keys:
        if object_id == key or object_id.endswith(f"_{key}"):
            return key
    return None


def _normalize_register_token(raw_name: str | None) -> str | None:
    """Normalize a display name such as 'CCASN-1' into a register token ('ccasn_1')."""
    if not raw_name:
        return None
    return REGISTER_TOKEN_RE.sub("_", raw_name.strip().lower()).strip("_")


def resolve_zlinky_register_key(
    object_id: str,
    original_name: str | None = None,
) -> str | None:
    """Resolve an entity to a canonical TIC register key.

    Precedence: exact TIC code in the integration-provided original_name (Zigbee2MQTT
    labels such as 'IINST' or 'HCHC'), then object_id suffix (TIC code or Zigbee2MQTT
    property alias), then original_name as a property alias.
    """
    name_token = _normalize_register_token(original_name)
    if name_token in ZLINKY_REGISTERS:
        return name_token
    suffix = match_register_suffix(object_id, _ZLINKY_ALL_KEYS_DESC)
    if suffix is not None:
        return ZLINKY_ALIASES.get(suffix, suffix)
    if name_token is None:
        return None
    return ZLINKY_ALIASES.get(name_token)


def is_zero_numeric_state(raw_state: str | None) -> bool:
    """Return True only when raw_state is a reported numeric value equal to zero."""
    if raw_state is None:
        return False
    try:
        value = float(raw_state)
    except ValueError:
        return False
    return math.isfinite(value) and value == 0.0


def apply_name_prefix(
    base_name: str,
    name_prefix: str,
    device: DeviceEntry | None = None,
) -> str:
    """Prepend an optional static or '{device}' prefix to a generated friendly name."""
    raw_prefix = name_prefix.strip()
    if not raw_prefix:
        return base_name

    if DEVICE_TOKEN_RE.search(raw_prefix):
        device_label = (device.name_by_user or device.name or "").strip() if device else ""
        substituted = DEVICE_TOKEN_RE.sub(device_label, raw_prefix)
        cleaned_prefix = (
            TRAILING_EMPTY_SEP_RE.sub("", substituted).strip()
            if not device_label
            else " ".join(substituted.split())
        )
    else:
        cleaned_prefix = raw_prefix

    if not cleaned_prefix:
        return base_name
    return f"{cleaned_prefix} {base_name}"


def _validate_replacement_template(
    index: int,
    pattern: re.Pattern[str],
    replacement_str: str,
) -> None:
    """Validate numeric and named backreferences in a regex replacement template."""
    for ref_match in BACKREF_NUM_RE.finditer(replacement_str):
        group_num = int(ref_match.group(1))
        if group_num > pattern.groups:
            msg = f"Invalid group reference \\{group_num} (pattern has {pattern.groups} groups)"
            raise CustomRuleValidationError(index, msg)
    for named_match in BACKREF_NAMED_RE.finditer(replacement_str):
        group_ref = named_match.group(1)
        if group_ref.isdigit():
            if int(group_ref) > pattern.groups:
                msg = f"Invalid group reference \\g<{group_ref}>"
                raise CustomRuleValidationError(index, msg)
        elif group_ref not in pattern.groupindex:
            msg = f"Unknown group name '{group_ref}'"
            raise CustomRuleValidationError(index, msg)


def compile_custom_rules(raw_rules: str) -> tuple[CompiledCustomRule, ...]:
    """Validate and compile newline-delimited 'regex => replacement' rules."""
    compiled: list[CompiledCustomRule] = []
    for index, raw_line in enumerate(raw_rules.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if RULE_SEPARATOR not in raw_line:
            msg = f"Missing '{RULE_SEPARATOR}' delimiter"
            raise CustomRuleValidationError(index, msg)
        pattern_part, replacement_part = raw_line.split(RULE_SEPARATOR, 1)
        pattern_str = pattern_part.strip()
        replacement_str = replacement_part.strip()
        matches_full_entity_id = pattern_str.lower().startswith(RULE_ID_PREFIX)
        if matches_full_entity_id:
            pattern_str = pattern_str[len(RULE_ID_PREFIX) :].strip()
        if not pattern_str:
            msg = "Regular expression pattern must not be empty"
            raise CustomRuleValidationError(index, msg)
        if not replacement_str:
            msg = "Replacement template must not be empty"
            raise CustomRuleValidationError(index, msg)
        try:
            pattern = re.compile(pattern_str)
        except re.error as err:
            raise CustomRuleValidationError(index, str(err)) from err

        _validate_replacement_template(index, pattern, replacement_str)

        compiled.append(
            CompiledCustomRule(
                pattern=pattern,
                replacement=replacement_str,
                matches_full_entity_id=matches_full_entity_id,
            )
        )
    return tuple(compiled)


def classify_tic_contract(raw_values: Sequence[str]) -> str:
    """Infer the Enedis TIC contract family from tariff entity state strings."""
    for raw in raw_values:
        normalized = raw.strip().lower()
        if not normalized or normalized in {"unknown", "unavailable", "none"}:
            continue
        if any(token in normalized for token in TEMPO_TOKENS) or TEMPO_PERIOD_RE.search(normalized):
            return CONTRACT_TEMPO
        if any(
            token in normalized
            for token in ("hphc", "hp/hc", "hc", "heures creuses", "creuse", "pleine")
        ):
            return CONTRACT_HPHC
        if "base" in normalized or normalized.startswith("th"):
            return CONTRACT_BASE
    return CONTRACT_UNKNOWN


def is_zlinky_entity(entry: RegistryEntry, device: DeviceEntry | None) -> bool:
    """Determine whether an entity belongs to a LiXee ZLinky_TIC meter."""
    if device is not None:
        manufacturer = (device.manufacturer or "").lower()
        model = (device.model or "").lower()
        if "lixee" in manufacturer or "zlinky" in model:
            return True

    object_id = extract_object_id(entry.entity_id)
    unique_id = (entry.unique_id or "").lower()
    return "zlinky" in object_id or "linky" in object_id or "zlinky" in unique_id


def is_solaredge_entity(entry: RegistryEntry, device: DeviceEntry | None) -> bool:
    """Determine whether an entity belongs to a SolarEdge Modbus device."""
    if "solaredge" in entry.platform.lower():
        return True
    if device is not None:
        manufacturer = (device.manufacturer or "").lower()
        model = (device.model or "").lower()
        if "solaredge" in manufacturer or "solaredge" in model:
            return True
    return "solaredge" in extract_object_id(entry.entity_id)


def is_zigbee_multichannel_entity(entry: RegistryEntry, device: DeviceEntry | None) -> bool:
    """Determine whether an entity belongs to an MQTT/Zigbee multi-channel device."""
    platform = entry.platform.lower()
    if platform in {"mqtt", "zha"}:
        return True
    if device is not None:
        identifiers = {domain.lower() for domain, _ in device.identifiers}
        if identifiers & {"mqtt", "zha", "zigbee2mqtt"}:
            return True
    return False


def _resolve_zlinky_definition(
    canonical_key: str,
    *,
    tic_contract: str,
    is_three_phase: bool,
) -> RegisterDefinition:
    """Select the contract- and topology-adapted RegisterDefinition for a TIC key."""
    contract_override = ZLINKY_CONTRACT_OVERRIDES.get(tic_contract, {}).get(canonical_key)
    if contract_override is not None:
        return contract_override
    if not is_three_phase and canonical_key in ZLINKY_SINGLE_PHASE_OVERRIDES:
        return ZLINKY_SINGLE_PHASE_OVERRIDES[canonical_key]
    return ZLINKY_REGISTERS[canonical_key]


def _is_unused_zlinky_register(
    canonical_key: str,
    *,
    tic_contract: str,
    is_three_phase: bool,
    entity_state: str | None,
) -> bool:
    """Determine whether a ZLinky register is unused and safe to disable.

    Energy indexes are only flagged when their state is a reported zero: a non-zero,
    'unknown', 'unavailable', or missing state may hide historical energy data.
    """
    if (
        tic_contract != CONTRACT_BASE
        or is_three_phase
        or canonical_key not in ZLINKY_BASE_UNUSED_REGISTERS
    ):
        return False
    if canonical_key in ZLINKY_NONZERO_PROTECTED_INDEXES:
        return is_zero_numeric_state(entity_state)
    return True


def match_entity_proposal(  # noqa: PLR0913
    entry: RegistryEntry,
    device: DeviceEntry | None,
    *,
    profile: str,
    naming_style: str,
    language: str,
    name_prefix: str = "",
    tic_contract: str = CONTRACT_UNKNOWN,
    is_three_phase: bool = False,
    entity_state: str | None = None,
    original_name: str | None = None,
    custom_rules: Sequence[CompiledCustomRule] = (),
) -> EntityMatchProposal | None:
    """Compute a naming proposal for a single entity against the active profile(s)."""
    profiles_to_check: Sequence[str] = (
        ORDERED_SPECIFIC_PROFILES if profile == PROFILE_ALL else (profile,)
    )
    object_id = extract_object_id(entry.entity_id)

    for candidate in profiles_to_check:
        if candidate == PROFILE_LIXEE_ZLINKY_TIC and is_zlinky_entity(entry, device):
            canonical_key = resolve_zlinky_register_key(object_id, entry.original_name)
            if canonical_key is not None:
                definition = _resolve_zlinky_definition(
                    canonical_key,
                    tic_contract=tic_contract,
                    is_three_phase=is_three_phase,
                )
                unused = _is_unused_zlinky_register(
                    canonical_key,
                    tic_contract=tic_contract,
                    is_three_phase=is_three_phase,
                    entity_state=entity_state,
                )
                base_label = definition.format_name(naming_style, language)
                return EntityMatchProposal(
                    profile=PROFILE_LIXEE_ZLINKY_TIC,
                    proposed_name=apply_name_prefix(base_label, name_prefix, device),
                    unused_register=unused,
                )

        elif candidate == PROFILE_SOLAREDGE_MODBUS and is_solaredge_entity(entry, device):
            suffix = match_register_suffix(object_id, _SOLAREDGE_KEYS_DESC)
            if suffix is not None:
                definition = SOLAREDGE_REGISTERS[suffix]
                base_label = definition.format_name(naming_style, language)
                return EntityMatchProposal(
                    profile=PROFILE_SOLAREDGE_MODBUS,
                    proposed_name=apply_name_prefix(base_label, name_prefix, device),
                )

        elif candidate == PROFILE_ZIGBEE2MQTT_GENERIC and is_zigbee_multichannel_entity(
            entry, device
        ):
            suffix = match_register_suffix(object_id, _Z2M_KEYS_DESC)
            if suffix is not None:
                definition = Z2M_CHANNEL_REGISTERS[suffix]
                base_label = definition.format_name(naming_style, language)
                return EntityMatchProposal(
                    profile=PROFILE_ZIGBEE2MQTT_GENERIC,
                    proposed_name=apply_name_prefix(base_label, name_prefix, device),
                )

        elif candidate == PROFILE_CUSTOM_RULES and custom_rules:
            proposal = _apply_custom_rules(
                entry, object_id, custom_rules, name_prefix, device, original_name
            )
            if proposal is not None:
                return proposal

    return None


def _apply_custom_rules(  # noqa: PLR0913, PLR0917
    entry: RegistryEntry,
    object_id: str,
    custom_rules: Sequence[CompiledCustomRule],
    name_prefix: str = "",
    device: DeviceEntry | None = None,
    original_name: str | None = None,
) -> EntityMatchProposal | None:
    """Evaluate compiled regex rules against an entity's original name or identifier."""
    source_name = original_name if original_name is not None else entry.original_name
    for rule in custom_rules:
        if source_name and rule.pattern.search(source_name):
            transformed = rule.pattern.sub(rule.replacement, source_name).strip()
            if transformed:
                return EntityMatchProposal(
                    profile=PROFILE_CUSTOM_RULES,
                    proposed_name=apply_name_prefix(transformed, name_prefix, device),
                )
        target_id = entry.entity_id if rule.matches_full_entity_id else object_id
        if rule.pattern.search(target_id):
            transformed = rule.pattern.sub(rule.replacement, target_id).strip()
            if transformed:
                return EntityMatchProposal(
                    profile=PROFILE_CUSTOM_RULES,
                    proposed_name=apply_name_prefix(transformed, name_prefix, device),
                )
    return None
