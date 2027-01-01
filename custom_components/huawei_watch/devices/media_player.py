"""Speakers, TVs and other media players."""

from __future__ import annotations

from collections.abc import Coroutine
from typing import Any, Final
from urllib.parse import unquote

from homeassistant.components.media_player import MediaPlayerEntityFeature as Feature
from homeassistant.const import ATTR_ASSUMED_STATE, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Context

from .device import Device

TITLE_LENGTH = 40
# The services that the watch may ask for several times in one call, and how many times at most.
STEPPED = ("media_previous_track", "media_next_track", "volume_up", "volume_down")
MOST_STEPS = 20
# A signed address of Home Assistant's own media ends with this.
SIGNATURE = "?authSig="


class MediaPlayer(Device):
    """A media player. Which buttons its screen has is decided here, by the rules of Home
    Assistant's own dialog (computeMediaControls); the watch only draws them."""

    DOMAINS = ("media_player",)
    ACTIONS = {
        "turn_on": (),
        "turn_off": (),
        "media_play": (),
        "media_pause": (),
        "media_stop": (),
        "media_previous_track": ("steps",),
        "media_next_track": ("steps",),
        "volume_up": ("steps",),
        "volume_down": ("steps",),
        "volume_set": ("volume_level",),
        "volume_mute": ("is_volume_muted",),
    }
    # The states in which it plays nothing and can only be turned on.
    OFF_STATES: Final = ("off", "standby", STATE_UNKNOWN, STATE_UNAVAILABLE)
    # What one button does next: the first of these that the player can do.
    PLAYING: Final = {
        "playing": ("pause", "stop"),
        "buffering": ("pause", "play", "stop"),
        "paused": ("play", "stop"),
        "idle": ("play",),
        "on": ("play",),
    }
    FEATURES: Final = {
        "prev": Feature.PREVIOUS_TRACK,
        "play": Feature.PLAY,
        "pause": Feature.PAUSE,
        "stop": Feature.STOP,
        "next": Feature.NEXT_TRACK,
        "on": Feature.TURN_ON,
        "off": Feature.TURN_OFF,
    }

    @property
    def is_gone(self) -> bool:
        """Unknown is a state of its own, as in Home Assistant: it can be turned on."""
        return self.state == STATE_UNAVAILABLE or not self.is_here

    @property
    def text(self) -> str:
        """The state. Home Assistant has no translation for this one here."""
        return "Unknown" if self.state == STATE_UNKNOWN else self.translated()

    @property
    def is_active(self) -> bool:
        """Turned on."""
        return self.state not in self.OFF_STATES

    @property
    def is_assumed(self) -> bool:
        """Home Assistant can't read its state."""
        return self.attribute(ATTR_ASSUMED_STATE) is True

    @property
    def detail(self) -> str:
        """A screen with buttons, if there is one to press. The act stays that of a device that is
        only shown: older watch apps show it as such."""
        return "media" if any(self.buttons) else ""

    def can(self, feature: Feature) -> bool:
        """Whether it can do this."""
        return bool(self.features & feature)

    # The buttons, by the names that the watch has for them. A gray one starts with "-".

    @property
    def buttons(self) -> list[list[str]]:
        """What is played, the volume, and power."""
        if self.is_gone:
            return [[], [], []]
        if self.is_assumed:
            # The watch has room for two of them in the middle.
            middle = self._supported("play", "pause", "stop")[:2]
            return [
                [*self._supported("prev"), *middle, *self._supported("next")],
                self._volume_buttons(),
                self._supported("on", "off"),
            ]
        if not self.is_active:
            return [[], [], self._supported("on")]
        return [self._play_buttons(), self._volume_buttons(), self._supported("off")]

    def _supported(self, *names: str) -> list[str]:
        return [name for name in names if self.can(self.FEATURES[name])]

    def _play_buttons(self) -> list[str]:
        skip = "" if self.state in ("playing", "paused") else "-"
        middle = "-" if self.state == "buffering" else ""
        return [
            *(skip + name for name in self._supported("prev")),
            *(middle + name for name in self._supported(*self.PLAYING.get(self.state, ()))[:1]),
            *(skip + name for name in self._supported("next")),
        ]

    def _volume_buttons(self) -> list[str]:
        """Without a way to change the volume there is no mute either, as on the tile card."""
        if self.can(Feature.VOLUME_SET):
            level = ["bar"]
        elif self.can(Feature.VOLUME_STEP):
            level = ["down", "up"]
        else:
            return []
        if not self.can(Feature.VOLUME_MUTE):
            return level
        return ["unmute" if self.attribute("is_volume_muted") is True else "mute", *level]

    # What is playing.

    @property
    def title(self) -> str:
        """One line about what is playing, '' without one."""
        if not self.is_active:
            return ""
        title = self._clean(self.attribute("media_title")) or self._description()
        return "".join(c for c in title if c.isprintable()).strip()[:TITLE_LENGTH]

    @staticmethod
    def _clean(title: object) -> str:
        """An address is no title: the name of its file is."""
        text = str(title or "").split(SIGNATURE)[0]
        return unquote(text.split("/")[-1]) if text.startswith("http") else text

    def _description(self) -> str:
        """What Home Assistant shows beside the title (computeMediaDescription)."""
        names = {
            "music": ("media_artist",),
            "image": ("media_artist",),
            "playlist": ("media_playlist", "media_artist"),
            "tvshow": ("media_series_title",),
            "channel": ("media_channel",),
        }
        kind = str(self.attribute("media_content_type"))
        found = (self.attribute(name) for name in names.get(kind, ("app_name",)))
        text = str(next(filter(None, found), ""))
        season = self.attribute("media_season")
        episode = self.attribute("media_episode")
        if kind != "tvshow" or not text or not season:
            return text
        return f"{text} S{season}" + (f"E{episode}" if episode else "")

    def details(self) -> dict[str, Any]:
        """With the buttons, the volume and the title, as far as they are known."""
        details = {**super().details(), "keys": self.buttons}
        level = self.number_of("volume_level")
        muted = self.attribute("is_volume_muted")
        if level is not None:
            details["vol"] = round(min(max(level, 0), 1) * 100)
        if isinstance(muted, bool):
            details["muted"] = int(muted)
        if self.title:
            details["title"] = self.title
        if self.is_assumed:
            details["assumed"] = 1
        return details

    # What the watch may do with it.

    @classmethod
    def allows(cls, service: str, data: dict[str, Any]) -> bool:
        """Also whether the number of steps is one."""
        steps = data.get("steps", 1)
        is_number = isinstance(steps, int) and not isinstance(steps, bool)
        return super().allows(service, data) and is_number and 1 <= steps <= MOST_STEPS

    def call(
        self, service: str, data: dict[str, Any], context: Context
    ) -> Coroutine[Any, Any, Any]:
        """Home Assistant has no service for several steps."""
        if service not in STEPPED:
            return super().call(service, data, context)
        return self._steps(service, data.get("steps", 1), context)

    async def _steps(self, service: str, count: int, context: Context) -> None:
        for _ in range(count):
            await super().call(service, {}, context)
