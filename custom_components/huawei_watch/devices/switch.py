"""What is on or off: switches, and those with a level."""

from __future__ import annotations

from typing import Any

from homeassistant.components.fan import FanEntityFeature

from .device import TonedDevice


class Switch(TonedDevice):
    """On or off."""

    DOMAINS = ("switch", "input_boolean", "automation", "siren", "humidifier")
    ACTIONS = {"turn_on": (), "turn_off": ()}
    TONE_ON = "amber"

    @property
    def is_on(self) -> bool:
        """Whether it is on."""
        return self.state == "on"

    @property
    def tone(self) -> str:
        """A color while it is on."""
        return self.TONE_ON if self.is_on else ""

    @property
    def text(self) -> str:
        """On or Off."""
        return self.translated()

    @property
    def act(self) -> str:
        """A tap switches it."""
        return "switch"

    @property
    def can_ask(self) -> bool:
        """A tap switches it at once."""
        return True


class Group(Switch):
    """A group of the old kind. Its members decide its states: only On and Off can be switched."""

    DOMAINS = ("group",)
    CALL_DOMAIN = "homeassistant"

    @property
    def act(self) -> str:
        """A tap switches it if it can be switched."""
        return super().act if self.state in ("on", "off") else "info"

    @property
    def is_active(self) -> bool:
        """By the states of its members' kind."""
        return self.state in ("on", "home", "open")


class Dimmer(Switch):
    """A switch that may have a level."""

    DOMAINS = ()

    @property
    def has_level(self) -> bool:
        """Whether this one can be dimmed or slowed down."""
        raise NotImplementedError

    @property
    def level(self) -> int | None:
        """The level in percent, None while it isn't known."""
        raise NotImplementedError

    @property
    def text(self) -> str:
        """The level while it is on."""
        if self.is_on and self.has_level and self.level is not None:
            return f"{self.level} %"
        return super().text

    @property
    def detail(self) -> str:
        """A bar for the level."""
        return "bar" if self.has_level else ""


class Light(Dimmer):
    """A light."""

    DOMAINS = ("light",)
    ACTIONS = {"turn_on": ("brightness_pct",), "turn_off": ()}
    FULL = 255

    @property
    def has_level(self) -> bool:
        """Any color mode but on and off comes with a brightness."""
        modes = self.attribute("supported_color_modes") or []
        return any(mode not in ("onoff", "unknown") for mode in modes)

    @property
    def level(self) -> int:
        """The brightness."""
        return round(self.whole_of("brightness") * 100 / self.FULL)

    def details(self) -> dict[str, Any]:
        """With the brightness, if there is one."""
        brightness = self.number_of("brightness")
        percent = None if brightness is None else round(brightness * 100 / self.FULL)
        return {**super().details(), "bri": percent}


class Fan(Dimmer):
    """A fan."""

    DOMAINS = ("fan",)
    ACTIONS = {"turn_on": (), "turn_off": (), "set_percentage": ("percentage",)}
    DETAILS = {**Dimmer.DETAILS, "step": "percentage_step"}
    TONE_ON = "cyan"

    @property
    def has_level(self) -> bool:
        """Whether it has speeds."""
        return bool(self.features & FanEntityFeature.SET_SPEED)

    @property
    def level(self) -> int | None:
        """The speed."""
        speed = self.number_of("percentage")
        return None if speed is None else round(speed)
