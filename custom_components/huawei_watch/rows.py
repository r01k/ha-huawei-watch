"""The answers about tiles and devices, cut to what the watch can take."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.json import json_bytes

from .devices import Device, Devices
from .icons import EntityIcons, IconShapes
from .styles import EntityStyle, HaStyle, Style
from .tile_list import MAX_PAGES, PAGE_TILES, TileList

MAX_ROWS = MAX_PAGES * PAGE_TILES
# The names in one question for shapes, and the bytes of an answer.
MAX_SHAPES = 8
SHAPE_BYTES = 6000
# The details of one entity stay under 6 KB, with room for the wrapper of a call's answer.
ENTITY_BYTES = 6000
# The options of one list that go along with the tiles: the watch keeps those in memory.
LIST_BYTES = 600
# What a tap on a tile can be told, a digit for each row in the answer.
CANNOT_ASK = "0"
CAN_ASK = "1"
ASKS = "2"


class RowMaker:
    """Makes the rows of the tiles and the details of a device."""

    def __init__(
        self,
        hass: HomeAssistant,
        get_list: Callable[[], TileList],
        shapes: IconShapes,
    ) -> None:
        self._hass = hass
        # Asked every time, so what is saved in the dialog shows at the next question.
        self._get_list = get_list
        self._shapes = shapes
        self._icons = EntityIcons(hass)
        self._styles = (Style(), HaStyle(), EntityStyle(self._icons))

    def device(self, entity_id: str) -> Device:
        """The device of an entity, as it is now."""
        return self._with_look(entity_id, self._get_list().looks.for_rows())

    async def prepare(self, ids: list[str], ha: object) -> None:
        """What has to be there before tiles() or entity() for these ids."""
        if self._has_shapes(ha):
            await self._icons.prepare(ids)

    def tiles(self, ids: list[str], ha: object = None) -> dict[str, Any]:
        """The answer {s, n, t} for a list of entity ids: whether the sun is up, how many ids
        there are, and the rows in the order of the ids. An id without a state has no row.
        ha: what the watch can show: 1 for Home Assistant's own colors, 2 for its icons, too. With
        those the answer has {i: 1}. For 2 it also has {q}: a digit for each row, whether a tap can
        ask first and does. It says that the watch may edit the list. And {o}: the options of
        the lists by entity id, as far as there is room; the watch asks for the others. {p} is there
        when a person made the pages: a digit for each one, its number of rows."""
        listed = self._get_list()
        looks = listed.looks.for_rows()
        asking = listed.asking
        style = self._style_for(ha)
        rows: list[list[Any]] = []
        questions = ""
        pages = self._pages_of(listed)
        filled: Counter[int] = Counter()
        lists: list[Device] = []
        room = style.TEXT_BYTES
        for entity_id in ids:
            device = self._with_look(entity_id, looks)
            if not device.is_here:
                continue
            row = style.row(device)
            room -= self._row_cost(row)
            if room < 0 or len(rows) == MAX_ROWS:
                break
            rows.append(row)
            questions += self._question(device, asking)
            filled[pages.get(entity_id, 0)] += 1
            if device.options:
                lists.append(device)
        is_day = self._hass.states.is_state("sun.sun", "above_horizon")
        answer = {"s": int(is_day), "n": len(ids), "t": rows}
        if self._has_shapes(ha):
            answer["i"] = 1
        if ha == 2:
            answer["q"] = questions
            answer["o"] = self._options(lists, room)
            if pages:
                answer["p"] = "".join(str(filled[page]) for page in sorted(filled))
        return answer

    @staticmethod
    def _pages_of(listed: TileList) -> dict[str, int]:
        """The page of every tile, when a person made the pages."""
        if listed.sizes is None:
            return {}
        pages = enumerate(listed.pages)
        return {tile.entity_id: number for number, page in pages for tile in page}

    def _options(self, lists: list[Device], room: int) -> dict[str, list[str]]:
        """The options of these devices that fit, each list whole."""
        options: dict[str, list[str]] = {}
        for device in lists:
            cost = self._size({device.entity_id: device.options})
            if cost <= min(room, LIST_BYTES):
                options[device.entity_id] = device.options
                room -= cost
        return options

    @staticmethod
    def _question(device: Device, asking: list[str]) -> str:
        if not device.can_ask:
            return CANNOT_ASK
        return ASKS if device.entity_id in asking else CAN_ASK

    def shapes(self, names: list[str]) -> dict[str, Any]:
        """The answer {icons: {name: picture as text}}. What doesn't fit is left out, and the watch
        asks again. In the executor."""
        icons: dict[str, str] = {}
        room = SHAPE_BYTES
        for name, text in self._shapes.texts(names).items():
            room -= len(name) + len(text) + 6
            if icons and room < 0:
                break
            icons[name] = text
        return {"icons": icons}

    def entity(self, entity_id: str, ha: object = None) -> dict[str, Any]:
        """The details of one entity."""
        answer = self._style_for(ha).details(self.device(entity_id))
        self._fit_options(answer)
        return answer

    def _with_look(self, entity_id: str, looks: dict[str, Any]) -> Device:
        return Devices.of(self._hass, entity_id, looks.get(entity_id, {}))

    def _has_shapes(self, ha: object) -> bool:
        return ha == 2 and self._shapes.is_ready

    def _style_for(self, ha: object) -> Style:
        if ha == 2:
            return self._styles[2 if self._shapes.is_ready else 1]
        return self._styles[1 if ha == 1 else 0]

    @staticmethod
    def _size(data: Any) -> int:
        return len(json_bytes(data))

    @classmethod
    def _row_cost(cls, row: list[Any]) -> int:
        """The bytes of a row, in steps of three, and its comma."""
        return -(-cls._size(row) // 3) * 3 + 1

    def _fit_options(self, answer: dict[str, Any]) -> None:
        """Cut `opts` so the answer stays under ENTITY_BYTES, with the current option kept."""
        options = answer.get("opts")
        if not isinstance(options, (list, tuple)) or self._size(answer) <= ENTITY_BYTES:
            return
        current = answer.get("val")
        room = ENTITY_BYTES - self._size({**answer, "opts": [], "more": 1})
        if current in options:
            room -= self._size(current) + 1
        kept = []
        for option in options:
            cost = self._size(option) + 1
            if cost > room:
                break
            kept.append(option)
            room -= cost
        if current in options and current not in kept:
            # Later in the list than every kept option, so the order stays.
            kept.append(current)
        answer["opts"] = kept
        answer["more"] = 1
