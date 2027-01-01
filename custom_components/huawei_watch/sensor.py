"""When a watch was last seen."""

from __future__ import annotations

from datetime import datetime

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
    """Add the sensor of one watch."""
    async_add_entities([LastSeenSensor(entry)])


class LastSeenSensor(RestoreSensor):
    """The time of the last request of a watch. It stays when the watch is away."""

    # The app asks every 5 s while it is open. Each new time is a row in the database and a line
    # under Activity, so there is one a minute at most.
    INTERVAL = 60.0

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "last_seen"

    def __init__(self, entry: ConfigEntry[Watch]) -> None:
        self._watch = entry.runtime_data
        self._written_at: float | None = None
        self._attr_unique_id = f"{entry.entry_id}_last_seen"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    async def async_added_to_hass(self) -> None:
        """Go on with the time from before a restart, and listen to the watch."""
        await super().async_added_to_hass()
        restored = await self.async_get_last_sensor_data()
        if restored is not None and isinstance(restored.native_value, datetime):
            self._attr_native_value = restored.native_value
        self.async_on_remove(self._watch.listen(self._seen))

    @callback
    def _seen(self) -> None:
        """The watch sent a request."""
        # Not the time of day, which may be set back.
        now = self.hass.loop.time()
        if self._written_at is not None and now - self._written_at < self.INTERVAL:
            return
        self._written_at = now
        self._attr_native_value = dt_util.utcnow()
        self.async_write_ha_state()
