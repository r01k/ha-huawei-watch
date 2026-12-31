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
CONF_ASK: Final = "ask"
CONF_PAGES: Final = "pages"

PAIR_URL: Final = "/api/huawei_watch/pair"
WATCH_URL: Final = "/api/huawei_watch/watch"
MAX_BODY: Final = 4096
LABEL_NAME: Final = "Huawei Watch"
TEXT_LIMIT: Final = 32
