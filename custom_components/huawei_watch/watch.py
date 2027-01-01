"""One paired watch: its key check, its tile list and the calls it may make."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from functools import partial
import hashlib
import json
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Context, HomeAssistant

from .const import CONF_KEY_HASH, CONF_USER_ID
from .icons import IconShapes, is_name
from .rows import MAX_SHAPES, RowMaker
from .tile_list import TileList

_LOGGER = logging.getLogger(__name__)

Answer = tuple[int, dict[str, Any]]
# Gets the body of a request.
Listener = Callable[[dict[str, Any]], None]


def hash_key(key: str) -> str:
    """The SHA-256 of a key, as it is stored."""
    return hashlib.sha256(key.encode()).hexdigest()


class Watch:
    """The requests of one watch, already known to carry a valid key."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, shapes: IconShapes) -> None:
        self._hass = hass
        self._entry = entry
        self._rows = RowMaker(hass, self._list, shapes)
        self._listeners: list[Listener] = []

    def listen(self, listener: Listener) -> Callable[[], None]:
        """Call the listener at every request. Returns what ends that."""
        self._listeners.append(listener)
        return partial(self._listeners.remove, listener)

    def _tell(self, body: dict[str, Any]) -> None:
        """Say that a request came. Whatever goes wrong there, the watch gets its answer."""
        for listener in tuple(self._listeners):
            try:
                listener(body)
            except Exception:
                _LOGGER.exception("A sensor of a watch could not take in its request")

    def _list(self) -> TileList:
        """The list with all that is stored for its tiles, read at every question."""
        return TileList(self._entry.options)

    @property
    def tiles(self) -> list[str]:
        """The entity ids of the list, in order."""
        return self._list().ids

    async def handle(self, body: dict[str, Any]) -> Answer:
        """Answer one request of the watch: (HTTP status, JSON object)."""
        self._tell(body)
        kind = body.get("type")
        # Newer watch apps say what they can show: see RowMaker.tiles.
        ha = body.get("ha")
        if kind == "tiles":
            return await self._tiles(body.get("seen"), ha)
        if kind == "entity":
            return await self._entity(body.get("id"), ha)
        if kind == "icons":
            return await self._icons(body.get("names"))
        if kind == "act":
            return await self._act(body)
        if kind == "edit":
            return await self._edit(body)
        if kind == "unpair":
            return self._unpair()
        return 400, {"error": "unknown type"}

    async def _tiles(self, seen: object, ha: object) -> Answer:
        ids = self.tiles
        await self._rows.prepare(ids, ha)
        answer = self._rows.tiles(ids, ha)
        text = json.dumps(answer, sort_keys=True, separators=(",", ":"))
        version = hashlib.sha256(text.encode()).hexdigest()[:8]
        if seen == version:
            return 200, {"v": version, "same": 1}
        return 200, {"v": version, **answer}

    async def _entity(self, entity_id: object, ha: object) -> Answer:
        if not isinstance(entity_id, str) or entity_id not in self.tiles:
            return 400, {"error": "not on the list"}
        await self._rows.prepare([entity_id], ha)
        return 200, self._rows.entity(entity_id, ha)

    async def _icons(self, names: object) -> Answer:
        """The shapes of a few icons. They are no secret: every icon there is may be asked for."""
        if not isinstance(names, list) or not 0 < len(names) <= MAX_SHAPES:
            return 400, {"error": "malformed"}
        if not all(is_name(name) for name in names):
            return 400, {"error": "malformed"}
        return 200, await self._hass.async_add_executor_job(self._rows.shapes, names)

    async def _act(self, body: dict[str, Any]) -> Answer:
        entity_id = body.get("id")
        ha = body.get("ha")
        service = body.get("service")
        data = body.get("data") or {}
        if not isinstance(entity_id, str) or entity_id not in self.tiles:
            return 400, {"error": "not on the list"}
        if not isinstance(service, str) or not isinstance(data, dict):
            return 400, {"error": "malformed"}
        device = self._rows.device(entity_id)
        if not device.allows(service, data):
            return 400, {"error": "not allowed"}
        if not device.is_ready:
            return 400, {"error": "missing value"}
        await self._rows.prepare([entity_id], ha)
        context = Context(user_id=self._entry.data[CONF_USER_ID])
        call = device.call(service, data, context)
        # A task of its own: neither the time limit nor a lost connection cancels it.
        task = self._hass.async_create_background_task(call, "huawei_watch call")
        task.add_done_callback(self._log_failure)
        await asyncio.wait({task}, timeout=device.CALL_WAIT)
        if not task.done():
            return 200, {"row": self._rows.entity(entity_id, ha), "pending": 1}
        if task.cancelled() or task.exception() is not None:
            return 400, {"error": "call failed"}
        return 200, {"row": self._rows.entity(entity_id, ha)}

    async def _edit(self, body: dict[str, Any]) -> Answer:
        """One change to the list as it is now; the answer has the tiles after it."""
        options = self._edited(body)
        if options is None:
            return 400, {"error": "not allowed"}
        self._hass.config_entries.async_update_entry(self._entry, options=options)
        return await self._tiles(None, body.get("ha"))

    def _edited(self, body: dict[str, Any]) -> dict[str, Any] | None:
        """The options after a change, None when it can't be made. Each one may come twice: the
        watch asks again after a lost answer."""
        operation = body.get("op")
        entity_id = body.get("id")
        tiles = self._list()
        if not isinstance(entity_id, str):
            return None
        if operation == "remove":
            return tiles.without(entity_id)
        if entity_id not in tiles.ids:
            return None
        if operation == "swap":
            other = body.get("with")
            return tiles.swapped(entity_id, other) if other in tiles.ids else None
        if operation == "ask":
            is_asking = body.get("on")
            if is_asking is False:
                return tiles.with_ask(entity_id, False)
            if is_asking is True and self._rows.device(entity_id).can_ask:
                return tiles.with_ask(entity_id, True)
        return None

    @staticmethod
    def _log_failure(task: asyncio.Task[Any]) -> None:
        """Say what kind of error a call had, never its data: the watch may be gone by then."""
        if not task.cancelled() and (error := task.exception()) is not None:
            _LOGGER.warning("A call of a watch failed: %s", type(error).__name__)

    def _unpair(self) -> Answer:
        data = {**self._entry.data, CONF_KEY_HASH: None}
        self._hass.config_entries.async_update_entry(self._entry, data=data)
        return 200, {}
