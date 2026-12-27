"""The two views of the watch: pairing and requests."""

from __future__ import annotations

from functools import partial
from http import HTTPStatus
import hmac
import json
from typing import Any

from aiohttp import web

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers.http import KEY_HASS, HomeAssistantView
from homeassistant.util.hass_dict import HassKey

from .const import (
    CONF_KEY_HASH,
    CONF_USER_ID,
    DOMAIN,
    MAX_BODY,
    PAIR_URL,
    TEXT_LIMIT,
    WATCH_URL,
)
from .pairing import DeskClosed, DeskFull, PairingDesk
from .watch import hash_key

DATA_DESK: HassKey[PairingDesk] = HassKey(DOMAIN)


def async_register(hass: HomeAssistant) -> PairingDesk:
    """Register the views once and return the desk."""
    desk = hass.data.get(DATA_DESK)
    if desk is None:
        desk = hass.data[DATA_DESK] = PairingDesk()
        hass.http.register_view(PairView(desk))
        hass.http.register_view(WatchView())
    return desk


def _no_constant(name: str) -> float:
    """NaN and Infinity are no JSON, and NaN passes every range check of a service."""
    raise ValueError(name)


async def _read(request: web.Request) -> dict[str, Any] | None:
    """The JSON object of the body, or None when it is not one."""
    try:
        body = await request.json(loads=partial(json.loads, parse_constant=_no_constant))
    except ValueError:
        return None
    return body if isinstance(body, dict) else None


def _clean(value: object) -> str:
    """Printable characters only, cut to 32."""
    text = value if isinstance(value, str) else ""
    return "".join(c for c in text if c.isprintable())[:TEXT_LIMIT]


def _answer(
    view: HomeAssistantView, body: dict[str, Any] | None, data: dict[str, Any], status: int
) -> web.Response:
    """The answer of a view. The watch's network doesn't hand over every HTTP status, so a watch
    that sends `wrap` gets a refusal as 200 with the status as the first field of the body."""
    if body and body.get("wrap") == 1 and status != HTTPStatus.OK:
        return view.json({"status": int(status), **data})
    return view.json(data, status)


class PairView(HomeAssistantView):
    """The watch asks for a code and then waits for the key. No login: see the plan."""

    url = PAIR_URL
    name = "api:huawei_watch:pair"
    requires_auth = False
    max_body_size = MAX_BODY

    def __init__(self, desk: PairingDesk) -> None:
        self._desk = desk

    async def post(self, request: web.Request) -> web.Response:
        """Start a request, or ask for the state of one."""
        body = await _read(request)
        if body is None:
            return self.json({"error": "malformed"}, HTTPStatus.BAD_REQUEST)
        if "token" in body:
            return self._poll(body)
        try:
            made = self._desk.create(_clean(body.get("name")), _clean(body.get("model")))
        except DeskClosed:
            return _answer(self, body, {}, HTTPStatus.NOT_FOUND)
        except DeskFull:
            return _answer(self, body, {}, HTTPStatus.TOO_MANY_REQUESTS)
        return self.json({"token": made.token, "code": made.code})

    def _poll(self, body: dict[str, Any]) -> web.Response:
        token = body["token"]
        found = self._desk.get(token) if isinstance(token, str) else None
        if found is None:
            return _answer(self, body, {}, HTTPStatus.NOT_FOUND)
        if found.approved:
            return self.json({"state": "paired", "key": found.key})
        return self.json({"state": "claimed" if found.typed else "waiting"})


class WatchView(HomeAssistantView):
    """The requests of a paired watch. The key is in the body, so no proxy logs it."""

    url = WATCH_URL
    name = "api:huawei_watch:watch"
    requires_auth = False
    max_body_size = MAX_BODY

    async def post(self, request: web.Request) -> web.Response:
        """Find the entry of the key and let its watch answer."""
        hass = request.app[KEY_HASS]
        body = await _read(request)
        key = body.get("key") if body else None
        if body is None or not isinstance(key, str) or not key.isascii():
            return self.json({"error": "malformed"}, HTTPStatus.BAD_REQUEST)
        digest = hash_key(key)
        found = None
        for entry in hass.config_entries.async_entries(DOMAIN):
            stored = entry.data.get(CONF_KEY_HASH)
            if stored and hmac.compare_digest(digest, stored):
                found = entry
        user = None
        if found is not None:
            user = await hass.auth.async_get_user(found.data[CONF_USER_ID])
        if found is None or user is None or not user.is_active:
            return _answer(self, body, {}, HTTPStatus.GONE)
        hass.data[DATA_DESK].drop_key(key)
        if found.state is not ConfigEntryState.LOADED:
            return _answer(self, body, {}, HTTPStatus.SERVICE_UNAVAILABLE)
        status, answer = await found.runtime_data.handle(body)
        return _answer(self, body, answer, status)
