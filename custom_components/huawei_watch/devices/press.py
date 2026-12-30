"""What a tap starts: buttons, scenes and scripts."""

from __future__ import annotations

from typing import Any

from homeassistant.const import STATE_UNAVAILABLE

from ..scripts import ScriptFields
from .device import Device


class Press(Device):
    """A button."""

    DOMAINS = ("button", "input_button")
    ACTIONS = {"press": ()}

    @property
    def is_gone(self) -> bool:
        """An unknown state only means that it was never pressed."""
        return self.state == STATE_UNAVAILABLE

    @property
    def last_run(self) -> object:
        """When it was last pressed."""
        return self.state

    @property
    def text(self) -> str:
        """Nothing: its state is only a time."""
        return ""

    @property
    def act(self) -> str:
        """A tap presses it."""
        return "press"

    @property
    def can_ask(self) -> bool:
        """A tap presses it at once."""
        return True

    @property
    def shown_state(self) -> str:
        """The time of the last press in seconds, so that the watch sees a new one."""
        return str(int(self.timestamp(self.last_run)))

    @property
    def is_active(self) -> bool:
        """Always: it can always be pressed."""
        return True


class Scene(Press):
    """A scene."""

    DOMAINS = ("scene",)
    ACTIONS = {"turn_on": ()}


class Script(Press):
    """A script. The watch can't fill its fields, so their defaults go in and a gap is refused."""

    DOMAINS = ("script",)
    ACTIONS = {"turn_on": ()}

    @property
    def fields(self) -> ScriptFields:
        """What the script asks for."""
        return ScriptFields(self._hass)

    @property
    def last_run(self) -> object:
        """When it was last started."""
        return self.attribute("last_triggered")

    @property
    def act(self) -> str:
        """A tap opens the script's screen."""
        return "run"

    @property
    def can_ask(self) -> bool:
        """The script's own screen is the question."""
        return False

    def details(self) -> dict[str, Any]:
        """With the seconds since the last run and the names of what is missing."""
        ago = max(-self.seconds_until(self.last_run), 0) if self.last_run else None
        missing = self.fields.missing(self.entity_id)
        return {**super().details(), "ago": ago, "miss": missing}

    @property
    def is_ready(self) -> bool:
        """Whether every required field has a default."""
        return not self.fields.missing(self.entity_id)

    def payload(self, data: dict[str, Any]) -> dict[str, Any]:
        """With the defaults of the fields."""
        payload = super().payload(data)
        defaults = self.fields.defaults(self.entity_id)
        if defaults:
            payload["variables"] = defaults
        return payload
