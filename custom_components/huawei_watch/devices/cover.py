"""Blinds, curtains, doors and gates."""

from __future__ import annotations

from typing import Any

from homeassistant.components.cover import CoverEntityFeature

from .device import TonedDevice

BUTTONS = CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE | CoverEntityFeature.STOP


class Cover(TonedDevice):
    """Something that opens and closes."""

    DOMAINS = ("cover",)
    ACTIONS = {
        "open_cover": (),
        "close_cover": (),
        "stop_cover": (),
        "set_cover_position": ("position",),
    }
    # Some covers answer only when they have stopped moving: the watch must be able to say stop.
    CALL_WAIT = 1.0
    # A tap moves these at once. Everything else is a door: the watch asks first.
    BLINDS = ("awning", "blind", "curtain", "shade", "shutter", "window")

    @property
    def is_closed(self) -> bool:
        """Whether it is closed."""
        return self.state == "closed"

    @property
    def is_moving(self) -> bool:
        """Whether it is on its way."""
        return self.state in ("opening", "closing")

    @property
    def is_door(self) -> bool:
        """Whether somebody could come in."""
        return self.device_class not in self.BLINDS

    @property
    def is_sideways(self) -> bool:
        """Home Assistant has no class for vertical blinds: they have that of a curtain."""
        return self.device_class == "curtain"

    @property
    def has_position(self) -> bool:
        """Whether it can stop anywhere."""
        return self.can(CoverEntityFeature.SET_POSITION)

    def can(self, feature: CoverEntityFeature) -> bool:
        """Whether it can do this, or one of these."""
        return bool(self.features & feature)

    @property
    def tone(self) -> str:
        """A color unless it is closed."""
        return "" if self.is_closed else "purple"

    @property
    def text(self) -> str:
        """The position while it stands still, or the state."""
        position = self.number_of("current_position")
        if self.has_position and not self.is_moving and position is not None:
            return f"{round(position)} %"
        return self.translated()

    @property
    def act(self) -> str:
        """A tap stops it, or opens or closes it, as far as it can."""
        if self.is_moving:
            return "stop" if self.can(CoverEntityFeature.STOP) else "none"
        way = CoverEntityFeature.OPEN if self.is_closed else CoverEntityFeature.CLOSE
        if not self.can(way):
            return "info"
        return "door" if self.is_door else "cover"

    @property
    def can_ask(self) -> bool:
        """A tap moves a blind at once; a door has its own screen."""
        return not self.is_door

    @property
    def detail(self) -> str:
        """A bar for the position, or buttons."""
        if self.has_position:
            return "bar"
        return "cover" if self.can(BUTTONS) else ""

    def details(self) -> dict[str, Any]:
        """With whether it is a door, which only counts while it is there."""
        return {**super().details(), "door": int(self.is_door and not self.is_gone)}
