"""Device and register matching profiles for Friendly Namer."""

from __future__ import annotations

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
# LiXee ZLinky_TIC register definitions (Standard & Historical, 1P & 3P)
# ---------------------------------------------------------------------------

ZLINKY_REGISTERS: Final[dict[str, RegisterDefinition]] = {
    # Energy registers
    "east": RegisterDefinition(
        code="EAST",
        descriptive_fr="Index soutiré total",
        descriptive_en="Total imported energy",
        compact_fr="Soutirage total",
        compact_en="Total import",
    ),
    "eait": RegisterDefinition(
        code="EAIT",
        descriptive_fr="Index injecté total",
        descriptive_en="Total exported energy",
        compact_fr="Injection totale",
        compact_en="Total export",
    ),
    "easf01": RegisterDefinition(
        code="EASF01",
        descriptive_fr="Index fournisseur 01",
        descriptive_en="Supplier energy index 01",
        compact_fr="Fournisseur 01",
        compact_en="Supplier 01",
    ),
    "easf02": RegisterDefinition(
        code="EASF02",
        descriptive_fr="Index fournisseur 02",
        descriptive_en="Supplier energy index 02",
        compact_fr="Fournisseur 02",
        compact_en="Supplier 02",
    ),
    "easf03": RegisterDefinition(
        code="EASF03",
        descriptive_fr="Index fournisseur 03",
        descriptive_en="Supplier energy index 03",
        compact_fr="Fournisseur 03",
        compact_en="Supplier 03",
    ),
    "easf04": RegisterDefinition(
        code="EASF04",
        descriptive_fr="Index fournisseur 04",
        descriptive_en="Supplier energy index 04",
        compact_fr="Fournisseur 04",
        compact_en="Supplier 04",
    ),
    "easf05": RegisterDefinition(
        code="EASF05",
        descriptive_fr="Index fournisseur 05",
        descriptive_en="Supplier energy index 05",
        compact_fr="Fournisseur 05",
        compact_en="Supplier 05",
    ),
    "easf06": RegisterDefinition(
        code="EASF06",
        descriptive_fr="Index fournisseur 06",
        descriptive_en="Supplier energy index 06",
        compact_fr="Fournisseur 06",
        compact_en="Supplier 06",
    ),
    "easf07": RegisterDefinition(
        code="EASF07",
        descriptive_fr="Index fournisseur 07",
        descriptive_en="Supplier energy index 07",
        compact_fr="Fournisseur 07",
        compact_en="Supplier 07",
    ),
    "easf08": RegisterDefinition(
        code="EASF08",
        descriptive_fr="Index fournisseur 08",
        descriptive_en="Supplier energy index 08",
        compact_fr="Fournisseur 08",
        compact_en="Supplier 08",
    ),
    "easf09": RegisterDefinition(
        code="EASF09",
        descriptive_fr="Index fournisseur 09",
        descriptive_en="Supplier energy index 09",
        compact_fr="Fournisseur 09",
        compact_en="Supplier 09",
    ),
    "easf10": RegisterDefinition(
        code="EASF10",
        descriptive_fr="Index fournisseur 10",
        descriptive_en="Supplier energy index 10",
        compact_fr="Fournisseur 10",
        compact_en="Supplier 10",
    ),
    "easd01": RegisterDefinition(
        code="EASD01",
        descriptive_fr="Index distributeur 01",
        descriptive_en="Distributor energy index 01",
        compact_fr="Distributeur 01",
        compact_en="Distributor 01",
    ),
    "easd02": RegisterDefinition(
        code="EASD02",
        descriptive_fr="Index distributeur 02",
        descriptive_en="Distributor energy index 02",
        compact_fr="Distributeur 02",
        compact_en="Distributor 02",
    ),
    "easd03": RegisterDefinition(
        code="EASD03",
        descriptive_fr="Index distributeur 03",
        descriptive_en="Distributor energy index 03",
        compact_fr="Distributeur 03",
        compact_en="Distributor 03",
    ),
    "easd04": RegisterDefinition(
        code="EASD04",
        descriptive_fr="Index distributeur 04",
        descriptive_en="Distributor energy index 04",
        compact_fr="Distributeur 04",
        compact_en="Distributor 04",
    ),
    "base": RegisterDefinition(
        code="BASE",
        descriptive_fr="Index tarif Base",
        descriptive_en="Base tariff energy index",
        compact_fr="Index Base",
        compact_en="Base index",
    ),
    "hchc": RegisterDefinition(
        code="HCHC",
        descriptive_fr="Index Heures Creuses",
        descriptive_en="Off-Peak energy index",
        compact_fr="Heures Creuses",
        compact_en="Off-Peak",
    ),
    "hchp": RegisterDefinition(
        code="HCHP",
        descriptive_fr="Index Heures Pleines",
        descriptive_en="Peak energy index",
        compact_fr="Heures Pleines",
        compact_en="Peak",
    ),
    "bbrhcjb": RegisterDefinition(
        code="BBRHCJB",
        descriptive_fr="Index Tempo Heures Creuses Bleu",
        descriptive_en="Tempo Blue Off-Peak energy index",
        compact_fr="Tempo HC Bleu",
        compact_en="Tempo Blue Off-Peak",
    ),
    "bbrhpjb": RegisterDefinition(
        code="BBRHPJB",
        descriptive_fr="Index Tempo Heures Pleines Bleu",
        descriptive_en="Tempo Blue Peak energy index",
        compact_fr="Tempo HP Bleu",
        compact_en="Tempo Blue Peak",
    ),
    "bbrhcjw": RegisterDefinition(
        code="BBRHCJW",
        descriptive_fr="Index Tempo Heures Creuses Blanc",
        descriptive_en="Tempo White Off-Peak energy index",
        compact_fr="Tempo HC Blanc",
        compact_en="Tempo White Off-Peak",
    ),
    "bbrhpjw": RegisterDefinition(
        code="BBRHPJW",
        descriptive_fr="Index Tempo Heures Pleines Blanc",
        descriptive_en="Tempo White Peak energy index",
        compact_fr="Tempo HP Blanc",
        compact_en="Tempo White Peak",
    ),
    "bbrhcjr": RegisterDefinition(
        code="BBRHCJR",
        descriptive_fr="Index Tempo Heures Creuses Rouge",
        descriptive_en="Tempo Red Off-Peak energy index",
        compact_fr="Tempo HC Rouge",
        compact_en="Tempo Red Off-Peak",
    ),
    "bbrhpjr": RegisterDefinition(
        code="BBRHPJR",
        descriptive_fr="Index Tempo Heures Pleines Rouge",
        descriptive_en="Tempo Red Peak energy index",
        compact_fr="Tempo HP Rouge",
        compact_en="Tempo Red Peak",
    ),
    # Power registers
    "sinsts": RegisterDefinition(
        code="SINSTS",
        descriptive_fr="Puissance apparente soutirée",
        descriptive_en="Instantaneous imported apparent power",
        compact_fr="Puissance soutirée",
        compact_en="Imported power",
    ),
    "sinsts1": RegisterDefinition(
        code="SINSTS1",
        descriptive_fr="Puissance apparente soutirée phase 1",
        descriptive_en="Imported apparent power phase 1",
        compact_fr="Puissance soutirée P1",
        compact_en="Imported power P1",
    ),
    "sinsts2": RegisterDefinition(
        code="SINSTS2",
        descriptive_fr="Puissance apparente soutirée phase 2",
        descriptive_en="Imported apparent power phase 2",
        compact_fr="Puissance soutirée P2",
        compact_en="Imported power P2",
    ),
    "sinsts3": RegisterDefinition(
        code="SINSTS3",
        descriptive_fr="Puissance apparente soutirée phase 3",
        descriptive_en="Imported apparent power phase 3",
        compact_fr="Puissance soutirée P3",
        compact_en="Imported power P3",
    ),
    "sinsti": RegisterDefinition(
        code="SINSTI",
        descriptive_fr="Puissance apparente injectée",
        descriptive_en="Instantaneous exported apparent power",
        compact_fr="Puissance injectée",
        compact_en="Exported power",
    ),
    "smaxsn": RegisterDefinition(
        code="SMAXSN",
        descriptive_fr="Puissance maximale soutirée du jour",
        descriptive_en="Daily peak imported apparent power",
        compact_fr="Pic soutiré jour",
        compact_en="Daily peak import",
    ),
    "smaxsn_1": RegisterDefinition(
        code="SMAXSN-1",
        descriptive_fr="Puissance maximale soutirée de la veille",
        descriptive_en="Previous day peak imported apparent power",
        compact_fr="Pic soutiré veille",
        compact_en="Prev. peak import",
    ),
    "smaxin": RegisterDefinition(
        code="SMAXIN",
        descriptive_fr="Puissance maximale injectée du jour",
        descriptive_en="Daily peak exported apparent power",
        compact_fr="Pic injecté jour",
        compact_en="Daily peak export",
    ),
    "smaxin_1": RegisterDefinition(
        code="SMAXIN-1",
        descriptive_fr="Puissance maximale injectée de la veille",
        descriptive_en="Previous day peak exported apparent power",
        compact_fr="Pic injecté veille",
        compact_en="Prev. peak export",
    ),
    "ccasn": RegisterDefinition(
        code="CCASN",
        descriptive_fr="Point n de la courbe de charge soutirée",
        descriptive_en="Current load curve imported power",
        compact_fr="Courbe soutirée N",
        compact_en="Load curve import N",
    ),
    "ccasn_1": RegisterDefinition(
        code="CCASN-1",
        descriptive_fr="Point n-1 de la courbe de charge soutirée",
        descriptive_en="Previous load curve imported power",
        compact_fr="Courbe soutirée N-1",
        compact_en="Load curve import N-1",
    ),
    "ccain": RegisterDefinition(
        code="CCAIN",
        descriptive_fr="Point n de la courbe de charge injectée",
        descriptive_en="Current load curve exported power",
        compact_fr="Courbe injectée N",
        compact_en="Load curve export N",
    ),
    "ccain_1": RegisterDefinition(
        code="CCAIN-1",
        descriptive_fr="Point n-1 de la courbe de charge injectée",
        descriptive_en="Previous load curve exported power",
        compact_fr="Courbe injectée N-1",
        compact_en="Load curve export N-1",
    ),
    "papp": RegisterDefinition(
        code="PAPP",
        descriptive_fr="Puissance apparente",
        descriptive_en="Apparent power",
        compact_fr="Puissance apparente",
        compact_en="Apparent power",
    ),
    # Electrical registers
    "urms1": RegisterDefinition(
        code="URMS1",
        descriptive_fr="Tension efficace phase 1",
        descriptive_en="RMS voltage phase 1",
        compact_fr="Tension P1",
        compact_en="Voltage P1",
    ),
    "urms2": RegisterDefinition(
        code="URMS2",
        descriptive_fr="Tension efficace phase 2",
        descriptive_en="RMS voltage phase 2",
        compact_fr="Tension P2",
        compact_en="Voltage P2",
    ),
    "urms3": RegisterDefinition(
        code="URMS3",
        descriptive_fr="Tension efficace phase 3",
        descriptive_en="RMS voltage phase 3",
        compact_fr="Tension P3",
        compact_en="Voltage P3",
    ),
    "irms1": RegisterDefinition(
        code="IRMS1",
        descriptive_fr="Courant efficace phase 1",
        descriptive_en="RMS current phase 1",
        compact_fr="Courant P1",
        compact_en="Current P1",
    ),
    "irms2": RegisterDefinition(
        code="IRMS2",
        descriptive_fr="Courant efficace phase 2",
        descriptive_en="RMS current phase 2",
        compact_fr="Courant P2",
        compact_en="Current P2",
    ),
    "irms3": RegisterDefinition(
        code="IRMS3",
        descriptive_fr="Courant efficace phase 3",
        descriptive_en="RMS current phase 3",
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
        descriptive_fr="Intensité instantanée",
        descriptive_en="Instantaneous current",
        compact_fr="Intensité inst.",
        compact_en="Inst. current",
    ),
    "imax": RegisterDefinition(
        code="IMAX",
        descriptive_fr="Intensité maximale appelée",
        descriptive_en="Maximum current demand",
        compact_fr="Intensité max.",
        compact_en="Max current",
    ),
    # Contract and tariff registers
    "pref": RegisterDefinition(
        code="PREF",
        descriptive_fr="Puissance apparente de référence",
        descriptive_en="Reference subscribed apparent power",
        compact_fr="Puissance réf.",
        compact_en="Ref. power",
    ),
    "pcoup": RegisterDefinition(
        code="PCOUP",
        descriptive_fr="Puissance apparente de coupure",
        descriptive_en="Cut-off apparent power",
        compact_fr="Puissance coupure",
        compact_en="Cut-off power",
    ),
    "current_tarif": RegisterDefinition(
        code="NGTF",
        descriptive_fr="Calendrier tarifaire fournisseur",
        descriptive_en="Supplier tariff schedule",
        compact_fr="Option tarifaire",
        compact_en="Tariff schedule",
    ),
    "ngtf": RegisterDefinition(
        code="NGTF",
        descriptive_fr="Calendrier tarifaire fournisseur",
        descriptive_en="Supplier tariff schedule",
        compact_fr="Option tarifaire",
        compact_en="Tariff schedule",
    ),
    "current_price": RegisterDefinition(
        code="LTARF",
        descriptive_fr="Libellé tarif fournisseur en cours",
        descriptive_en="Active supplier tariff label",
        compact_fr="Tarif en cours",
        compact_en="Active tariff",
    ),
    "ltarf": RegisterDefinition(
        code="LTARF",
        descriptive_fr="Libellé tarif fournisseur en cours",
        descriptive_en="Active supplier tariff label",
        compact_fr="Tarif en cours",
        compact_en="Active tariff",
    ),
    "ntarf": RegisterDefinition(
        code="NTARF",
        descriptive_fr="Numéro d'index tarifaire en cours",
        descriptive_en="Active tariff index number",
        compact_fr="N° index tarifaire",
        compact_en="Tariff index #",
    ),
    "optarif": RegisterDefinition(
        code="OPTARIF",
        descriptive_fr="Option tarifaire choisie",
        descriptive_en="Selected tariff option",
        compact_fr="Option tarifaire",
        compact_en="Tariff option",
    ),
    "ptec": RegisterDefinition(
        code="PTEC",
        descriptive_fr="Période tarifaire en cours",
        descriptive_en="Current tariff period",
        compact_fr="Période en cours",
        compact_en="Current period",
    ),
    # Diagnostic and reactive registers
    "meter_serial_number": RegisterDefinition(
        code="ADSC",
        descriptive_fr="Numéro de série du compteur",
        descriptive_en="Meter serial number",
        compact_fr="N° série compteur",
        compact_en="Meter serial",
    ),
    "adsc": RegisterDefinition(
        code="ADSC",
        descriptive_fr="Numéro de série du compteur",
        descriptive_en="Meter serial number",
        compact_fr="N° série compteur",
        compact_en="Meter serial",
    ),
    "site_id": RegisterDefinition(
        code="PRM",
        descriptive_fr="Identifiant du point de livraison",
        descriptive_en="Delivery point identifier",
        compact_fr="Point de livraison",
        compact_en="Delivery point",
    ),
    "prm": RegisterDefinition(
        code="PRM",
        descriptive_fr="Identifiant du point de livraison",
        descriptive_en="Delivery point identifier",
        compact_fr="Point de livraison",
        compact_en="Delivery point",
    ),
    "vtic": RegisterDefinition(
        code="VTIC",
        descriptive_fr="Version de la télé-information client",
        descriptive_en="Tele-information protocol version",
        compact_fr="Version TIC",
        compact_en="TIC version",
    ),
    "current_date": RegisterDefinition(
        code="DATE",
        descriptive_fr="Date et heure courantes du compteur",
        descriptive_en="Current meter date and timestamp",
        compact_fr="Horodatage compteur",
        compact_en="Meter timestamp",
    ),
    "message1": RegisterDefinition(
        code="MSG1",
        descriptive_fr="Message court du compteur",
        descriptive_en="Short meter message",
        compact_fr="Message 1",
        compact_en="Message 1",
    ),
    "msg1": RegisterDefinition(
        code="MSG1",
        descriptive_fr="Message court du compteur",
        descriptive_en="Short meter message",
        compact_fr="Message 1",
        compact_en="Message 1",
    ),
    "message2": RegisterDefinition(
        code="MSG2",
        descriptive_fr="Message ultra-court du compteur",
        descriptive_en="Ultra-short meter message",
        compact_fr="Message 2",
        compact_en="Message 2",
    ),
    "msg2": RegisterDefinition(
        code="MSG2",
        descriptive_fr="Message ultra-court du compteur",
        descriptive_en="Ultra-short meter message",
        compact_fr="Message 2",
        compact_en="Message 2",
    ),
    "relais": RegisterDefinition(
        code="RELAIS",
        descriptive_fr="État des relais virtuels et sec",
        descriptive_en="Dry-contact and virtual relays state",
        compact_fr="État relais",
        compact_en="Relays state",
    ),
    "status_register": RegisterDefinition(
        code="STGE",
        descriptive_fr="Registre de statuts du compteur",
        descriptive_en="Meter status register",
        compact_fr="Registre statuts",
        compact_en="Status register",
    ),
    "stge": RegisterDefinition(
        code="STGE",
        descriptive_fr="Registre de statuts du compteur",
        descriptive_en="Meter status register",
        compact_fr="Registre statuts",
        compact_en="Status register",
    ),
    "erq1": RegisterDefinition(
        code="ERQ1",
        descriptive_fr="Énergie réactive quadrant 1",
        descriptive_en="Reactive energy quadrant 1",
        compact_fr="Réactif Q1",
        compact_en="Reactive Q1",
    ),
    "erq2": RegisterDefinition(
        code="ERQ2",
        descriptive_fr="Énergie réactive quadrant 2",
        descriptive_en="Reactive energy quadrant 2",
        compact_fr="Réactif Q2",
        compact_en="Reactive Q2",
    ),
    "erq3": RegisterDefinition(
        code="ERQ3",
        descriptive_fr="Énergie réactive quadrant 3",
        descriptive_en="Reactive energy quadrant 3",
        compact_fr="Réactif Q3",
        compact_en="Reactive Q3",
    ),
    "erq4": RegisterDefinition(
        code="ERQ4",
        descriptive_fr="Énergie réactive quadrant 4",
        descriptive_en="Reactive energy quadrant 4",
        compact_fr="Réactif Q4",
        compact_en="Reactive Q4",
    ),
}

