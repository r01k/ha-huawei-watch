"""What a watch tells about itself: when it was last seen, and the version of its app."""

from __future__ import annotations

from abc import abstractmethod
from datetime import datetime
import re
from typing import Any, Final

from homeassistant.components.sensor import RestoreSensor, SensorDeviceClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .watch import Watch


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[Watch],
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors of one watch."""
    async_add_entities([LastSeenSensor(entry), AppVersionSensor(entry)])


class WatchSensor(RestoreSensor):
    """Something that the requests of a watch tell. It stays when the watch is away."""

    # The name in the translations and the icons, and the end of the unique id.
    KEY: str

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, entry: ConfigEntry[Watch]) -> None:
        self._watch = entry.runtime_data
        self._attr_translation_key = self.KEY
        self._attr_unique_id = f"{entry.entry_id}_{self.KEY}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    async def async_added_to_hass(self) -> None:
        """Go on with the value from before a restart, and listen to the watch."""
        await super().async_added_to_hass()
        restored = await self.async_get_last_sensor_data()
        if restored is not None and self._is_valid(restored.native_value):
            self._attr_native_value = restored.native_value
        self.async_on_remove(self._watch.listen(self._heard))

    @abstractmethod
    def _is_valid(self, value: object) -> bool:
        """Whether this can be a value of the sensor."""

    @abstractmethod
    @callback
    def _heard(self, body: dict[str, Any]) -> None:
        """The watch sent a request."""


class LastSeenSensor(WatchSensor):
    """The time of the last request of a watch."""

    KEY = "last_seen"
    # The app asks every 5 s while it is open. Each new time is a row in the database and a line
    # under Activity, so there is one a minute at most.
    INTERVAL = 60.0

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, entry: ConfigEntry[Watch]) -> None:
        super().__init__(entry)
        self._written_at: float | None = None

    def _is_valid(self, value: object) -> bool:
        return isinstance(value, datetime)

    @callback
    def _heard(self, body: dict[str, Any]) -> None:
        # Not the time of day, which may be set back.
        now = self.hass.loop.time()
        if self._written_at is not None and now - self._written_at < self.INTERVAL:
            return
        self._written_at = now
        self._attr_native_value = dt_util.utcnow()
        self.async_write_ha_state()


class AppVersionSensor(WatchSensor):
    """The version of the watch app. Unknown for an app that doesn't send it."""

    KEY = "app_version"
    # The text comes from outside. With a digit in front it is never "unknown" or "unavailable".
    FORM: Final = re.compile(r"[0-9][0-9A-Za-z.+-]{0,31}")

    def _is_valid(self, value: object) -> bool:
        return isinstance(value, str) and self.FORM.fullmatch(value) is not None

    @callback
    def _heard(self, body: dict[str, Any]) -> None:
        sent = body.get("app")
        version = sent if self._is_valid(sent) else None
        if version == self._attr_native_value:
            return
        self._attr_native_value = version
        self.async_write_ha_state()
