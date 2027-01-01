"""The list of tiles of a watch, with everything that is stored for a tile."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any, Final

from .const import CONF_ASK, CONF_LOOKS, CONF_PAGES, CONF_TILES
from .looks import Looks

# What fits on one page of the watch, and its pages. Settings has one more page of its own.
PAGE_TILES: Final = 7
MAX_PAGES: Final = 6


@dataclass(frozen=True)
class Tile:
    """One tile with all that is stored for it. An empty name is the one from Home Assistant."""

    entity_id: str
    name: str = ""
    color: str = ""
    is_asking: bool = False
    is_named: bool = True

    @property
    def look(self) -> dict[str, Any]:
        """Its name and color as they are stored (Looks)."""
        return {"name": self.name, "color": self.color, "unnamed": not self.is_named}


class TileList:
    """The options of an entry: the tiles in their order, their looks, which of them ask first, and
    how many are on each page.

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

    @property
    def sizes(self) -> list[int] | None:
        """How many tiles each page has. None when that isn't stored, or was for another list:
        then every page is full."""
        stored = self._options.get(CONF_PAGES)
        if not isinstance(stored, list) or sum(stored) != len(self.ids):
            return None
        return list(stored)

    @property
    def pages(self) -> list[list[Tile]]:
        """The tiles of every page."""
        looks = self.looks
        asking = set(self.asking)
        tiles = []
        for entity_id in self.ids:
            look = looks.of(entity_id)
            tiles.append(
                Tile(
                    entity_id,
                    look.get("name", ""),
                    look.get("color", ""),
                    entity_id in asking,
                    not look.get("unnamed"),
                )
            )
        pages = []
        for size in self.sizes or self._full(len(tiles)):
            pages.append(tiles[:size])
            tiles = tiles[size:]
        return pages

    @staticmethod
    def _full(count: int) -> list[int]:
        """The sizes when every page is full, but for the last one."""
        return [min(PAGE_TILES, count - first) for first in range(0, count, PAGE_TILES)]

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
        ids = self.ids
        sizes = self.sizes
        if sizes is not None and entity_id in ids:
            sizes[self._page_at(sizes, ids.index(entity_id))] -= 1
        return self._with(ids=[tile for tile in ids if tile != entity_id], sizes=sizes)

    def with_ask(self, entity_id: str, is_asking: bool) -> dict[str, Any]:
        """The tile asks first, or does not."""
        others = [tile for tile in self.asking if tile != entity_id]
        return self._with(asking=[*others, entity_id] if is_asking else others)

    def with_look(self, entity_id: str, fields: dict[str, Any]) -> dict[str, Any]:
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

    def edited(self, shown: TileList, pages: list[list[Tile]]) -> dict[str, Any]:
        """The dialog showed one list and a person made these pages of it: only what he changed is
        done to the list of now."""
        wanted = [tile for page in pages for tile in page]
        before = {tile.entity_id: tile for page in shown.pages for tile in page}
        ids = [tile.entity_id for tile in wanted]
        edited = TileList(self.merged(shown.ids, ids))
        for tile in wanted:
            old = before.get(tile.entity_id, Tile(tile.entity_id))
            if tile.look != old.look:
                edited = TileList(edited.with_look(tile.entity_id, tile.look))
            if tile.is_asking != old.is_asking:
                edited = TileList(edited.with_ask(tile.entity_id, tile.is_asking))
        return edited._with(sizes=self._fitted(edited.ids, pages))

    @classmethod
    def _fitted(cls, ids: list[str], pages: list[list[Tile]]) -> list[int]:
        """The sizes of these pages for a list that the watch may have changed meanwhile: a tile
        that is gone makes its page smaller, and one that came is on the page of the one before
        it. What is too much for a page goes on to the next one."""
        wanted = {tile.entity_id for page in pages for tile in page}
        here = set(ids)
        sizes = [sum(tile.entity_id in here for tile in page) for page in pages]
        for index, entity_id in enumerate(ids):
            if entity_id not in wanted:
                sizes = sizes or [0]
                sizes[cls._page_at(sizes, max(index - 1, 0))] += 1
        fitted = []
        rest = 0
        for size in sizes:
            fitted.append(min(size + rest, PAGE_TILES))
            rest += size - fitted[-1]
        return [*fitted, *cls._full(rest)]

    @staticmethod
    def _page_at(sizes: list[int], index: int) -> int:
        """The page of the tile at this place of the list, the last one for a place behind it."""
        for page, size in enumerate(sizes):
            if index < size:
                return page
            index -= size
        return len(sizes) - 1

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
        looks: dict[str, dict[str, Any]] | None = None,
        asking: list[str] | None = None,
        sizes: list[int] | None = None,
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
            (CONF_PAGES, self._sizes_for(tiles, sizes)),
        ):
            options.pop(key, None)
            if value:
                options[key] = value
        return options

    def _sizes_for(self, tiles: list[str], sizes: list[int] | None) -> list[int]:
        """The sizes to store for these tiles; none when they are for another list."""
        used = [size for size in sizes or self.sizes or [] if size > 0]
        return used if sum(used) == len(tiles) else []
