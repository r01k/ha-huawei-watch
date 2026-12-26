"""The Add integration dialog (pairing) and the options dialog (user and tiles)."""

from __future__ import annotations

import secrets
from typing import Any

import probatio

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import HomeAssistant, callback, valid_entity_id
from homeassistant.helpers import entity_registry as er, label_registry as lr
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    SelectSelector,
    SelectSelectorConfig,
)

from .api import DATA_DESK, async_register
from .const import (
    CONF_KEY_HASH,
    CONF_MODEL,
    CONF_NAME,
    CONF_TILES,
    CONF_USER_ID,
    DOMAIN,
    LABEL_NAME,
    SUPPORTED_DOMAINS,
)
from .pairing import PairingDesk, PairRequest
from .watch import hash_key

CONF_CODE = "code"
CONF_WATCH = "watch"


def clean_ids(ids: list[str]) -> list[str]:
    """Only valid entity ids of supported domains, once each, in order."""
    good = [i for i in ids if valid_entity_id(i) and i.split(".")[0] in SUPPORTED_DOMAINS]
    return list(dict.fromkeys(good))


def labelled_ids(hass: HomeAssistant) -> list[str]:
    """The entities carrying the label "Huawei Watch", if the label exists."""
    label = lr.async_get(hass).async_get_label_by_name(LABEL_NAME)
    if label is None:
        return []
    entries = er.async_entries_for_label(er.async_get(hass), label.label_id)
    return clean_ids(sorted(e.entity_id for e in entries))


async def watch_schema(
    hass: HomeAssistant, user_id: str | None, tiles: list[str]
) -> probatio.Schema:
    """The user and the tiles: the same two fields in the dialog and in the options."""
    users = await hass.auth.async_get_users()
    options = [
        {"value": u.id, "label": u.name or u.id}
        for u in users
        if u.is_active and not u.system_generated
    ]
    user_key = probatio.Required(CONF_USER_ID)
    if user_id is not None:
        user_key = probatio.Required(CONF_USER_ID, default=user_id)
    entities = EntitySelector(
        EntitySelectorConfig(domain=SUPPORTED_DOMAINS, multiple=True, reorder=True)
    )
    return probatio.Schema(
        {
            user_key: SelectSelector(SelectSelectorConfig(options=options)),
            probatio.Optional(CONF_TILES, default=tiles): entities,
        }
    )


class HuaweiWatchConfigFlow(ConfigFlow, domain=DOMAIN):
    """Pairs a watch: the code it shows is typed here."""

    VERSION = 1

    def __init__(self) -> None:
        self._request: PairRequest | None = None

    def _desk(self) -> PairingDesk:
        """The desk, with this dialog marked as just advanced."""
        desk = async_register(self.hass)
        desk.stamp(self.flow_id)
        return desk

    @callback
    def async_remove(self) -> None:
        """An unfinished dialog hands its request back to waiting."""
        desk = self.hass.data.get(DATA_DESK)
        if desk is not None:
            desk.release(self.flow_id)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """The options dialog."""
        return HuaweiWatchOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Type the code the watch shows."""
        desk = self._desk()
        errors: dict[str, str] = {}
        if user_input is not None:
            self._request = desk.claim(user_input[CONF_CODE].strip(), self.flow_id)
            if self._request is not None:
                if self.hass.config_entries.async_entries(DOMAIN):
                    return await self.async_step_which()
                return await self.async_step_setup()
            errors[CONF_CODE] = "unknown_code"
        schema = probatio.Schema({probatio.Required(CONF_CODE): str})
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_which(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """A new watch, or one that is already here."""
        self._desk()
        return self.async_show_menu(step_id="which", menu_options=["setup", "again"])

    async def async_step_again(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Give an existing watch a new key; its tiles and user stay."""
        desk = self._desk()
        entries = self.hass.config_entries.async_entries(DOMAIN)
        if user_input is None:
            options = [{"value": e.entry_id, "label": e.title} for e in entries]
            picker = SelectSelector(SelectSelectorConfig(options=options))
            schema = probatio.Schema({probatio.Required(CONF_WATCH): picker})
            return self.async_show_form(step_id="again", data_schema=schema)
        entry = self.hass.config_entries.async_get_entry(user_input[CONF_WATCH])
        if entry is None or not self._alive(desk):
            return self.async_abort(reason="expired")
        assert self._request is not None
        key = secrets.token_urlsafe(32)
        data = {**entry.data, CONF_KEY_HASH: hash_key(key)}
        self.hass.config_entries.async_update_entry(entry, data=data)
        desk.approve(self._request, key)
        return self.async_abort(reason="paired_again")

    async def async_step_setup(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """A new watch: the user it acts as and its tiles."""
        desk = self._desk()
        request = self._request
        assert request is not None
        if user_input is None:
            schema = await watch_schema(self.hass, None, labelled_ids(self.hass))
            who = f"{request.name} ({request.model})" if request.model else request.name
            return self.async_show_form(
                step_id="setup",
                data_schema=schema,
                description_placeholders={"watch": who or "A watch"},
            )
        if not self._alive(desk):
            return self.async_abort(reason="expired")
        # The key is made now and approved before this call returns, so the removal of the
        # dialog leaves the request alone.
        key = secrets.token_urlsafe(32)
        desk.approve(request, key)
        return self.async_create_entry(
            title=request.name or "Huawei Watch",
            data={
                CONF_NAME: request.name,
                CONF_MODEL: request.model,
                CONF_USER_ID: user_input[CONF_USER_ID],
                CONF_KEY_HASH: hash_key(key),
            },
            options={CONF_TILES: clean_ids(user_input[CONF_TILES])},
        )

    def _alive(self, desk: PairingDesk) -> bool:
        """The request is still here and still belongs to this dialog."""
        request = self._request
        return (
            request is not None
            and desk.get(request.token) is request
            and request.flow_id == self.flow_id
        )


class HuaweiWatchOptionsFlow(OptionsFlow):
    """Change the user and the tiles of a watch."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The user and the tiles again."""
        entry = self.config_entry
        if user_input is not None:
            data = {**entry.data, CONF_USER_ID: user_input[CONF_USER_ID]}
            self.hass.config_entries.async_update_entry(entry, data=data)
            return self.async_create_entry(data={CONF_TILES: clean_ids(user_input[CONF_TILES])})
        schema = await watch_schema(
            self.hass, entry.data[CONF_USER_ID], list(entry.options.get(CONF_TILES, []))
        )
        return self.async_show_form(step_id="init", data_schema=schema)
