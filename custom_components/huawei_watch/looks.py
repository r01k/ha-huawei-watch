"""The name and color that a person gives to a tile (TILES.md)."""

from __future__ import annotations

from typing import Any, Final

from .const import CONF_LOOKS

# The colors of Home Assistant's color picker, light enough for the dark icon and text of a lit
# tile. Red is lighter than that of an unlocked lock. Black is missing: nobody could see it.
COLORS: Final = {
    "primary": "#4FC3F7",
    "accent": "#FFB74D",
    "red": "#E57373",
    "pink": "#F48FB1",
    "purple": "#B39DDB",
    "deep-purple": "#A58BE0",
    "indigo": "#9FA8DA",
    "blue": "#4FC3F7",
    "light-blue": "#81D4FA",
    "cyan": "#26C6DA",
    "teal": "#4DB6AC",
    "green": "#81C784",
    "light-green": "#AED581",
    "lime": "#D4E157",
    "yellow": "#FFEE58",
    "amber": "#FFC107",
    "orange": "#FF8A50",
    "deep-orange": "#FF7043",
    "brown": "#BCAAA4",
    "light-grey": "#E0E0E0",
    "grey": "#BDBDBD",
    "dark-grey": "#9E9E9E",
    "blue-grey": "#90A4AE",
    "white": "#FFFFFF",
}

NAME_LENGTH: Final = 24


class Looks:
    """The looks in the options of an entry: {entity id: {name, color, unnamed}}. An
    unnamed tile shows no name; without a name it has the one from Home Assistant.

    Every method returns new dicts and never changes the stored ones in place. A stored color
    that is no longer known counts as empty, and a stored icon is ignored.
    """

    def __init__(self, options: Any) -> None:
        stored = options.get(CONF_LOOKS) if options is not None else None
        self._stored: dict[str, Any] = stored if isinstance(stored, dict) else {}

    @staticmethod
    def clean_name(text: object) -> str:
        """Trimmed, printable characters only, cut to 24."""
        return Looks.printable(text)[:NAME_LENGTH].strip()

    @staticmethod
    def printable(text: object) -> str:
        """Trimmed, printable characters only."""
        if not isinstance(text, str):
            return ""
        return "".join(char for char in text if char.isprintable()).strip()

    @classmethod
    def clean(cls, raw: object) -> dict[str, Any]:
        """The known, non-empty fields of one look."""
        fields: dict[str, Any] = {}
        if not isinstance(raw, dict):
            return fields
        name = cls.clean_name(raw.get("name"))
        if raw.get("unnamed") is True:
            fields["unnamed"] = True
        elif name:
            fields["name"] = name
        color = raw.get("color")
        if isinstance(color, str) and color in COLORS:
            fields["color"] = color
        return fields

    def all(self) -> dict[str, dict[str, Any]]:
        """Every look with something in it, as new dicts."""
        looks: dict[str, dict[str, Any]] = {}
        for entity_id, raw in self._stored.items():
            fields = self.clean(raw)
            if fields:
                looks[entity_id] = fields
        return looks

    def of(self, entity_id: str) -> dict[str, Any]:
        """The look of one entity; empty when it has none."""
        return self.clean(self._stored.get(entity_id))

    def with_look(self, entity_id: str, fields: dict[str, Any]) -> dict[str, dict[str, Any]]:
        """All looks with this one set; no field left means the look is removed."""
        looks = self.all()
        fields = self.clean(fields)
        if fields:
            looks[entity_id] = fields
        else:
            looks.pop(entity_id, None)
        return looks

    def without_missing(self, tiles: list[str]) -> dict[str, dict[str, Any]]:
        """All looks of the entities that are on the list."""
        keep = set(tiles)
        return {i: fields for i, fields in self.all().items() if i in keep}

    def renamed(self, old: str, new: str) -> dict[str, dict[str, Any]]:
        """All looks, the look of the old id moved to the new one (the old look wins)."""
        looks = self.all()
        if old in looks:
            looks[new] = looks.pop(old)
        return looks

    def for_rows(self) -> dict[str, dict[str, Any]]:
        """{id: {name, color as hex, unnamed}}, only fields that are set."""
        rows: dict[str, dict[str, Any]] = {}
        for entity_id, fields in self.all().items():
            row = dict(fields)
            if "color" in row:
                row["color"] = COLORS[row["color"]]
            rows[entity_id] = row
        return rows
