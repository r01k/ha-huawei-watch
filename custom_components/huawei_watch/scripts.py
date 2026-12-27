"""The fields of a script, as Home Assistant keeps them for the script's service."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.service import async_get_cached_service_description


class ScriptFields:
    """What a script asks for. The watch can't fill fields, so defaults go in and gaps refuse."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass

    def fields(self, entity_id: str) -> dict[str, dict[str, Any]]:
        """All fields of the script, sections flattened. Empty without a registry entry."""
        entry = er.async_get(self._hass).async_get(entity_id)
        if entry is None or entry.unique_id is None:
            return {}
        # The service is named after the unique id, so a renamed entity keeps its service.
        description = async_get_cached_service_description(
            self._hass, "script", entry.unique_id.lower()
        )
        if not description:
            return {}
        return self._flatten(description.get("fields"))

    def defaults(self, entity_id: str) -> dict[str, Any]:
        """The default of every field that has one (0, false and '' count)."""
        return {
            name: field["default"]
            for name, field in self.fields(entity_id).items()
            if "default" in field
        }

    def missing(self, entity_id: str) -> list[str]:
        """The names of the required fields that have no default."""
        return [
            name
            for name, field in self.fields(entity_id).items()
            if field.get("required") and "default" not in field
        ]

    @classmethod
    def _flatten(cls, fields: object) -> dict[str, dict[str, Any]]:
        flat: dict[str, dict[str, Any]] = {}
        if not isinstance(fields, dict):
            return flat
        for name, field in fields.items():
            if not isinstance(field, dict):
                continue
            if isinstance(field.get("fields"), dict):
                flat.update(cls._flatten(field["fields"]))
            else:
                flat[name] = field
        return flat
