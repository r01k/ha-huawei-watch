"""The icon that an entity has in Home Assistant, and its shape for the watch."""

from __future__ import annotations

from collections.abc import Callable, Iterable
import json
import logging
from pathlib import Path
from typing import Any, Final

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.icon import async_get_icons

from .devices import Device
from .raster import PathRaster

_LOGGER = logging.getLogger(__name__)

PREFIX: Final = "mdi:"
NAME_LENGTH: Final = 64
# What Home Assistant shows for an entity whose integration names no icon: for these domains, and
# for every other one (FALLBACK_DOMAIN_ICONS and DEFAULT_DOMAIN_ICON in the frontend).
DOMAIN_ICONS: Final = {
    "group": "google-circles-communities",
    "input_button": "button-pointer",
    "input_number": "ray-vertex",
    "input_select": "format-list-bulleted",
    "input_text": "form-textbox",
    "timer": "timer-outline",
}
FALLBACK: Final = "bookmark"


def is_name(name: object) -> bool:
    """Whether this is a name as Material Design Icons have them."""
    return (
        isinstance(name, str)
        and 0 < len(name) <= NAME_LENGTH
        and name.isascii()
        and all(char.islower() or char.isdigit() or char == "-" for char in name)
    )


class IconRules:
    """One entry of an icons.json: an icon for each state or for ranges of numbers, or one for all
    (getIconFromTranslations in the frontend's data/icons.ts)."""

    def __init__(self, rules: Any) -> None:
        self._rules = self._table(rules)
        self._states = self._table(self._rules.get("state"))
        self._range = self._table(self._rules.get("range"))

    @staticmethod
    def _table(found: Any) -> dict[str, Any]:
        return found if isinstance(found, dict) else {}

    def icon(self, device: Device) -> str:
        """The icon for the state of this device, '' for none."""
        return (
            self._states.get(device.state)
            or self._in_range(device.number)
            or self._rules.get("default", "")
        )

    def _in_range(self, number: float | None) -> str:
        """The icon of the highest step that the number reaches."""
        if number is None:
            return ""
        reached = [
            (float(step), icon)
            for step, icon in self._range.items()
            if self._is_number(step) and float(step) <= number
        ]
        return max(reached)[1] if reached else ""

    @staticmethod
    def _is_number(text: str) -> bool:
        try:
            float(text)
        except ValueError:
            return False
        return True


