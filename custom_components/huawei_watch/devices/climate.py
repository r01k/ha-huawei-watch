"""Thermostats."""

from __future__ import annotations

from typing import Any

from .device import TonedDevice


class Climate(TonedDevice):
    """A thermostat or an air conditioner."""

    DOMAINS = ("climate",)
    ACTIONS = {
        "set_temperature": ("temperature", "target_temp_low", "target_temp_high", "hvac_mode"),
        "set_hvac_mode": ("hvac_mode",),
    }
    DETAILS = {
        **TonedDevice.DETAILS,
        "step": "target_temp_step",
        "min": "min_temp",
        "max": "max_temp",
    }

    @property
    def unit(self) -> str:
        """The unit of the system: a thermostat's temperatures are always in it."""
        return self._hass.config.units.temperature_unit

    @property
    def tone(self) -> str:
        """A color unless it is off."""
        return "" if self.state == "off" else "orange"

    @property
    def text(self) -> str:
        """The temperature of the room without zeros at the end, or the state."""
        current = self.number_of("current_temperature")
        if current is None:
            return self.translated()
        current = round(float(current), 2)
        shown = int(current) if current.is_integer() else current
        return f"{shown} {self.unit}"

    @property
    def act(self) -> str:
        """A tap opens the thermostat's screen."""
        return "climate"

    def details(self) -> dict[str, Any]:
        """With the unit of its temperatures."""
        return {**super().details(), "unit": self.unit}
