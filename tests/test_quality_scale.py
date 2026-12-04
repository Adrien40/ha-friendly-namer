"""Guards for quality_scale.yaml, manifest.json, and Platinum CI alignment."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
INTEGRATION_DIR = ROOT / "custom_components" / "friendly_namer"

TIERS: dict[str, list[str]] = {
    "bronze": [
        "action-setup",
        "appropriate-polling",
        "brands",
        "common-modules",
        "config-flow-test-coverage",
        "config-flow",
        "dependency-transparency",
        "docs-actions",
        "docs-triggers",
        "docs-conditions",
        "docs-high-level-description",
        "docs-installation-instructions",
        "docs-removal-instructions",
        "entity-event-setup",
        "entity-unique-id",
        "has-entity-name",
        "runtime-data",
        "test-before-configure",
        "test-before-setup",
        "unique-config-entry",
    ],
    "silver": [
        "action-exceptions",
        "config-entry-unloading",
        "docs-configuration-parameters",
        "docs-installation-parameters",
        "entity-unavailable",
        "integration-owner",
        "log-when-unavailable",
        "parallel-updates",
        "reauthentication-flow",
        "test-coverage",
    ],
    "gold": [
        "devices",
        "diagnostics",
        "discovery-update-info",
        "discovery",
        "docs-data-update",
        "docs-examples",
        "docs-known-limitations",
        "docs-supported-devices",
        "docs-supported-functions",
        "docs-troubleshooting",
        "docs-use-cases",
        "dynamic-devices",
        "entity-category",
        "entity-device-class",
        "entity-disabled-by-default",
        "entity-translations",
        "exception-translations",
        "icon-translations",
        "reconfiguration-flow",
        "repair-issues",
        "stale-devices",
    ],
    "platinum": [
        "async-dependency",
        "inject-websession",
        "strict-typing",
    ],
}
ALL_RULES = [rule for rules in TIERS.values() for rule in rules]
TIER_ORDER = list(TIERS)


def _load_rules() -> dict[str, Any]:
    """Load the rules mapping from quality_scale.yaml."""
    raw: dict[str, Any] = yaml.safe_load(
        (INTEGRATION_DIR / "quality_scale.yaml").read_text(encoding="utf-8")
    )
    rules: dict[str, Any] = raw["rules"]
    return rules


def _status_of(rules: dict[str, Any], name: str) -> str:
    """Return the normalized status string for a single quality scale rule."""
    value = rules[name]
    return value if isinstance(value, str) else str(value["status"])


def _comment_of(rules: dict[str, Any], name: str) -> str | None:
    """Return the justification comment for a quality scale rule, if any."""
    value = rules[name]
    if isinstance(value, str):
        return None
    comment = value.get("comment")
    return str(comment) if comment is not None else None


def test_manifest_keys_sorted_and_declares_platinum() -> None:
    """Ensure manifest.json follows hassfest ordering and declares Platinum."""
    manifest: dict[str, Any] = json.loads(
        (INTEGRATION_DIR / "manifest.json").read_text(encoding="utf-8")
    )
    fixed = {"domain": ".domain", "name": ".name"}
    keys = list(manifest)
    assert keys == sorted(keys, key=lambda key: fixed.get(key, key))
    assert manifest["quality_scale"] == "platinum"
    assert manifest["codeowners"]


def test_quality_scale_lists_every_official_rule_and_no_todo() -> None:
    """Every official Bronze..Platinum rule must be listed and done or justified exempt."""
    rules = _load_rules()
    assert sorted(rules) == sorted(ALL_RULES)
    for name in ALL_RULES:
        status = _status_of(rules, name)
        assert status in {"done", "exempt"}, f"{name}: {status}"
        if status == "exempt":
            assert _comment_of(rules, name), f"{name} needs a justification comment"


def test_quality_scale_matches_code_and_workflows() -> None:
    """Verify mechanical Platinum guarantees against the repository files."""
    rules = _load_rules()
    assert _status_of(rules, "diagnostics") == "done"
    assert (INTEGRATION_DIR / "diagnostics.py").is_file()

    assert _status_of(rules, "icon-translations") == "done"
    assert (INTEGRATION_DIR / "icons.json").is_file()

    assert _status_of(rules, "brands") == "done"
    for filename in ("icon.png", "icon@2x.png", "logo.png", "logo@2x.png"):
        assert (INTEGRATION_DIR / "brand" / filename).is_file()

    tests_wf = (ROOT / ".github" / "workflows" / "tests.yaml").read_text(encoding="utf-8")
    cov_match = re.search(r"--cov-fail-under=(\d+)", tests_wf)
    assert cov_match is not None
    assert int(cov_match.group(1)) == 100

    mypy_wf = (ROOT / ".github" / "workflows" / "mypy.yaml").read_text(encoding="utf-8")
    assert "mypy --strict" in mypy_wf
    assert (INTEGRATION_DIR / "py.typed").is_file()


@pytest.mark.parametrize("readme", ["README.md", "README.fr.md"])
def test_readmes_include_removal_and_platinum_badge(readme: str) -> None:
    """Both READMEs must include uninstall instructions and the Platinum badge."""
    text = (ROOT / readme).read_text(encoding="utf-8")
    assert re.search(
        r"^#+ .*(removal|uninstall|suppression|d[ée]sinstall)",
        text,
        re.IGNORECASE | re.MULTILINE,
    )
    assert "HA%20Quality%20Scale-Platinum" in text


@pytest.mark.parametrize("changelog", ["CHANGELOG.md", "CHANGELOG.fr.md"])
def test_versions_agree_across_manifest_and_changelogs(changelog: str) -> None:
    """Top changelog heading must match manifest.json version."""
    manifest: dict[str, Any] = json.loads(
        (INTEGRATION_DIR / "manifest.json").read_text(encoding="utf-8")
    )
    text = (ROOT / changelog).read_text(encoding="utf-8")
    first = re.search(r"^## \[?(\d+\.\d+\.\d+\S*?)\]?(?:\s|$)", text, re.MULTILINE)
    assert first is not None
    assert first.group(1) == manifest["version"]