class EntityIcons:
    """Finds the icon of an entity in the order of Home Assistant's own pages (the frontend's
    ha-state-icon.ts and data/icons.ts, 20261125.4)."""

    BLUETOOTH: Final = ("bluetooth", "bluetooth_le")

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        # The icons.json of the integrations, by category and integration.
        self._files: dict[str, dict[str, Any]] = {"entity": {}, "entity_component": {}}
        # The icons that no icons.json has: those that depend on more than the state.
        self._fixed: dict[str, Callable[[Device], str]] = {
            "update": self._update,
            "device_tracker": self._tracker,
            "sun": self._sun,
        }

    async def prepare(self, entity_ids: Iterable[str]) -> None:
        """Load what name() needs for these entities; Home Assistant keeps it in memory."""
        registry = er.async_get(self._hass)
        for entity_id in entity_ids:
            await self._load("entity_component", entity_id.split(".")[0])
            entry = registry.async_get(entity_id)
            if entry and entry.translation_key:
                await self._load("entity", entry.platform)

    async def _load(self, category: str, integration: str) -> None:
        if integration in self._files[category]:
            return
        icons: dict[str, Any] = {}
        try:
            icons = await async_get_icons(self._hass, category, [integration])
        except Exception as error:  # noqa: BLE001  # a broken integration only loses its icons
            _LOGGER.debug("No icons of %s: %s", integration, type(error).__name__)
        self._files[category][integration] = icons.get(integration) or {}

    def name(self, device: Device) -> str:
        """The name of the icon, without "mdi:". Other icon sets live in the browser only: an
        entity with an icon of one shows what it would have without it."""
        chosen = self._plain(device.attribute("icon"))
        return (
            chosen
            or self._plain(self._from_platform(device))
            or self._plain(self._from_fixed(device))
            or self._plain(self._from_domain(device))
            or DOMAIN_ICONS.get(device.domain, FALLBACK)
        )

    @staticmethod
    def _plain(icon: object) -> str:
        """The name of an icon of Material Design Icons, '' for any other."""
        if not isinstance(icon, str) or not icon.startswith(PREFIX):
            return ""
        name = icon.removeprefix(PREFIX)
        return name if is_name(name) else ""

    def _from_platform(self, device: Device) -> str:
        """The icon that the integration of the entity gives to this very kind of entity."""
        entry = er.async_get(self._hass).async_get(device.entity_id)
        if entry is None or not entry.translation_key:
            return ""
        kinds = self._files["entity"].get(entry.platform, {}).get(device.domain, {})
        return IconRules(kinds.get(entry.translation_key)).icon(device)

    def _from_fixed(self, device: Device) -> str:
        rule = self._fixed.get(device.domain)
        return rule(device) if rule else ""

    def _from_domain(self, device: Device) -> str:
        """The icon of the device class, or of the domain."""
        classes = self._files["entity_component"].get(device.domain, {})
        return IconRules(classes.get(device.device_class) or classes.get("_")).icon(device)

    @staticmethod
    def _update(device: Device) -> str:
        if device.attribute("in_progress"):
            return "mdi:package-down"
        return "mdi:package-up" if device.state == "on" else "mdi:package"

    @classmethod
    def _tracker(cls, device: Device) -> str:
        source = device.attribute("source_type")
        is_home = device.state == "home"
        if source == "router":
            return "mdi:lan-connect" if is_home else "mdi:lan-disconnect"
        if source in cls.BLUETOOTH:
            return "mdi:bluetooth-connect" if is_home else "mdi:bluetooth"
        return "mdi:account-arrow-right" if device.state == "not_home" else "mdi:account"

    @staticmethod
    def _sun(device: Device) -> str:
        is_up = device.state == "above_horizon"
        return "mdi:white-balance-sunny" if is_up else "mdi:weather-night"


class IconShapes:
    """The shapes of the icons, from the files of Home Assistant's own frontend."""

    MOST_KEPT: Final = 300

    def __init__(self) -> None:
        self._folder: Path | None = None
        # (first name, file), sorted by the name; a file has the icons up to the next one's.
        self._parts: list[tuple[str, str]] = []
        self._kept: dict[str, str] = {}
        self._raster = PathRaster()

    @property
    def is_ready(self) -> bool:
        """Whether there are any shapes. If not, watches get the icons they carry themselves."""
        return bool(self._parts)

    def open(self) -> None:
        """Read which file has which icons. In the executor."""
        try:
            import hass_frontend  # noqa: PLC0415  # not there without the frontend

            folder = Path(hass_frontend.where()) / "static/mdi"
            listed = json.loads((folder / "iconMetadata.json").read_text(encoding="utf-8"))
            self._parts = sorted((part.get("start", ""), part["file"]) for part in listed["parts"])
            self._folder = folder
        except (ImportError, OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            _LOGGER.warning(
                "No icon shapes in the frontend (%s): the watch shows its own icons",
                type(error).__name__,
            )

    def texts(self, names: list[str]) -> dict[str, str]:
        """The pictures of these icons as text (raster.py). An unknown name has the picture of
        FALLBACK. In the executor."""
        return {name: self._text(name) for name in names}

    def _text(self, name: str) -> str:
        text = self._kept.get(name)
        if text is None:
            text = self._raster.text(self._path(name) or self._path(FALLBACK))
            if len(self._kept) >= self.MOST_KEPT:
                self._kept.clear()
            self._kept[name] = text
        return text

    def _path(self, name: str) -> str:
        """The SVG path of an icon, '' for none."""
        files = [file for start, file in self._parts if start <= name]
        if self._folder is None or not files:
            return ""
        paths = json.loads((self._folder / f"{files[-1]}.json").read_text(encoding="utf-8"))
        path = paths.get(name, "")
        return path if isinstance(path, str) else ""
