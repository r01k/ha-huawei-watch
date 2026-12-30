"""The icons that every watch app has pictures of. Those that don't ask for Home Assistant's own
(ha_look.py) get them on their tiles, and the control screens of all apps use them.

Key: as in ha_look.py. tests/tools/make-shapes.js and tests/app-preview/units.js read this
table.
"""

from __future__ import annotations

from typing import Final

# For everything that has no icon here.
FALLBACK: Final = "help-circle-outline"

ICONS: Final = {
    "light": "lightbulb",
    "switch": "toggle-switch",
    "switch/outlet": "power-plug",
    "input_boolean": "toggle-switch-outline",
    "automation": "robot",
    "siren": "bullhorn",
    "humidifier": "air-humidifier",
    "group": "google-circles-communities",
    "fan": "fan",
    "cover": "blinds",
    "cover:open": "blinds-open",
    "cover/garage": "garage",
    "cover/garage:open": "garage-open",
    "lock": "lock",
    "lock:unlocked": "lock-open-variant",
    "lock:open": "lock-open-variant",
    "lock:jammed": "lock-alert",
    "climate": "thermostat",
    "scene": "palette",
    "script": "script-text",
    "button": "gesture-tap-button",
    "input_button": "gesture-tap-button",
    "timer": "timer-outline",
    "number": "numeric",
    "input_number": "numeric",
    "select": "format-list-bulleted",
    "input_select": "format-list-bulleted",
    "binary_sensor": "eye",
    "binary_sensor/motion": "motion-sensor",
    "binary_sensor/door": "door-closed",
    "binary_sensor/door:on": "door-open",
    "sensor": "gauge",
    "sensor/temperature": "thermometer",
    "sensor/humidity": "water-percent",
    "sensor/battery": "battery",
    "sensor/power": "flash",
    "sun": "white-balance-sunny",
    "weather": "weather-partly-cloudy",
    "person": "account",
    "device_tracker": "map-marker",
    "media_player": "play-circle-outline",
    "input_text": "form-textbox",
    "text": "form-textbox",
    "update": "package-up",
}
