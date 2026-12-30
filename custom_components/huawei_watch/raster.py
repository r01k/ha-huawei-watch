"""Draws the shape of an icon as the text of which the watch makes a picture."""

from __future__ import annotations

from collections.abc import Iterator
import math
from typing import Final

Point = tuple[float, float]

_SIGNS: Final = "+-"
_DIGITS: Final = "0123456789"
# How many numbers each command of a path takes.
_COUNTS: Final = {
    "M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0,
}  # fmt: skip
# The places of the two flags of an arc: each is one digit, also without a space behind it.
_FLAGS: Final = (3, 4)


class PathReader:
    """Takes the text of an SVG path apart: commands, and the numbers that follow them."""

    def __init__(self, text: str) -> None:
        self._text = text
        self._at = 0

    def commands(self) -> Iterator[tuple[str, list[float]]]:
        """Each command with its numbers; one that is repeated without its letter comes again."""
        letter = ""
        while self._skip():
            char = self._text[self._at]
            if char.isalpha():
                letter = char
                self._at += 1
            elif not letter or letter in "Zz":
                raise ValueError("a number without a command")
            count = _COUNTS[letter.upper()]
            yield letter, [self._number(letter, place) for place in range(count)]
            # More pairs after a move are lines.
            letter = {"M": "L", "m": "l"}.get(letter, letter)

    def _skip(self) -> bool:
        """Go to the next sign; False at the end."""
        while self._at < len(self._text) and self._text[self._at] in " ,\t\r\n":
            self._at += 1
        return self._at < len(self._text)

    def _number(self, letter: str, place: int) -> float:
        self._skip()
        start = self._at
        if letter in "Aa" and place in _FLAGS:
            self._at += 1
        else:
            self._pass_sign()
            self._pass_digits()
            if self._peek() == ".":
                self._at += 1
                self._pass_digits()
            if self._peek() in ("e", "E"):
                self._at += 1
                self._pass_sign()
                self._pass_digits()
        return float(self._text[start : self._at])

    def _peek(self) -> str:
        return self._text[self._at : self._at + 1]

    def _pass_sign(self) -> None:
        if self._peek() and self._peek() in _SIGNS:
            self._at += 1

    def _pass_digits(self) -> None:
        while self._peek() and self._peek() in _DIGITS:
            self._at += 1


class Outline:
    """The outline of a path as closed polygons."""

    # So many straight pieces make a curve, and a full circle.
    CURVE_STEPS: Final = 12
    CIRCLE_STEPS: Final = 48

    def __init__(self, path: str) -> None:
        self.polygons: list[list[Point]] = []
        self._now: Point = (0.0, 0.0)
        self._start: Point = (0.0, 0.0)
        # The last control point, which a smooth curve goes on from.
        self._control: Point | None = None
        self._last = ""
        for letter, numbers in PathReader(path).commands():
            self._draw(letter.upper(), numbers, letter.islower())
            self._last = letter.upper()

    def _draw(self, command: str, numbers: list[float], is_relative: bool) -> None:
        base = self._now if is_relative else (0.0, 0.0)
        if command == "Z":
            self._now = self._start
            return
        if command == "H":
            self._line((base[0] + numbers[0], self._now[1]))
            return
        if command == "V":
            self._line((self._now[0], base[1] + numbers[0]))
            return
        if command == "A":
            self._arc(numbers, (base[0] + numbers[5], base[1] + numbers[6]))
            return
        points = [
            (base[0] + numbers[at], base[1] + numbers[at + 1]) for at in range(0, len(numbers), 2)
        ]
        if command == "M":
            self._now = self._start = points[0]
            self.polygons.append([self._now])
        elif command == "L":
            self._line(points[0])
        else:
            self._curve(command, points)

    def _line(self, end: Point) -> None:
        # A path may go on after Z without a move.
        if self._last == "Z" or not self.polygons:
            self.polygons.append([self._now])
        self.polygons[-1].append(end)
        self._now = end

    def _curve(self, command: str, points: list[Point]) -> None:
        if command in "ST":
            points.insert(0, self._mirrored("CS" if command == "S" else "QT"))
        control = points[-2]
        corners = [self._now, *points]
        for step in range(1, self.CURVE_STEPS + 1):
            self._line(self._between(corners, step / self.CURVE_STEPS))
            self._last = command
        self._control = control

    def _mirrored(self, family: str) -> Point:
        """The first control point of a smooth curve."""
        if self._last not in family or self._control is None:
            return self._now
        return (2 * self._now[0] - self._control[0], 2 * self._now[1] - self._control[1])

    @staticmethod
    def _between(corners: list[Point], part: float) -> Point:
        """The point of a Bezier curve (de Casteljau)."""
        while len(corners) > 1:
            corners = [
                (a[0] + (b[0] - a[0]) * part, a[1] + (b[1] - a[1]) * part)
                for a, b in zip(corners, corners[1:], strict=False)
            ]
        return corners[0]

    def _arc(self, numbers: list[float], end: Point) -> None:
        """An arc of an ellipse (SVG 1.1, F.6.5)."""
        wide, high, turn, is_large, is_clockwise = numbers[:5]
        wide, high = abs(wide), abs(high)
        start = self._now
        if start == end:
            return
        if not wide or not high:
            self._line(end)
            return
        cos, sin = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        half_x, half_y = (start[0] - end[0]) / 2, (start[1] - end[1]) / 2
        # The way between the two points in the unit circle.
        x = (cos * half_x + sin * half_y) / wide
        y = (cos * half_y - sin * half_x) / high
        length = x * x + y * y
        if length > 1:
            wide, high = wide * math.sqrt(length), high * math.sqrt(length)
            x, y = x / math.sqrt(length), y / math.sqrt(length)
            length = 1.0
        away = math.sqrt(max(0.0, 1 / length - 1))
        if bool(is_large) == bool(is_clockwise):
            away = -away
        center_x, center_y = away * y, -away * x
        first = math.atan2(y - center_y, x - center_x)
        sweep = math.atan2(-y - center_y, -x - center_x) - first
        if is_clockwise and sweep < 0:
            sweep += math.tau
        elif not is_clockwise and sweep > 0:
            sweep -= math.tau
        middle = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
        steps = max(2, math.ceil(abs(sweep) / math.tau * self.CIRCLE_STEPS))
        for step in range(1, steps):
            angle = first + sweep * step / steps
            unit_x = (center_x + math.cos(angle)) * wide
            unit_y = (center_y + math.sin(angle)) * high
            self._line(
                (middle[0] + cos * unit_x - sin * unit_y, middle[1] + sin * unit_x + cos * unit_y)
            )
            self._last = "A"
        self._line(end)


