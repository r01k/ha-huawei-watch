"""One paired watch: its key check, its tile list and the calls it may make."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Context, HomeAssistant

from .const import ACTIONS, CALL_DOMAIN, CONF_KEY_HASH, CONF_TILES, CONF_USER_ID
from .looks import Looks
from .rows import RowMaker
from .scripts import ScriptFields

_LOGGER = logging.getLogger(__name__)

CALL_WAIT = 8.0
# Some covers answer only when they have stopped moving: the watch must be able to say stop.
COVER_WAIT = 1.0

Answer = tuple[int, dict[str, Any]]


def hash_key(key: str) -> str:
    """The SHA-256 of a key, as it is stored."""
    return hashlib.sha256(key.encode()).hexdigest()


class Watch:
    """The requests of one watch, already known to carry a valid key."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self._hass = hass
        self._entry = entry
        self._rows = RowMaker(hass, self._looks)
        self._scripts = ScriptFields(hass)

    def _looks(self) -> dict[str, dict[str, str]]:
        """The looks of the tiles as the rows want them, read at every render."""
        return Looks(self._entry.options).for_rows()

    @property
    def tiles(self) -> list[str]:
        """The entity ids of the list, in order."""
        return list(self._entry.options.get(CONF_TILES, []))

    async def handle(self, body: dict[str, Any]) -> Answer:
        """Answer one request of the watch: (HTTP status, JSON object)."""
        kind = body.get("type")
        if kind == "tiles":
            return self._tiles(body.get("seen"))
        if kind == "entity":
            return self._entity(body.get("id"))
        if kind == "act":
            return await self._act(body)
        if kind == "unpair":
            return self._unpair()
        return 400, {"error": "unknown type"}

    def _tiles(self, seen: object) -> Answer:
        ids = self.tiles
        answer = self._rows.tiles(ids)
        text = json.dumps(answer, sort_keys=True, separators=(",", ":"))
        version = hashlib.sha256(text.encode()).hexdigest()[:8]
        if seen == version:
            return 200, {"v": version, "same": 1}
        return 200, {"v": version, **answer}

    def _entity(self, entity_id: object) -> Answer:
        if not isinstance(entity_id, str) or entity_id not in self.tiles:
            return 400, {"error": "not on the list"}
        return 200, self._rows.entity(entity_id)

    async def _act(self, body: dict[str, Any]) -> Answer:
        entity_id = body.get("id")
        service = body.get("service")
        data = body.get("data") or {}
        if not isinstance(entity_id, str) or entity_id not in self.tiles:
            return 400, {"error": "not on the list"}
        if not isinstance(service, str) or not isinstance(data, dict):
            return 400, {"error": "malformed"}
        domain = entity_id.split(".")[0]
        fields = ACTIONS.get(domain, {}).get(service)
        if fields is None or not set(data) <= set(fields):
            return 400, {"error": "not allowed"}
        payload = {**data, "entity_id": entity_id}
        if domain == "script":
            # The watch can't fill fields: defaults go in, and a gap is refused before the run.
            if self._scripts.missing(entity_id):
                return 400, {"error": "missing value"}
            defaults = self._scripts.defaults(entity_id)
            if defaults:
                payload["variables"] = defaults
        # The domain and the entity are set here, so the watch can reach nothing else.
        call = self._hass.services.async_call(
            CALL_DOMAIN.get(domain, domain),
            service,
            payload,
            blocking=True,
            context=Context(user_id=self._entry.data[CONF_USER_ID]),
        )
        # A task of its own: neither the time limit nor a lost connection cancels it.
        task = self._hass.async_create_background_task(call, "huawei_watch call")
        task.add_done_callback(self._log_failure)
        await asyncio.wait({task}, timeout=COVER_WAIT if domain == "cover" else CALL_WAIT)
        if not task.done():
            return 200, {"row": self._rows.entity(entity_id), "pending": 1}
        if task.cancelled() or task.exception() is not None:
            return 400, {"error": "call failed"}
        return 200, {"row": self._rows.entity(entity_id)}

    @staticmethod
    def _log_failure(task: asyncio.Task[Any]) -> None:
        """Say what kind of error a call had, never its data: the watch may be gone by then."""
        if not task.cancelled() and (error := task.exception()) is not None:
            _LOGGER.warning("A call of a watch failed: %s", type(error).__name__)

    def _unpair(self) -> Answer:
        data = {**self._entry.data, CONF_KEY_HASH: None}
        self._hass.config_entries.async_update_entry(self._entry, data=data)
        return 200, {}
