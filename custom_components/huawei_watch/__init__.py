"""Pairs Huawei watches with Home Assistant and gives them a list of tiles."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback, valid_entity_id
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.entity_registry import EVENT_ENTITY_REGISTRY_UPDATED
from homeassistant.helpers.typing import ConfigType
from homeassistant.util.hass_dict import HassKey

from .api import async_register
from .const import CONF_MODEL, CONF_NAME, DOMAIN
from .icons import IconShapes
from .tile_list import TileList
from .watch import Watch

type HuaweiWatchConfigEntry = ConfigEntry[Watch]

DATA_SHAPES: HassKey[IconShapes] = HassKey(f"{DOMAIN}_shapes")


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the views, so they exist after a restart."""
    async_register(hass)
    shapes = hass.data[DATA_SHAPES] = IconShapes()
    await hass.async_add_executor_job(shapes.open)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: HuaweiWatchConfigEntry) -> bool:
    """Set up one watch."""
    async_register(hass)
    dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.entry_id)},
        manufacturer="Huawei",
        model=entry.data[CONF_MODEL],
        name=entry.data[CONF_NAME],
    )
    entry.runtime_data = Watch(hass, entry, hass.data[DATA_SHAPES])

    @callback
    def renamed(event: Event) -> None:
        """A renamed entity keeps its tile."""
        old = event.data.get("old_entity_id")
        new = event.data["entity_id"]
        tiles = TileList(entry.options)
        if old is None or old not in tiles.ids or not valid_entity_id(new):
            return
        hass.config_entries.async_update_entry(entry, options=tiles.renamed(old, new))

    entry.async_on_unload(hass.bus.async_listen(EVENT_ENTITY_REGISTRY_UPDATED, renamed))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: HuaweiWatchConfigEntry) -> bool:
    """Nothing is held that Home Assistant does not release itself."""
    return True
