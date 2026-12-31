"""Blinds, curtains, doors and gates."""

from __future__ import annotations

from collections.abc import Coroutine
from typing import Any

from homeassistant.components.cover import CoverEntityFeature
from homeassistant.const import STATE_UNKNOWN
from homeassistant.core import Context

from .device import TonedDevice

BUTTONS = CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE | CoverEntityFeature.STOP
# What the slats can do, and the same for the cover as a whole.
TILT_FEATURES = {
    CoverEntityFeature.OPEN_TILT: CoverEntityFeature.OPEN,
    CoverEntityFeature.CLOSE_TILT: CoverEntityFeature.CLOSE,
    CoverEntityFeature.SET_TILT_POSITION: CoverEntityFeature.SET_POSITION,
    CoverEntityFeature.STOP_TILT: CoverEntityFeature.STOP,
}
# Where the slats are open and closed when the cover doesn't say it: as in Home Assistant, whose
# versions before 2026.12 never do.
OPEN_TILT = 100
CLOSED_TILTS = (0,)


class Cover(TonedDevice):
    """Something that opens and closes. When only its slats turn, that is what opens and closes."""

    DOMAINS = ("cover",)
    ACTIONS = {
        "open_cover": (),
        "close_cover": (),
        "stop_cover": (),
        "set_cover_position": ("position",),
        "set_cover_tilt_position": ("tilt_position",),
    }
    # What these do on a cover that only tilts.
    TILT_SERVICES = {
        "open_cover": "open_cover_tilt",
        "close_cover": "close_cover_tilt",
        "stop_cover": "stop_cover_tilt",
    }
    # Some covers answer only when they have stopped moving: the watch must be able to say stop.
    CALL_WAIT = 1.0
    # A tap moves these at once. Everything else is a door: the watch asks first.
    BLINDS = ("awning", "blind", "curtain", "shade", "shutter", "window")

    @property
    def tilt_features(self) -> int:
        """What the slats can do, in the bits of the cover as a whole."""
        found = super().features
        return sum(bit for tilt, bit in TILT_FEATURES.items() if found & tilt)

    @property
    def is_tilt_only(self) -> bool:
        """Whether it has slats that turn, and nothing else moves."""
        is_moved = super().features & (BUTTONS | CoverEntityFeature.SET_POSITION)
        return not is_moved and self.tilt_features != 0

    @property
    def features(self) -> int:
        """Those of the slats when nothing else moves."""
        return self.tilt_features if self.is_tilt_only else super().features

    @property
    def closed_tilts(self) -> list[int]:
        """Where the slats are closed: at one end, or at both."""
        closed = self.attribute("closed_tilt_positions")
        return list(closed) if closed and isinstance(closed, (list, tuple)) else list(CLOSED_TILTS)

    @property
    def state(self) -> str:
        """Some covers that only tilt never say whether they are open: their slats tell it."""
        state = super().state
        tilt = self.number_of("current_tilt_position")
        if state != STATE_UNKNOWN or tilt is None or not self.is_tilt_only:
            return state
        return "closed" if round(tilt) in self.closed_tilts else "open"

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
        position = None if self.is_tilt_only else self.number_of("current_position")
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
        """With whether it is a door, which only counts while it is there, and with its slats."""
        details = {**super().details(), "door": int(self.is_door and not self.is_gone)}
        if self.is_tilt_only:
            details["tilt"] = self._tilt()
            # Watch apps before 1.3.0-beta.11 take 100 for open: they get the buttons alone.
            details["feat"] = self.features & BUTTONS
            details["pos"] = None
        return details

    def _tilt(self) -> dict[str, Any]:
        """The slats: what they can do, where they are, and where they are open and closed."""
        opens_at = self.number_of("open_tilt_position")
        return {
            "feat": self.tilt_features,
            "pos": self.number_of("current_tilt_position"),
            "open": OPEN_TILT if opens_at is None else opens_at,
            "shut": self.closed_tilts,
        }

    def call(
        self, service: str, data: dict[str, Any], context: Context
    ) -> Coroutine[Any, Any, Any]:
        """Open, close and stop mean the slats when nothing else moves."""
        if self.is_tilt_only:
            service = self.TILT_SERVICES.get(service, service)
        return super().call(service, data, context)
