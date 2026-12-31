"""The icon and the color of a tile, by what the watch app can show."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from . import basic_look, ha_look
from .devices import Device
from .icons import EntityIcons


class Style:
    """The icons that every watch app has. The app colors a tile by its tone, so only a color
    that a person gave to it is sent."""

    # Bytes of tile text at which no more rows are added.
    TEXT_BYTES = 5200

    def icon(self, device: Device) -> str:
        """The icon on the screens of the device."""
        return self._first(basic_look.ICONS, device.keys) or basic_look.FALLBACK

    def tile_icon(self, device: Device) -> str:
        """The icon on its tile."""
        return self.icon(device)

    def color(self, device: Device) -> str:
        """The color of its tile, '' when the tone says it."""
        return device.hue if device.is_lit else ""

    def row(self, device: Device) -> list[Any]:
        """The row of a tile. The color is only there when there is one."""
        row = [device.entity_id, device.name, self.tile_icon(device), *device.tile().values()]
        color = self.color(device)
        if color:
            row.append(color)
        return row

    def details(self, device: Device) -> dict[str, Any]:
        """The details of a device with its name, icon and colors."""
        details = {
            "id": device.entity_id,
            "name": device.name,
            "icon": self.icon(device),
            **device.details(),
        }
        color = self.color(device)
        if color:
            details["color"] = color
        if device.hue:
            details["hue"] = device.hue
        return details

    @staticmethod
    def _first(table: dict[str, str], keys: Iterable[str]) -> str:
        """What a table has for the first of these keys that it knows, '' for none."""
        return next((table[key] for key in keys if key in table), "")


class HaStyle(Style):
    """The colors of Home Assistant's own tile cards (ha_look.py)."""

    # The least level of a battery for a color.
    BATTERY_COLORS = ((70, ha_look.GREEN), (30, ha_look.ORANGE))

    def color(self, device: Device) -> str:
        """The person's color, or Home Assistant's."""
        return super().color(device) or self._ha_color(device)

    def _ha_color(self, device: Device) -> str:
        if device.is_gone:
            return ""
        if device.battery is not None:
            return self._battery_color(device.battery)
        exact, _, state, domain = device.keys
        keys = [exact, state]
        if device.is_lit:
            keys.append(domain)
        return self._first(ha_look.COLORS, keys)

    def _battery_color(self, level: float) -> str:
        for least, color in self.BATTERY_COLORS:
            if level >= least:
                return color
        return ha_look.RED


class EntityStyle(HaStyle):
    """With the icon that the entity has in Home Assistant, for an app that asks for the shapes."""

    # The names of the icons are longer.
    TEXT_BYTES = 6000

    def __init__(self, icons: EntityIcons) -> None:
        self._icons = icons

    def tile_icon(self, device: Device) -> str:
        """The icon of the entity."""
        return self._icons.name(device)

    def row(self, device: Device) -> list[Any]:
        """Behind the color: 1 for one that moves sideways, which no icon tells any more, then 1 for
        a tile without its name. The name itself is there for the other screens."""
        row = super().row(device)
        if device.is_sideways or device.is_unnamed:
            row = [*row, ""][:10] + [int(device.is_sideways)]
        if device.is_unnamed:
            row.append(1)
        return row

    def details(self, device: Device) -> dict[str, Any]:
        """With the icon of the tile: `icon` is for the screens."""
        details = {**super().details(device), "tile": self.tile_icon(device)}
        if device.is_sideways:
            details["side"] = 1
        if device.is_unnamed:
            details["unnamed"] = 1
        return details
