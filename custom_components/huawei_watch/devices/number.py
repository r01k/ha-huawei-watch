"""Numbers that can be set."""

from __future__ import annotations

from .device import Device


class NumberDevice(Device):
    """A number with a range and a step."""

    DOMAINS = ("number", "input_number")
    ACTIONS = {"set_value": ("value",)}

    @property
    def text(self) -> str:
        """The number with its unit. A whole one in whole steps has no decimals: 42.0 is 42."""
        step = self.number_of("step")
        is_whole = self.number is not None and self.number.is_integer()
        if is_whole and step is not None and float(step).is_integer():
            return self._with_unit(int(self.number))
        return self.measured()

    @property
    def act(self) -> str:
        """A tap opens the number's screen."""
        return "number"
