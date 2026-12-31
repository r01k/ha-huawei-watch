"""The base of every device: what the watch is told of an entity, and what it may call."""

from __future__ import annotations

import math
from collections.abc import Coroutine
from datetime import datetime
from functools import cached_property
from numbers import Real
from typing import Any, ClassVar

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Context, HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.translation import async_translate_state
from homeassistant.util import dt as dt_util

from ..looks import NAME_LENGTH

TEXT_LENGTH = 18
# The states in which a device without a tone of its own has a gray tile.
IDLE_STATES = ("off", "not_home", "standby", "below_horizon")


class Device:
    """One entity as it is now. This class itself is one that is only shown; every other kind
    overrides what is different for it."""

    # The domains of this kind (Devices.of).
    DOMAINS: ClassVar[tuple[str, ...]] = (
        "input_text",
        "text",
        "sun",
        "weather",
        "person",
        "device_tracker",
        "media_player",
        "update",
    )
    # What the watch may call: service -> data fields.
    ACTIONS: ClassVar[dict[str, tuple[str, ...]]] = {}
    # The domain of these services, where it isn't that of the entity.
    CALL_DOMAIN: ClassVar[str] = ""
    # How many seconds the watch waits for a call.
    CALL_WAIT: ClassVar[float] = 8.0
    # The details that are attributes of the entity: key -> attribute.
    DETAILS: ClassVar[dict[str, str]] = {
        "pct": "percentage",
        "pos": "current_position",
        "cur": "current_temperature",
        "tgt": "temperature",
        "low": "target_temp_low",
        "high": "target_temp_high",
        "step": "step",
        "min": "min",
        "max": "max",
        "modes": "hvac_modes",
        "hvac": "hvac_action",
        "unit": "unit_of_measurement",
        "opts": "options",
    }

    def __init__(self, hass: HomeAssistant, entity_id: str, look: dict[str, Any]) -> None:
        """look: the name and color that a person gave to the tile, if any (looks.py)."""
        found = hass.states.get(entity_id)
        self._hass = hass
        self._look = look
        self._state = found or State(entity_id, STATE_UNKNOWN)
        self.entity_id = entity_id
        self.domain = self._state.domain
        self.is_here = found is not None

    # What the entity says.

    @property
    def state(self) -> str:
        """The state as Home Assistant has it."""
        return self._state.state

    @property
    def device_class(self) -> str:
        """The device class, '' without one."""
        return self.attribute("device_class") or ""

    @property
    def features(self) -> int:
        """The bits of what the entity can do."""
        return self.whole_of("supported_features")

    @property
    def is_gone(self) -> bool:
        """No state to show."""
        return self.state in (STATE_UNAVAILABLE, STATE_UNKNOWN)

    @property
    def number(self) -> float | None:
        """The state as a number, None when it isn't one."""
        try:
            number = float(self.state)
        except ValueError:
            return None
        return number if math.isfinite(number) else None

    def attribute(self, name: str) -> Any:
        """An attribute of the entity, None without it."""
        return self._state.attributes.get(name)

    def number_of(self, name: str) -> Any:
        """An attribute that is a number, None when it isn't one."""
        value = self.attribute(name)
        return value if isinstance(value, Real) and math.isfinite(value) else None

    def whole_of(self, name: str) -> int:
        """An attribute as a whole number, also from a text, 0 when it isn't one."""
        try:
            return int(float(self.attribute(name)))
        except (TypeError, ValueError, OverflowError):
            return 0

    def translated(self) -> str:
        """The state in the words of Home Assistant's language."""
        entry = er.async_get(self._hass).async_get(self.entity_id)
        return async_translate_state(
            self._hass,
            self.state,
            self.domain,
            entry.platform if entry else None,
            entry.translation_key if entry else None,
            self.device_class or None,
        )

    def measured(self) -> str:
        """The state with its unit."""
        return self._with_unit(self.state)

    def _with_unit(self, value: object) -> str:
        unit = self.attribute("unit_of_measurement")
        return f"{value} {unit}" if unit else str(value)

    @staticmethod
    def timestamp(moment: object) -> float:
        """The seconds of a date and time, 0 when it isn't one."""
        try:
            if not isinstance(moment, datetime):
                moment = dt_util.parse_datetime(str(moment))
            return moment.timestamp() if moment else 0
        except (ValueError, OverflowError):
            # Written like one, but no such day.
            return 0

    @classmethod
    def seconds_until(cls, moment: object) -> int:
        """How far away a date and time is, negative when it is past."""
        return round(cls.timestamp(moment) - dt_util.utcnow().timestamp())

    # What its tile shows.

    @property
    def name(self) -> str:
        """The name on the tile."""
        name = self._look.get("name") or self.attribute("friendly_name") or self.entity_id
        return str(name)[:NAME_LENGTH]

    @property
    def is_unnamed(self) -> bool:
        """Its tile shows no name."""
        return self._look.get("unnamed") is True

    @property
    def hue(self) -> str:
        """The color that a person gave to the tile, '' without one."""
        return self._look.get("color", "")

    @property
    def tone(self) -> str:
        """The name of the tile's color, '' for a gray one."""
        return ""

    @property
    def text(self) -> str:
        """The second line of the tile."""
        return self.translated() if self.number is None else self.measured()

    @property
    def act(self) -> str:
        """What a tap does."""
        return "info"

    @property
    def can_ask(self) -> bool:
        """Whether a tap does something at once, so that the tile can be told to ask first. Also
        while the entity is unavailable."""
        return False

    @property
    def detail(self) -> str:
        """The control that a tap on the right side opens."""
        return ""

    @property
    def options(self) -> list[str]:
        """What a tap on the tile lets one choose from."""
        return []

    @property
    def shown_state(self) -> str:
        """The state by which the watch notices that something happened."""
        return self.state

    @property
    def left(self) -> int:
        """The seconds that are left of a timer."""
        return 0

    @property
    def battery(self) -> float | None:
        """The level of a battery, None for everything else."""
        return None

    @property
    def is_sideways(self) -> bool:
        """Whether it moves from side to side."""
        return False

    @property
    def is_active(self) -> bool:
        """On, open, playing: whatever Home Assistant shows in a color."""
        return self.state not in IDLE_STATES

    @property
    def is_lit(self) -> bool:
        """The tile has a color."""
        return self.is_active and not self.is_gone

    @cached_property
    def keys(self) -> list[str]:
        """The keys of this device in the tables of icons and colors, most exact first."""
        kind = f"{self.domain}/{self.device_class}"
        return [f"{kind}:{self.state}", kind, f"{self.domain}:{self.state}", self.domain]

    def tile(self) -> dict[str, Any]:
        """The fields of a row after the icon, in their order."""
        if self.is_gone:
            return {
                "tone": "off",
                "text": "Unavailable",
                "act": "none",
                "detail": "",
                "state": self.state,
                "left": 0,
            }
        return {
            "tone": self.tone,
            "text": self.text[:TEXT_LENGTH],
            "act": self.act,
            "detail": self.detail,
            "state": self.shown_state,
            "left": self.left,
        }

    # What its screen shows.

    def details(self) -> dict[str, Any]:
        """Everything that the screens of the watch need, beside the name and the icon."""
        age = -self.seconds_until(self._state.last_changed) if self.is_here else None
        return {
            **self.tile(),
            "raw": self.state,
            "val": self.state,
            "here": self.is_here,
            "bri": None,
            "feat": self.features,
            "age": age,
            **{key: self.attribute(name) for key, name in self.DETAILS.items()},
        }

    # What the watch may do with it.

    @classmethod
    def allows(cls, service: str, data: dict[str, Any]) -> bool:
        """Whether the watch may call this service with these fields."""
        fields = cls.ACTIONS.get(service)
        return fields is not None and set(data) <= set(fields)

    @property
    def is_ready(self) -> bool:
        """Nothing is missing that a call needs."""
        return True

    def payload(self, data: dict[str, Any]) -> dict[str, Any]:
        """The data of a call. The entity is set here, so the watch can reach nothing else."""
        return {**data, "entity_id": self.entity_id}

    def call(
        self, service: str, data: dict[str, Any], context: Context
    ) -> Coroutine[Any, Any, Any]:
        """The call of one of the ACTIONS, to be awaited."""
        return self._hass.services.async_call(
            self.CALL_DOMAIN or self.domain,
            service,
            self.payload(data),
            blocking=True,
            context=context,
        )


class TonedDevice(Device):
    """A device whose tile is lit exactly while it has a tone."""

    DOMAINS = ()

    @property
    def is_active(self) -> bool:
        """The tone says it."""
        return self.tone != ""
