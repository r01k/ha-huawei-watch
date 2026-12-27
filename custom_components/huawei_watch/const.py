"""Constants of the Huawei Watch integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "huawei_watch"

CONF_NAME: Final = "name"
CONF_MODEL: Final = "model"
CONF_USER_ID: Final = "user_id"
CONF_KEY_HASH: Final = "key_hash"
CONF_TILES: Final = "tiles"
CONF_LOOKS: Final = "looks"

PAIR_URL: Final = "/api/huawei_watch/pair"
WATCH_URL: Final = "/api/huawei_watch/watch"
MAX_BODY: Final = 4096
LABEL_NAME: Final = "Huawei Watch"
TEXT_LIMIT: Final = 32

# What the integration itself may call for a tile: domain -> service -> data fields.
# A group is switched through homeassistant.*, so the call domain is mapped here.
ACTIONS: Final[dict[str, dict[str, tuple[str, ...]]]] = {
    "light": {"turn_on": ("brightness_pct",), "turn_off": ()},
    "fan": {"turn_on": (), "turn_off": (), "set_percentage": ("percentage",)},
    "switch": {"turn_on": (), "turn_off": ()},
    "input_boolean": {"turn_on": (), "turn_off": ()},
    "automation": {"turn_on": (), "turn_off": ()},
    "siren": {"turn_on": (), "turn_off": ()},
    "humidifier": {"turn_on": (), "turn_off": ()},
    "group": {"turn_on": (), "turn_off": ()},
    "cover": {
        "open_cover": (),
        "close_cover": (),
        "stop_cover": (),
        "set_cover_position": ("position",),
    },
    "lock": {"lock": (), "unlock": ()},
    "climate": {
        "set_temperature": (
            "temperature",
            "target_temp_low",
            "target_temp_high",
            "hvac_mode",
        ),
        "set_hvac_mode": ("hvac_mode",),
    },
    "scene": {"turn_on": ()},
    "script": {"turn_on": ()},
    "button": {"press": ()},
    "input_button": {"press": ()},
    "timer": {"start": (), "pause": (), "cancel": ()},
    "number": {"set_value": ("value",)},
    "input_number": {"set_value": ("value",)},
    "select": {"select_option": ("option",)},
    "input_select": {"select_option": ("option",)},
}
CALL_DOMAIN: Final = {"group": "homeassistant"}

# Shown on a tile but never acted on.
INFO_DOMAINS: Final = (
    "sensor",
    "binary_sensor",
    "input_text",
    "text",
    "sun",
    "weather",
    "person",
    "device_tracker",
    "media_player",
    "update",
)
SUPPORTED_DOMAINS: Final = sorted({*ACTIONS, *INFO_DOMAINS})
