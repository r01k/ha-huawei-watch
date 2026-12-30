"""Sensors."""

from __future__ import annotations

from homeassistant.components.sensor import async_rounded_state

from .device import Device, TonedDevice


class Sensor(Device):
    """A sensor."""

    DOMAINS = ("sensor",)

    def measured(self) -> str:
        """The state with its unit, and with the decimals that a person chose for it."""
        return self._with_unit(async_rounded_state(self._hass, self.entity_id, self._state))

    @property
    def battery(self) -> float | None:
        """The level of a battery."""
        return self.number if self.device_class == "battery" else None


class BinarySensor(TonedDevice):
    """A sensor of something that is or isn't so."""

    DOMAINS = ("binary_sensor",)

    @property
    def tone(self) -> str:
        """A color while it is so."""
        return "amber" if self.state == "on" else ""

    @property
    def text(self) -> str:
        """The state: Open, Detected, On."""
        return self.translated()
