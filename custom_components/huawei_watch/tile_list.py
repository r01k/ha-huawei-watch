"""The list of tiles of a watch, with everything that is stored for a tile."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from .const import CONF_ASK, CONF_LOOKS, CONF_TILES
from .looks import Looks


class TileList:
    """The options of an entry: the tiles in their order, their looks, and which of them ask first.

    The list is edited in Home Assistant and on the watch. Each edit is one change to the list as
    it is at that moment and gives the whole new options, so neither side undoes what the other
    one did. The stored options are never changed in place.
    """

    def __init__(self, options: Any) -> None:
        self._options: dict[str, Any] = dict(options or {})

    @property
    def ids(self) -> list[str]:
        """The entity ids, in order."""
        return list(self._options.get(CONF_TILES, []))

    @property
    def looks(self) -> Looks:
        """The names and colors of the tiles."""
        return Looks(self._options)

    @property
    def asking(self) -> list[str]:
        """The tiles that ask before a tap does something."""
        stored = self._options.get(CONF_ASK)
        return list(stored) if isinstance(stored, list) else []

    def swapped(self, first: str, second: str) -> dict[str, Any]:
        """The first tile, which comes before the second one, changes places with it. When it comes
        after it already nothing changes: the watch may ask a second time after a lost answer."""
        ids = self.ids
        here = ids.index(first)
        there = ids.index(second)
        if here < there:
            ids[here], ids[there] = second, first
        return self._with(ids=ids)

    def without(self, entity_id: str) -> dict[str, Any]:
        """The tile is taken off the list. What was stored for it goes, too."""
        return self._with(ids=[tile for tile in self.ids if tile != entity_id])

    def with_ask(self, entity_id: str, is_asking: bool) -> dict[str, Any]:
        """The tile asks first, or does not."""
        others = [tile for tile in self.asking if tile != entity_id]
        return self._with(asking=[*others, entity_id] if is_asking else others)

    def with_look(self, entity_id: str, fields: dict[str, str]) -> dict[str, Any]:
        """The tile has this name and color."""
        return self._with(looks=self.looks.with_look(entity_id, fields))

    def renamed(self, old: str, new: str) -> dict[str, Any]:
        """The tile of a renamed entity stays, with all that is stored for it."""
        return self._with(
            ids=[new if tile == old else tile for tile in self.ids],
            looks=self.looks.renamed(old, new),
            asking=[new if tile == old else tile for tile in self.asking],
        )

    def merged(self, shown: list[str], wanted: list[str]) -> dict[str, Any]:
        """The dialog showed one list and a person made another one of it: only what he changed is
        done to the list of now. When he changed the order his order counts."""
        now = self.ids
        added = [tile for tile in wanted if tile not in shown]
        kept = [tile for tile in now if tile in wanted or tile not in shown]
        stayed = [tile for tile in wanted if tile in shown]
        if stayed == [tile for tile in shown if tile in wanted]:
            return self._with(ids=self._woven(kept, added, wanted))
        placed = [tile for tile in wanted if tile in now or tile in added]
        return self._with(ids=self._woven(placed, kept, now))

    @staticmethod
    def _woven(tiles: list[str], more: Iterable[str], order: list[str]) -> list[str]:
        """The tiles, with each one of `more` that is missing behind the tile that it follows in
        `order`."""
        woven = list(tiles)
        for tile in more:
            if tile in woven:
                continue
            before = [other for other in order[: order.index(tile)] if other in woven]
            woven.insert(woven.index(before[-1]) + 1 if before else 0, tile)
        return woven

    def _with(
        self,
        ids: list[str] | None = None,
        looks: dict[str, dict[str, str]] | None = None,
        asking: list[str] | None = None,
    ) -> dict[str, Any]:
        """The options with these parts new. What belongs to no tile goes, and so does a part with
        nothing in it."""
        tiles = list(dict.fromkeys(self.ids if ids is None else ids))
        parts = {CONF_LOOKS: self.looks.all() if looks is None else looks}
        fields = Looks(parts).without_missing(tiles)
        asks = set(self.asking if asking is None else asking)
        options = {**self._options, CONF_TILES: tiles}
        for key, value in (
            (CONF_LOOKS, fields),
            (CONF_ASK, [tile for tile in tiles if tile in asks]),
        ):
            options.pop(key, None)
            if value:
                options[key] = value
        return options