ZLINKY_CONTRACT_OVERRIDES: Final[dict[str, dict[str, RegisterDefinition]]] = {
    CONTRACT_BASE: {
        "easf01": RegisterDefinition(
            code="EASF01",
            descriptive_fr="Index option Base",
            descriptive_en="Base tariff energy index",
            compact_fr="Option Base",
            compact_en="Base index",
        ),
    },
    CONTRACT_HPHC: {
        "easf01": RegisterDefinition(
            code="EASF01",
            descriptive_fr="Index Heures Creuses",
            descriptive_en="Off-Peak energy index",
            compact_fr="Heures Creuses",
            compact_en="Off-Peak",
        ),
        "easf02": RegisterDefinition(
            code="EASF02",
            descriptive_fr="Index Heures Pleines",
            descriptive_en="Peak energy index",
            compact_fr="Heures Pleines",
            compact_en="Peak",
        ),
    },
    CONTRACT_TEMPO: {
        "easf01": RegisterDefinition(
            code="EASF01",
            descriptive_fr="Index Tempo Heures Creuses Bleu",
            descriptive_en="Tempo Blue Off-Peak energy index",
            compact_fr="Tempo HC Bleu",
            compact_en="Tempo Blue Off-Peak",
        ),
        "easf02": RegisterDefinition(
            code="EASF02",
            descriptive_fr="Index Tempo Heures Pleines Bleu",
            descriptive_en="Tempo Blue Peak energy index",
            compact_fr="Tempo HP Bleu",
            compact_en="Tempo Blue Peak",
        ),
        "easf03": RegisterDefinition(
            code="EASF03",
            descriptive_fr="Index Tempo Heures Creuses Blanc",
            descriptive_en="Tempo White Off-Peak energy index",
            compact_fr="Tempo HC Blanc",
            compact_en="Tempo White Off-Peak",
        ),
        "easf04": RegisterDefinition(
            code="EASF04",
            descriptive_fr="Index Tempo Heures Pleines Blanc",
            descriptive_en="Tempo White Peak energy index",
            compact_fr="Tempo HP Blanc",
            compact_en="Tempo White Peak",
        ),
        "easf05": RegisterDefinition(
            code="EASF05",
            descriptive_fr="Index Tempo Heures Creuses Rouge",
            descriptive_en="Tempo Red Off-Peak energy index",
            compact_fr="Tempo HC Rouge",
            compact_en="Tempo Red Off-Peak",
        ),
        "easf06": RegisterDefinition(
            code="EASF06",
            descriptive_fr="Index Tempo Heures Pleines Rouge",
            descriptive_en="Tempo Red Peak energy index",
            compact_fr="Tempo HP Rouge",
            compact_en="Tempo Red Peak",
        ),
    },
}

