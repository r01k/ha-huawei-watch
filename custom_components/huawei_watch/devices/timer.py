"""Timers."""

from __future__ import annotations

from typing import Any

from .device import TonedDevice


class Timer(TonedDevice):
    """A timer."""

    DOMAINS = ("timer",)
    ACTIONS = {"start": ("duration",), "pause": (), "cancel": ()}

    @property
    def tone(self) -> str:
        """A color while it runs."""
        return "amber" if self.state == "active" else ""

    @property
    def text(self) -> str:
        """Nothing: the watch counts the seconds itself."""
        return ""

    @property
    def act(self) -> str:
        """A tap opens the timer's screen."""
        return "timer"

    @property
    def left(self) -> int:
        """The seconds that are left, 0 when it isn't started."""
        if self.state == "active":
            return max(self.seconds_until(self.attribute("finishes_at")), 0)
        if self.state == "paused":
            return self._seconds("remaining") or 0
        return 0

    def details(self) -> dict[str, Any]:
        """With the seconds that it runs, and that a start may come with others."""
        details = {**super().details(), "set": 1}
        duration = self._seconds("duration")
        if duration is not None:
            details["dur"] = duration
        return details

    def _seconds(self, name: str) -> int | None:
        """The seconds of an attribute like 0:05:00, None when it isn't one."""
        try:
            hours, minutes, seconds = str(self.attribute(name)).split(":")
            return int(hours) * 3600 + int(minutes) * 60 + round(float(seconds))
        except (ValueError, OverflowError):
            return None
