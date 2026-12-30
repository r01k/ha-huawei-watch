"""The colors that Home Assistant's own tile cards show, for watches that ask for them.

From Home Assistant 2026.12.0: the frontend 20261125.4 (color.globals.ts, state_color.ts,
state_active.ts). A watch that asks sends `ha: 1` or more; every other watch colors its tiles by
their tone only. The icons are found by icons.py.

Key: `domain/device_class:state`, `domain/device_class`, `domain:state` or `domain`, most exact
first.
"""

from __future__ import annotations

from typing import Final

_AMBER = "#FFC107"
_BLUE = "#2196F3"
_CYAN = "#00BCD4"
GREEN = "#4CAF50"
_LIGHT_BLUE = "#03A9F4"
ORANGE = "#FF9800"
RED = "#F44336"

# Only what the tone of a row doesn't say: the app itself draws amber, cyan, green and red tones,
# covers blue and heating orange. Weather keeps its gray where Home Assistant's own color is gray or
# too dark for the dark text (night, pouring). A person has no color on its tile card either; a
# battery sensor gets one by its level (styles.py). A light stays amber, whatever color it shines
# in. '' = no color. A key without a state counts while the tile is lit.
COLORS: Final = {
    "binary_sensor/battery:on": RED,
    "binary_sensor/carbon_monoxide:on": RED,
    "binary_sensor/gas:on": RED,
    "binary_sensor/glass_break:on": RED,
    "binary_sensor/heat:on": RED,
    "binary_sensor/lock:on": RED,
    "binary_sensor/moisture:on": RED,
    "binary_sensor/problem:on": RED,
    "binary_sensor/safety:on": RED,
    "binary_sensor/smoke:on": RED,
    "binary_sensor/sound:on": RED,
    "binary_sensor/tamper:on": RED,
    "climate:auto": GREEN,
    "climate:cool": _BLUE,
    "climate:dry": ORANGE,
    "climate:fan_only": _CYAN,
    "climate:heat_cool": _AMBER,
    "humidifier:on": _BLUE,
    "lock:locking": ORANGE,
    "lock:opening": ORANGE,
    "lock:unlocking": ORANGE,
    "media_player": _LIGHT_BLUE,
    "script:on": _AMBER,
    "siren:on": RED,
    "sun:above_horizon": _AMBER,
    "update:on": ORANGE,
    "weather:exceptional": RED,
    "weather:hail": _CYAN,
    "weather:lightning": "#FFEB3B",
    "weather:lightning-rainy": "#CDDC39",
    "weather:rainy": _BLUE,
    "weather:snowy": "#C0E0FF",
    "weather:snowy-rainy": _LIGHT_BLUE,
    "weather:sunny": _AMBER,
    "weather:windy": GREEN,
    "weather:windy-variant": GREEN,
}
