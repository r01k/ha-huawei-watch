"""Lists of options."""

from __future__ import annotations

from .device import Device


class Choice(Device):
    """One of several options."""

    DOMAINS = ("select", "input_select")
    ACTIONS = {"select_option": ("option",)}

    @property
    def text(self) -> str:
        """The option, as the list on the watch has it."""
        return self.state

    @property
    def act(self) -> str:
        """A tap opens the list."""
        return "select"

    @property
    def options(self) -> list[str]:
        """The options."""
        options = self.attribute("options")
        return list(options) if isinstance(options, (list, tuple)) else []