ZLINKY_CONTRACT_SUFFIXES: Final[tuple[str, ...]] = (
    "current_tarif",
    "ngtf",
    "current_price",
    "ltarf",
    "optarif",
    "ptec",
)

ZLINKY_THREE_PHASE_SUFFIXES: Final[frozenset[str]] = frozenset(
    {"urms2", "urms3", "irms2", "irms3", "sinsts2", "sinsts3", "umoy2", "umoy3"}
)

ZLINKY_BASE_UNUSED_REGISTERS: Final[frozenset[str]] = frozenset(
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
        "erq1",
        "erq2",
        "erq3",
        "erq4",
    }
)

# ---------------------------------------------------------------------------
# SolarEdge Modbus register definitions
# ---------------------------------------------------------------------------

SOLAREDGE_REGISTERS: Final[dict[str, RegisterDefinition]] = {
    "ac_energy": RegisterDefinition(
        code="AC_ENERGY",
        descriptive_fr="Énergie AC produite totale",
        descriptive_en="Total AC lifetime energy",
        compact_fr="Énergie AC",
        compact_en="AC energy",
    ),
    "ac_energy_kwh": RegisterDefinition(
        code="AC_ENERGY",
        descriptive_fr="Énergie AC produite totale",
        descriptive_en="Total AC lifetime energy",
        compact_fr="Énergie AC",
        compact_en="AC energy",
    ),
    "ac_power": RegisterDefinition(
        code="AC_POWER",
        descriptive_fr="Puissance AC instantanée",
        descriptive_en="Instantaneous AC output power",
        compact_fr="Puissance AC",
        compact_en="AC power",
    ),
    "ac_current": RegisterDefinition(
        code="AC_CURRENT",
        descriptive_fr="Courant AC total",
        descriptive_en="Total AC current",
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
        descriptive_fr="Tension AC phase A-neutre",
        descriptive_en="AC voltage phase A-neutral",
        compact_fr="Tension AC A-N",
        compact_en="AC voltage A-N",
    ),
    "ac_voltage_bn": RegisterDefinition(
        code="AC_VOLTAGE_BN",
        descriptive_fr="Tension AC phase B-neutre",
        descriptive_en="AC voltage phase B-neutral",
        compact_fr="Tension AC B-N",
        compact_en="AC voltage B-N",
    ),
    "ac_voltage_cn": RegisterDefinition(
        code="AC_VOLTAGE_CN",
        descriptive_fr="Tension AC phase C-neutre",
        descriptive_en="AC voltage phase C-neutral",
        compact_fr="Tension AC C-N",
        compact_en="AC voltage C-N",
    ),
    "ac_voltage_ab": RegisterDefinition(
        code="AC_VOLTAGE_AB",
        descriptive_fr="Tension AC composée A-B",
        descriptive_en="AC line voltage A-B",
        compact_fr="Tension AC A-B",
        compact_en="AC voltage A-B",
    ),
    "ac_voltage_bc": RegisterDefinition(
        code="AC_VOLTAGE_BC",
        descriptive_fr="Tension AC composée B-C",
        descriptive_en="AC line voltage B-C",
        compact_fr="Tension AC B-C",
        compact_en="AC voltage B-C",
    ),
    "ac_voltage_ca": RegisterDefinition(
        code="AC_VOLTAGE_CA",
        descriptive_fr="Tension AC composée C-A",
        descriptive_en="AC line voltage C-A",
        compact_fr="Tension AC C-A",
        compact_en="AC voltage C-A",
    ),
    "dc_power": RegisterDefinition(
        code="DC_POWER",
        descriptive_fr="Puissance DC entrée onduleur",
        descriptive_en="Inverter DC input power",
        compact_fr="Puissance DC",
        compact_en="DC power",
    ),
    "dc_voltage": RegisterDefinition(
        code="DC_VOLTAGE",
        descriptive_fr="Tension DC bus onduleur",
        descriptive_en="Inverter DC bus voltage",
        compact_fr="Tension DC",
        compact_en="DC voltage",
    ),
    "dc_current": RegisterDefinition(
        code="DC_CURRENT",
        descriptive_fr="Courant DC entrée onduleur",
        descriptive_en="Inverter DC input current",
        compact_fr="Courant DC",
        compact_en="DC current",
    ),
    "temperature": RegisterDefinition(
        code="TEMP",
        descriptive_fr="Température du dissipateur onduleur",
        descriptive_en="Inverter heatsink temperature",
        compact_fr="Temp. onduleur",
        compact_en="Inverter temp.",
    ),
    "status": RegisterDefinition(
        code="STATUS",
        descriptive_fr="État de fonctionnement onduleur",
        descriptive_en="Inverter operating status",
        compact_fr="État onduleur",
        compact_en="Inverter status",
    ),
    "active_power_limit": RegisterDefinition(
        code="POWER_LIMIT",
        descriptive_fr="Limite de puissance active",
        descriptive_en="Active power output limit",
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


def _sorted_keys_desc(mapping: Mapping[str, RegisterDefinition]) -> tuple[str, ...]:
    """Sort register keys by descending length so specific suffixes match first."""
    return tuple(sorted(mapping, key=len, reverse=True))


_ZLINKY_KEYS_DESC: Final[tuple[str, ...]] = _sorted_keys_desc(ZLINKY_REGISTERS)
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

        compiled.append(
            CompiledCustomRule(
                pattern=pattern,
                replacement=replacement_str,
                matches_full_entity_id=r"\." in pattern_str or "." in pattern_str.split("[")[0],
            )
        )
    return tuple(compiled)


def classify_tic_contract(raw_values: Sequence[str]) -> str:
    """Infer the Enedis TIC contract family from tariff entity state strings."""
    for raw in raw_values:
        normalized = raw.strip().lower()
        if not normalized or normalized in {"unknown", "unavailable", "none"}:
            continue
        if "tempo" in normalized or "bbr" in normalized:
            return CONTRACT_TEMPO
        if any(
            token in normalized
            for token in ("hphc", "hp/hc", "hc", "heures creuses", "creuse", "pleine")
        ):
            return CONTRACT_HPHC
        if "base" in normalized:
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


def match_entity_proposal(  # noqa: PLR0913
    entry: RegistryEntry,
    device: DeviceEntry | None,
    *,
    profile: str,
    naming_style: str,
    language: str,
    tic_contract: str = CONTRACT_UNKNOWN,
    is_three_phase: bool = False,
    custom_rules: Sequence[CompiledCustomRule] = (),
) -> EntityMatchProposal | None:
    """Compute a naming proposal for a single entity against the active profile(s)."""
    profiles_to_check: Sequence[str] = (
        ORDERED_SPECIFIC_PROFILES if profile == PROFILE_ALL else (profile,)
    )
    object_id = extract_object_id(entry.entity_id)

    for candidate in profiles_to_check:
        if candidate == PROFILE_LIXEE_ZLINKY_TIC and is_zlinky_entity(entry, device):
            suffix = match_register_suffix(object_id, _ZLINKY_KEYS_DESC)
            if suffix is not None:
                definition = ZLINKY_CONTRACT_OVERRIDES.get(tic_contract, {}).get(
                    suffix,
                    ZLINKY_REGISTERS[suffix],
                )
                unused = (
                    tic_contract == CONTRACT_BASE
                    and not is_three_phase
                    and suffix in ZLINKY_BASE_UNUSED_REGISTERS
                )
                return EntityMatchProposal(
                    profile=PROFILE_LIXEE_ZLINKY_TIC,
                    proposed_name=definition.format_name(naming_style, language),
                    unused_register=unused,
                )

        elif candidate == PROFILE_SOLAREDGE_MODBUS and is_solaredge_entity(entry, device):
            suffix = match_register_suffix(object_id, _SOLAREDGE_KEYS_DESC)
            if suffix is not None:
                definition = SOLAREDGE_REGISTERS[suffix]
                return EntityMatchProposal(
                    profile=PROFILE_SOLAREDGE_MODBUS,
                    proposed_name=definition.format_name(naming_style, language),
                )

        elif candidate == PROFILE_ZIGBEE2MQTT_GENERIC and is_zigbee_multichannel_entity(
            entry, device
        ):
            suffix = match_register_suffix(object_id, _Z2M_KEYS_DESC)
            if suffix is not None:
                definition = Z2M_CHANNEL_REGISTERS[suffix]
                return EntityMatchProposal(
                    profile=PROFILE_ZIGBEE2MQTT_GENERIC,
                    proposed_name=definition.format_name(naming_style, language),
                )

        elif candidate == PROFILE_CUSTOM_RULES and custom_rules:
            proposal = _apply_custom_rules(entry, object_id, custom_rules)
            if proposal is not None:
                return proposal

    return None


def _apply_custom_rules(
    entry: RegistryEntry,
    object_id: str,
    custom_rules: Sequence[CompiledCustomRule],
) -> EntityMatchProposal | None:
    """Evaluate compiled regex rules against an entity's name or identifier."""
    source_name = entry.name if entry.name is not None else entry.original_name
    for rule in custom_rules:
        if source_name and rule.pattern.search(source_name):
            transformed = rule.pattern.sub(rule.replacement, source_name).strip()
            if transformed:
                return EntityMatchProposal(
                    profile=PROFILE_CUSTOM_RULES,
                    proposed_name=transformed,
                )
        target_id = entry.entity_id if rule.matches_full_entity_id else object_id
        if rule.pattern.search(target_id):
            transformed = rule.pattern.sub(rule.replacement, target_id).strip()
            if transformed:
                return EntityMatchProposal(
                    profile=PROFILE_CUSTOM_RULES,
                    proposed_name=transformed,
                )
    return None
