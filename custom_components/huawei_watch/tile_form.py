"""The two ways to edit the tiles in Home Assistant: a list for each page, and YAML."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any, ClassVar, Final, NoReturn

import probatio
import yaml

from homeassistant.core import HomeAssistant, valid_entity_id
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.helpers.selector import (
    BooleanSelector,
    ConstantSelector,
    EntitySelector,
    EntitySelectorConfig,
    Selector,
    TextSelector,
)

from .devices import Devices
from .looks import COLORS, NAME_LENGTH, Looks
from .tile_list import MAX_PAGES, PAGE_TILES, Tile, TileList

# The field that asks for the other form.
MENU: Final = "menu"


class FrontendSelector(Selector):
    """A selector of the frontend that Home Assistant's Python side doesn't have like this. What
    comes back is checked by the forms below."""

    CONFIG_SCHEMA: ClassVar = probatio.Schema(dict)

    def __init__(self, selector_type: str, config: dict[str, Any] | None = None) -> None:
        self.selector_type = selector_type
        self.config = config or {}

    def serialize(self) -> dict[str, Any]:
        """As the frontend reads it."""
        return {"selector": {self.selector_type: self.config}}

    def __call__(self, data: Any) -> Any:
        """Any answer passes."""
        return data


@dataclass(frozen=True)
class Entry:
    """A tile as it was sent, with the lines of its settings when it comes from a text."""

    tile: Tile
    lines: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class Page:
    """A page as it was sent."""

    number: int
    entries: list[Entry]
    line: int = 0


class TileProblem(Exception):
    """What was sent can't be saved: the error's text, its field, and what its text names."""

    def __init__(self, key: str, form_field: str, **places: object) -> None:
        super().__init__(key)
        self.key = key
        self.form_field = form_field
        self.places = {name: str(value) for name, value in places.items()}


class TileForm:
    """One way to edit the tiles. `shown` is the list that the open dialog started with, and
    `pages` are the tiles as they were left in the other form."""

    STEP: ClassVar[str]

    def __init__(
        self, hass: HomeAssistant, shown: TileList, pages: list[list[Tile]] | None = None
    ) -> None:
        self._hass = hass
        self.shown = shown
        self._tiles = shown.pages if pages is None else pages

    @classmethod
    def _links(cls) -> dict[Any, Any]:
        """What links the lists and puts the way to the other form into a menu (pages.js)."""
        config = {"is_yaml": cls.STEP == "yaml", "page_tiles": PAGE_TILES}
        pages = FrontendSelector("huawei_watch_pages", config)
        return {probatio.Optional(MENU): pages}

    def left(self, sent: dict[str, Any]) -> list[list[Tile]]:
        """The tiles as they were sent, for the other form. Mistakes go along: it names them."""
        return self._tiles_of(self._used(sent))

    def _used(self, sent: dict[str, Any]) -> list[Page]:
        return [page for page in self._pages(sent) if page.entries]

    @staticmethod
    def _tiles_of(pages: list[Page]) -> list[list[Tile]]:
        return [[entry.tile for entry in page.entries] for page in pages]

    def schema(self, sent: dict[str, Any] | None = None) -> probatio.Schema:
        """The form: with the list, or with what was sent and couldn't be saved."""
        raise NotImplementedError

    def read(self, sent: dict[str, Any]) -> list[list[Tile]]:
        """The tiles of every page as they were sent. Raises TileProblem."""
        pages = self._used(sent)
        self._check_tiles(pages)
        self._check_sizes(pages)
        return self._tiles_of(pages)

    def _pages(self, sent: dict[str, Any]) -> list[Page]:
        raise NotImplementedError

    def _refuse(self, key: str, page: Page, entry: Entry, setting: str) -> NoReturn:
        """A tile can't be saved because of one of its settings."""
        raise NotImplementedError

    def _refuse_page(self, key: str, page: Page) -> NoReturn:
        raise NotImplementedError

    def _check_tiles(self, pages: list[Page]) -> None:
        seen: set[str] = set()
        for page in pages:
            for entry in page.entries:
                self._check_entity(page, entry, seen)
                self._check_settings(page, entry)
                seen.add(entry.tile.entity_id)

    def _check_sizes(self, pages: list[Page]) -> None:
        for number, page in enumerate(pages, 1):
            if number > MAX_PAGES:
                self._refuse_page("too_many_pages", page)
            if len(page.entries) > PAGE_TILES:
                self._refuse_page("full_page", page)

    def _check_entity(self, page: Page, entry: Entry, seen: set[str]) -> None:
        entity_id = entry.tile.entity_id
        if not entity_id:
            self._refuse("no_entity", page, entry, "entity")
        if entity_id in seen:
            self._refuse("twice", page, entry, "entity")
        if entity_id in self.shown.ids:
            # Its integration may only be down at the moment.
            return
        if not valid_entity_id(entity_id) or self._hass.states.get(entity_id) is None:
            self._refuse("unknown_entity", page, entry, "entity")
        if entity_id.split(".")[0] not in Devices.DOMAINS:
            self._refuse("not_shown", page, entry, "entity")

    def _check_settings(self, page: Page, entry: Entry) -> None:
        tile = entry.tile
        if len(tile.name or "") > NAME_LENGTH:
            self._refuse("long_name", page, entry, "name")
        if tile.color and tile.color not in COLORS:
            self._refuse("unknown_color", page, entry, "color")
        if tile.is_asking and tile.entity_id not in self.shown.asking:
            if not Devices.of(self._hass, tile.entity_id, {}).can_ask:
                self._refuse("cannot_ask", page, entry, "ask_first")