class PathRaster:
    """Draws a path of 24 x 24 units, filled as SVG does (nonzero), as SIZE x SIZE pixels.

    The text it makes: the pixels row by row; a lower-case hex digit is the opacity of one pixel, a
    capital letter repeats the pixel before it 1 (A) to 26 (Z) more times."""

    SIZE: Final = 40
    UNITS: Final = 24
    # So many lines are looked at in each row of pixels.
    LINES: Final = 5
    STEPS: Final = 15
    MOST_REPEATS: Final = 26

    def text(self, path: str) -> str:
        """The text of the picture of a path."""
        return self._packed(self._levels(path))

    def _levels(self, path: str) -> list[int]:
        """The opacity of each pixel, 0 to 15."""
        edges = self._edges(path)
        levels: list[int] = []
        for row in range(self.SIZE):
            cover = [0.0] * self.SIZE
            for line in range(self.LINES):
                height = row + (line + 0.5) / self.LINES
                for left, right in self._spans(edges, height):
                    self._add(cover, left, right)
            levels.extend(
                min(self.STEPS, round(part / self.LINES * self.STEPS)) for part in cover
            )
        return levels

    def _edges(self, path: str) -> list[tuple[float, float, float, float, int]]:
        """The sides of the polygons in pixels: top, bottom, x at the top, slope, direction."""
        scale = self.SIZE / self.UNITS
        edges = []
        for polygon in Outline(path).polygons:
            for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1], strict=True):
                if y1 == y2:
                    continue
                way = 1 if y1 < y2 else -1
                if way < 0:
                    x1, y1, x2, y2 = x2, y2, x1, y1
                slope = (x2 - x1) / (y2 - y1)
                edges.append((y1 * scale, y2 * scale, x1 * scale, slope, way))
        return edges

    @staticmethod
    def _spans(
        edges: list[tuple[float, float, float, float, int]], height: float
    ) -> Iterator[tuple[float, float]]:
        """The filled parts of a line."""
        crossings = sorted(
            (x + (height - top) * slope, way)
            for top, bottom, x, slope, way in edges
            if top <= height < bottom
        )
        winding = 0
        left = 0.0
        for x, way in crossings:
            if winding == 0:
                left = x
            winding += way
            if winding == 0:
                yield left, x

    @classmethod
    def _add(cls, cover: list[float], left: float, right: float) -> None:
        """Count a filled part for the pixels that it lies on."""
        left, right = max(0.0, left), min(float(cls.SIZE), right)
        for at in range(int(left), math.ceil(right)):
            cover[at] += min(right, at + 1) - max(left, at)

    @classmethod
    def _packed(cls, levels: list[int]) -> str:
        parts = []
        at = 0
        while at < len(levels):
            end = at + 1
            while end < len(levels) and levels[end] == levels[at]:
                end += 1
            parts.append(cls._run(levels[at], end - at))
            at = end
        return "".join(parts)

    @classmethod
    def _run(cls, level: int, count: int) -> str:
        """The text of `count` equal pixels."""
        text = f"{level:x}"
        count -= 1
        while count > 0:
            step = min(count, cls.MOST_REPEATS)
            text += chr(ord("@") + step)
            count -= step
        return text
