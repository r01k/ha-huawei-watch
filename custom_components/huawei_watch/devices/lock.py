"""Locks."""

from __future__ import annotations

from .device import Device


class Lock(Device):
    """A lock."""

    DOMAINS = ("lock",)
    ACTIONS = {"lock": (), "unlock": ()}

    @property
    def tone(self) -> str:
        """Green only when it is surely locked."""
        return "green" if self.state == "locked" else "red"

    @property
    def text(self) -> str:
        """The state."""
        return self.translated()

    @property
    def act(self) -> str:
        """A tap opens the lock's screen."""
        return "lock"

    @property
    def is_active(self) -> bool:
        """Never: green and red mean something, so no other color takes their place."""
        return False