class TileLists(TileForm):
    """A list for each page."""

    STEP = "tiles"

    def __init__(
        self, hass: HomeAssistant, shown: TileList, pages: list[list[Tile]] | None = None
    ) -> None:
        super().__init__(hass, shown, pages)
        pages = self._tiles
        # A list from before there were pages can be longer than the watch shows.
        rest = [tile for page in pages[MAX_PAGES - 1 :] for tile in page]
        self._tiles = [*pages[: MAX_PAGES - 1], rest] if rest else pages
        # One empty page to start a new one.
        self._count = min(len(self._tiles) + 1, MAX_PAGES)

    def schema(self, sent: dict[str, Any] | None = None) -> probatio.Schema:
        """A list for each page, and what links them (pages.js)."""
        rows = self._rows() if sent is None else sent
        fields: dict[Any, Any] = {}
        for number in range(1, self._count + 1):
            key = self._field(number)
            description = {"suggested_value": rows.get(key, [])}
            fields[probatio.Optional(key, description=description)] = self._selector()
        return probatio.Schema({**fields, **self._links()})

    @staticmethod
    def _field(number: int) -> str:
        return f"page_{number}"

    @staticmethod
    def _selector() -> Selector:
        entities = EntitySelector(EntitySelectorConfig(domain=Devices.DOMAINS))
        fields = {
            "entity": {**entities.serialize(), "required": True},
            "name": TextSelector().serialize(),
            "show_name": {**BooleanSelector().serialize(), "default": True},
            "color": FrontendSelector("ui_color").serialize(),
            "ask_first": BooleanSelector().serialize(),
            # Never seen in the dialog of a tile: it is the second line of its row.
            "info": ConstantSelector({"value": " "}).serialize(),
        }
        config = {
            "fields": fields,
            "multiple": True,
            "label_field": "entity",
            "description_field": "info",
            "translation_key": "tile",
        }
        return FrontendSelector("object", config)

    def _rows(self) -> dict[str, Any]:
        places = self._places()
        rows: dict[str, Any] = {}
        for number, page in enumerate(self._tiles, 1):
            rows[self._field(number)] = [self._row(tile, places) for tile in page]
        return rows

    @staticmethod
    def _row(tile: Tile, places: dict[str, str]) -> dict[str, Any]:
        row: dict[str, Any] = {
            "entity": tile.entity_id,
            "name": tile.name,
            "show_name": tile.is_named,
            "ask_first": tile.is_asking,
        }
        if tile.color:
            row["color"] = tile.color
        info = " · ".join(filter(None, (tile.name, places[tile.entity_id])))
        if info:
            row["info"] = info
        return row

    def _places(self) -> dict[str, str]:
        """The area of every tile. Those without one that have the same name are told apart by
        their device or, without one, by their kind."""
        ids = [tile.entity_id for page in self._tiles for tile in page]
        areas = {entity_id: self._area(entity_id) for entity_id in ids}
        names = Counter(self._ha_name(entity_id) for entity_id in ids)
        for entity_id, area in areas.items():
            if not area and names[self._ha_name(entity_id)] > 1:
                areas[entity_id] = self._device_or_kind(entity_id)
        return areas

    def _area(self, entity_id: str) -> str:
        entry = er.async_get(self._hass).async_get(entity_id)
        if entry is None:
            return ""
        device = self._device(entry)
        area_id = entry.area_id or (device.area_id if device else None)
        area = ar.async_get(self._hass).async_get_area(area_id) if area_id else None
        return area.name if area else ""

    def _device_or_kind(self, entity_id: str) -> str:
        entry = er.async_get(self._hass).async_get(entity_id)
        device = self._device(entry) if entry else None
        name = (device.name_by_user or device.name) if device else None
        return name or entity_id.split(".")[0].replace("_", " ").capitalize()

    def _device(self, entry: er.RegistryEntry) -> dr.DeviceEntry | None:
        if entry.device_id is None:
            return None
        return dr.async_get(self._hass).async_get(entry.device_id)

    def _ha_name(self, entity_id: str) -> str:
        state = self._hass.states.get(entity_id)
        return state.name if state else entity_id

    def _pages(self, sent: dict[str, Any]) -> list[Page]:
        pages = []
        for number in range(1, self._count + 1):
            rows = sent.get(self._field(number)) or []
            pages.append(Page(number, [self._entry(row) for row in rows]))
        return pages

    def _entry(self, row: dict[str, Any]) -> Entry:
        return Entry(
            Tile(
                row.get("entity") or "",
                Looks.printable(row.get("name")),
                row.get("color") or "",
                bool(row.get("ask_first")),
                row.get("show_name") is not False,
            )
        )

    def _refuse(self, key: str, page: Page, entry: Entry, setting: str) -> NoReturn:
        name = self._ha_name(entry.tile.entity_id)
        raise TileProblem(key, self._field(page.number), tile=name)

    def _refuse_page(self, key: str, page: Page) -> NoReturn:
        raise TileProblem(key, self._field(page.number))


