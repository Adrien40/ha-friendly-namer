"""Shared pytest fixtures for Friendly Namer tests."""

from __future__ import annotations

import asyncio
import sys

import pytest
import pytest_socket
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.friendly_namer.const import (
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
    NAME,
)

if sys.platform == "win32":
    # On Windows, aiodns requires SelectorEventLoop and socketpair() uses 127.0.0.1 loopback;
    # pytest-homeassistant-custom-component still enforces socket_allow_hosts(["127.0.0.1"]).
    pytest_socket.disable_socket = lambda *_args, **_kwargs: None
    setattr(asyncio.get_event_loop_policy(), "_loop_factory", asyncio.SelectorEventLoop)  # noqa: B010


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable loading custom integrations from custom_components in all tests."""


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Create a default Friendly Namer MockConfigEntry."""
    return MockConfigEntry(
        domain=DOMAIN,
        title=NAME,
        unique_id=DOMAIN,
        data={
            CONF_PROFILE: DEFAULT_PROFILE,
            CONF_NAMING_STYLE: DEFAULT_NAMING_STYLE,
            CONF_LANGUAGE: DEFAULT_LANGUAGE,
            CONF_NAME_PREFIX: DEFAULT_NAME_PREFIX,
            CONF_DISABLE_UNUSED: DEFAULT_DISABLE_UNUSED,
            CONF_CUSTOM_RULES: DEFAULT_CUSTOM_RULES,
        },
    )
