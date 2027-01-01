"""The kinds of devices that a tile can stand for.

They follow those of the watch app (app/js/MainAbility/common/devices). Group, Scene and the sensors
are only here: the app draws them by the `act` of their row.
"""

from __future__ import annotations

from typing import Any, Final

from homeassistant.core import HomeAssistant

from .choice import Choice
from .climate import Climate
from .cover import Cover
from .device import Device
from .lock import Lock
from .media_player import MediaPlayer
from .number import NumberDevice
from .press import Press, Scene, Script
from .sensor import BinarySensor, Sensor
from .switch import Fan, Group, Light, Switch
from .timer import Timer

__all__ = ["Device", "Devices"]


class Devices:
    """Makes the right kind of device of an entity."""

    KINDS: Final = (
        Switch,
        Group,
        Light,
        Fan,
        Cover,
        Lock,
        Climate,
        Press,
        Scene,
        Script,
        Timer,
        NumberDevice,
        Choice,
        MediaPlayer,
        Sensor,
        BinarySensor,
        Device,
    )
    BY_DOMAIN: Final = {domain: kind for kind in KINDS for domain in kind.DOMAINS}
    DOMAINS: Final = sorted(BY_DOMAIN)

    @classmethod
    def of(cls, hass: HomeAssistant, entity_id: str, look: dict[str, Any]) -> Device:
        """The device of an entity, as it is now. It can be one that has no state."""
        kind = cls.BY_DOMAIN.get(entity_id.split(".")[0], Device)
        return kind(hass, entity_id, look)