class TileYaml(TileForm):
    """All tiles as YAML: a list of pages with their tiles."""

    STEP = "yaml"
    FIELD = "yaml"
    SETTINGS = ("entity", "name", "show_name", "color", "ask_first")
    NULL = "tag:yaml.org,2002:null"
    BOOL = "tag:yaml.org,2002:bool"

    def schema(self, sent: dict[str, Any] | None = None) -> probatio.Schema:
        """The text in Home Assistant's YAML editor (pages.js). The selector with that editor
        hides mistakes: it sends the last text without one."""
        text = self._text() if sent is None else sent.get(self.FIELD, "")
        editor = FrontendSelector("huawei_watch_yaml")
        key = probatio.Optional(self.FIELD, description={"suggested_value": text})
        return probatio.Schema({key: editor, **self._links()})

    def _text(self) -> str:
        if not self._tiles:
            return "[]\n"
        pages = enumerate(self._tiles, 1)
        return "\n".join(self._page_text(number, page) for number, page in pages)

    def _page_text(self, number: int, page: list[Tile]) -> str:
        lines = [f"- page: # {number}"]
        for tile in page:
            text = yaml.safe_dump(self._settings(tile), sort_keys=False, allow_unicode=True)
            first, *others = text.splitlines()
            lines.append(f"  - {first}")
            lines.extend(f"    {line}" for line in others)
        return "\n".join(lines) + "\n"

    @staticmethod
    def _settings(tile: Tile) -> dict[str, Any]:
        settings: dict[str, Any] = {"entity": tile.entity_id}
        if tile.name:
            settings["name"] = tile.name
        if not tile.is_named:
            settings["show_name"] = False
        if tile.color:
            settings["color"] = tile.color
        if tile.is_asking:
            settings["ask_first"] = True
        return settings

    def _pages(self, sent: dict[str, Any]) -> list[Page]:
        root = self._parsed(sent.get(self.FIELD) or "")
        if root is None:
            raise self._problem("empty")
        return [self._page(number, item) for number, item in enumerate(self._items(root), 1)]

    def left(self, sent: dict[str, Any]) -> list[list[Tile]]:
        """Only what the lists can show, too: here a mistake has a line."""
        self._check_tiles(self._used(sent))
        return super().left(sent)

    def _parsed(self, text: str) -> yaml.Node | None:
        try:
            return yaml.compose(text, Loader=yaml.SafeLoader)
        except yaml.YAMLError as error:
            mark = getattr(error, "problem_mark", None)
            raise self._problem("bad_yaml", line=mark.line + 1 if mark else 1) from error

    @classmethod
    def _problem(cls, key: str, **places: object) -> TileProblem:
        return TileProblem(key, cls.FIELD, **places)

    @staticmethod
    def _line(node: yaml.Node) -> int:
        return node.start_mark.line + 1

    def _items(self, node: yaml.Node) -> list[yaml.Node]:
        if not isinstance(node, yaml.SequenceNode):
            raise self._problem("no_page", line=self._line(node))
        return node.value

    @staticmethod
    def _keys(node: yaml.Node) -> Iterator[tuple[yaml.Node, yaml.Node]]:
        """The settings of an entry of a list; one that is no such entry has none."""
        yield from node.value if isinstance(node, yaml.MappingNode) else ()

    def _page(self, number: int, node: yaml.Node) -> Page:
        keys = list(self._keys(node))
        if len(keys) != 1 or keys[0][0].value != "page":
            raise self._problem("no_page", line=self._line(node))
        tiles = keys[0][1]
        items = [] if tiles.tag == self.NULL else self._items(tiles)
        return Page(number, [self._entry(item) for item in items], self._line(node))

    def _entry(self, node: yaml.Node) -> Entry:
        lines = {"entity": self._line(node)}
        values: dict[str, yaml.Node] = {}
        for key, value in self._keys(node):
            if key.value not in self.SETTINGS:
                name = key.value if isinstance(key, yaml.ScalarNode) else "?"
                raise self._problem("unknown_setting", line=self._line(key), tile=name)
            lines[key.value] = self._line(key)
            if not isinstance(value, yaml.ScalarNode):
                raise self._problem("bad_value", line=self._line(key), tile=key.value)
            if value.tag != self.NULL:
                values[key.value] = value
        # As they are written, so that a name such as "On" stays a name.
        texts = {key: value.value.strip() for key, value in values.items()}
        tile = Tile(
            texts.get("entity", ""),
            Looks.printable(texts.get("name")),
            texts.get("color", "").lower(),
            self._is_true("ask_first", values, False),
            # 1.3.0-beta.10 wrote an empty name for none.
            self._is_true("show_name", values, texts.get("name") != ""),
        )
        return Entry(tile, lines)

    def _is_true(self, key: str, values: dict[str, yaml.Node], default: bool) -> bool:
        node = values.get(key)
        if node is None:
            return default
        is_true = yaml.SafeLoader.bool_values.get(node.value.lower())
        if node.tag != self.BOOL or is_true is None:
            raise self._problem("bad_value", line=self._line(node), tile=key)
        return is_true

    def _refuse(self, key: str, page: Page, entry: Entry, setting: str) -> NoReturn:
        tile = entry.tile
        named = tile.color if setting == "color" else tile.entity_id
        raise self._problem(f"{key}_line", line=entry.lines[setting], tile=named)

    def _refuse_page(self, key: str, page: Page) -> NoReturn:
        raise self._problem(f"{key}_line", line=page.line)
