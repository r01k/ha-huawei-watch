"""The name and color that a person gives to a tile (TILES.md)."""

from __future__ import annotations

from typing import Any, Final

from .const import CONF_LOOKS

# Light enough for the dark icon and text of a lit tile. No red: it means unlocked or failed.
COLORS: Final = {
    "amber": "#FFC107",
    "yellow": "#FFEE58",
    "orange": "#FF8A50",
    "pink": "#F48FB1",
    "purple": "#B39DDB",
    "indigo": "#9FA8DA",
    "blue": "#4FC3F7",
    "cyan": "#26C6DA",
    "teal": "#4DB6AC",
    "green": "#81C784",
    "lime": "#D4E157",
    "brown": "#BCAAA4",
    "white": "#FFFFFF",
}


NAME_LENGTH: Final = 24


class Looks:
    """The looks in the options of an entry: {entity id: {name, color}}.

    Every method returns new dicts and never changes the stored ones in place. A stored color
    that is no longer known counts as empty, and a stored icon is ignored.
    """

    def __init__(self, options: Any) -> None:
        stored = options.get(CONF_LOOKS) if options is not None else None
        self._stored: dict[str, Any] = stored if isinstance(stored, dict) else {}

    @staticmethod
    def clean_name(text: object) -> str:
        """Trimmed, printable characters only, cut to 24."""
        if not isinstance(text, str):
            return ""
        printable = "".join(char for char in text if char.isprintable())
        return printable.strip()[:NAME_LENGTH].strip()

    @classmethod
    def clean(cls, raw: object) -> dict[str, str]:
        """The known, non-empty fields of one look."""
        fields: dict[str, str] = {}
        if not isinstance(raw, dict):
            return fields
        name = cls.clean_name(raw.get("name"))
        if name:
            fields["name"] = name
        color = raw.get("color")
        if isinstance(color, str) and color in COLORS:
            fields["color"] = color
        return fields

    def all(self) -> dict[str, dict[str, str]]:
        """Every look with something in it, as new dicts."""
        looks: dict[str, dict[str, str]] = {}
        for entity_id, raw in self._stored.items():
            fields = self.clean(raw)
            if fields:
                looks[entity_id] = fields
        return looks

    def of(self, entity_id: str) -> dict[str, str]:
        """The look of one entity; empty when it has none."""
        return self.clean(self._stored.get(entity_id))

    def with_look(self, entity_id: str, fields: dict[str, str]) -> dict[str, dict[str, str]]:
        """All looks with this one set; no field left means the look is removed."""
        looks = self.all()
        fields = self.clean(fields)
        if fields:
            looks[entity_id] = fields
        else:
            looks.pop(entity_id, None)
        return looks

    def without_missing(self, tiles: list[str]) -> dict[str, dict[str, str]]:
        """All looks of the entities that are on the list."""
        keep = set(tiles)
        return {i: fields for i, fields in self.all().items() if i in keep}

    def renamed(self, old: str, new: str) -> dict[str, dict[str, str]]:
        """All looks, the look of the old id moved to the new one (the old look wins)."""
        looks = self.all()
        if old in looks:
            looks[new] = looks.pop(old)
        return looks

    def for_rows(self) -> dict[str, dict[str, str]]:
        """{id: {name, color as hex}}, only fields that are set."""
        rows: dict[str, dict[str, str]] = {}
        for entity_id, fields in self.all().items():
            row = dict(fields)
            if "color" in row:
                row["color"] = COLORS[row["color"]]
            rows[entity_id] = row
        return rows
