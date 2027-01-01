"""The dialogs of pairing (Add integration, Reconfigure) and the options (tiles)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
import logging
import secrets
from typing import Any

import probatio

from homeassistant.auth.models import User
from homeassistant.components.http import KEY_HASS_USER
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    FlowType,
    OptionsFlow,
)
from homeassistant.core import HomeAssistant, callback, valid_entity_id
from homeassistant.helpers import entity_registry as er, label_registry as lr
from homeassistant.helpers.http import current_request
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
)
from .devices import Devices
from .pairing import PairingDesk, PairRequest
from .tile_form import SWITCH, TileForm, TileLists, TileProblem, TileYaml
from .tile_list import TileList
from .watch import hash_key

_LOGGER = logging.getLogger(__name__)

CONF_CODE = "code"
CONF_WATCH = "watch"


def clean_ids(ids: list[str]) -> list[str]:
    """Only valid entity ids of supported domains, once each, in order."""
    good = [i for i in ids if valid_entity_id(i) and i.split(".")[0] in Devices.DOMAINS]
    return list(dict.fromkeys(good))


def labelled_ids(hass: HomeAssistant) -> list[str]:
    """The entities carrying the label "Huawei Watch", if the label exists."""
    label = lr.async_get(hass).async_get_label_by_name(LABEL_NAME)
    if label is None:
        return []
    entries = er.async_entries_for_label(er.async_get(hass), label.label_id)
    return clean_ids(sorted(e.entity_id for e in entries))


class HuaweiWatchConfigFlow(ConfigFlow, domain=DOMAIN):
    """Pairs a watch: the code it shows is typed here."""

    VERSION = 1

    def __init__(self) -> None:
        self._request: PairRequest | None = None
        self._key = secrets.token_urlsafe(32)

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

    async def _ask_code(
        self,
        step_id: str,
        user_input: dict[str, Any] | None,
        claimed: Callable[[], Awaitable[ConfigFlowResult]],
        placeholders: dict[str, str] | None = None,
    ) -> ConfigFlowResult:
        """The form for the code the watch shows; `claimed` goes on once a watch has it."""
        desk = self._desk()
        errors: dict[str, str] = {}
        if user_input is not None:
            self._request = desk.claim(user_input[CONF_CODE].strip(), self.flow_id)
            if self._request is not None:
                return await claimed()
            errors[CONF_CODE] = "unknown_code"
        return self.async_show_form(
            step_id=step_id,
            data_schema=probatio.Schema({probatio.Required(CONF_CODE): str}),
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Add integration: type the code the watch shows."""
        return await self._ask_code("user", user_input, self.async_step_which)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Reconfigure in the menu of a watch: type the code, and it is paired again."""
        entry = self._entry(self.context["entry_id"])
        if entry is None:
            return self.async_abort(reason="expired")

        async def claimed() -> ConfigFlowResult:
            return await self._pair_again(entry)

        return await self._ask_code("reconfigure", user_input, claimed, {"watch": entry.title})

    async def async_step_which(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """A new watch, or one that is already here; the first one is always new."""
        if not self.hass.config_entries.async_entries(DOMAIN):
            return await self.async_step_setup()
        self._desk()
        return self.async_show_menu(step_id="which", menu_options=["setup", "again"])

    async def async_step_again(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Choose the existing watch that is paired again."""
        self._desk()
        if user_input is None:
            entries = self.hass.config_entries.async_entries(DOMAIN)
            options = [{"value": e.entry_id, "label": e.title} for e in entries]
            picker = SelectSelector(SelectSelectorConfig(options=options))
            schema = probatio.Schema({probatio.Required(CONF_WATCH): picker})
            return self.async_show_form(step_id="again", data_schema=schema)
        return await self._pair_again(self._entry(user_input[CONF_WATCH]))

    def _entry(self, entry_id: str) -> ConfigEntry | None:
        """The entry of a watch, or None when it was deleted meanwhile."""
        return self.hass.config_entries.async_get_entry(entry_id)

    async def _pair_again(self, entry: ConfigEntry | None) -> ConfigFlowResult:
        """Give an existing watch a new key and link it to whoever pairs it; its tiles stay."""
        desk = self._desk()
        if entry is None or not self._alive(desk):
            return self.async_abort(reason="expired")
        assert self._request is not None
        data = {**entry.data, **await self._link()}
        self.hass.config_entries.async_update_entry(entry, data=data)
        desk.approve(self._request, self._key)
        return self.async_abort(reason="paired_again")

    async def async_step_setup(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """A new watch: it is linked to whoever pairs it. Its tiles are chosen afterwards, so that
        nobody has to keep the watch awake meanwhile."""
        request = self._request
        if not self._alive(self._desk()):
            return self.async_abort(reason="expired")
        assert request is not None
        return self.async_create_entry(
            title=request.name or "Huawei Watch",
            data={
                CONF_NAME: request.name,
                CONF_MODEL: request.model,
                **await self._link(),
            },
            options={CONF_TILES: labelled_ids(self.hass)},
        )

    async def _link(self) -> dict[str, Any]:
        """What ties a watch to this pairing: whoever pairs it, and the new key."""
        user = await self._person()
        return {
            CONF_USER_ID: user.id if user else None,
            CONF_KEY_HASH: hash_key(self._key),
        }

    async def _person(self) -> User | None:
        """Whoever is signed in where the code was typed, else the owner of Home Assistant."""
        web = current_request.get()
        if web is not None and KEY_HASS_USER in web:
            return web[KEY_HASS_USER]
        return await self.hass.auth.async_get_owner()

    async def async_on_create_entry(self, result: ConfigFlowResult) -> ConfigFlowResult:
        """The entry is loaded: only now the watch gets its key, so that the key always works.
        Then the dialog goes on with the tiles."""
        assert self._request is not None
        self._desk().approve(self._request, self._key)
        entry = result["result"]
        try:
            step = await self.hass.config_entries.options.async_init(
                entry.entry_id, data={}
            )
        except Exception:
            # The watch is paired all the same; the dialog ends and says where the tiles are.
            _LOGGER.exception("The dialog for the tiles could not be opened")
            return result
        result["next_flow"] = (FlowType.OPTIONS_FLOW, step["flow_id"])
        return result

    def _alive(self, desk: PairingDesk) -> bool:
        """The request is still here and still belongs to this dialog."""
        request = self._request
        return (
            request is not None
            and desk.get(request.token) is request
            and request.flow_id == self.flow_id
        )


class HuaweiWatchOptionsFlow(OptionsFlow):
    """Change the tiles of a watch."""

    def __init__(self) -> None:
        # What the open dialog started with: the watch can change the list meanwhile.
        self._shown: list[str] = []
        self._form: TileForm | None = None

    @property
    def _list(self) -> TileList:
        """The list as it is at this moment."""
        return TileList(self.config_entry.options)

    def _save(self, options: dict[str, Any]) -> ConfigFlowResult:
        """Save the options and close the dialog."""
        self.hass.config_entries.async_update_entry(self.config_entry, options=options)
        return self.async_create_entry(data=options)

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The tiles; right after pairing many at once
        (HuaweiWatchConfigFlow.async_on_create_entry)."""
        if user_input is not None or self._takes_over():
            return await self.async_step_first()
        return await self.async_step_tiles()

    def _takes_over(self) -> bool:
        """Whether the dialog that was made ready after pairing still waits; this one replaces it.
        The frontend is told of that one but opens a new one (seen with 2026.12)."""
        dialogs = self.hass.config_entries.options
        entry_id = self.config_entry.entry_id
        waiting = [
            flow["flow_id"]
            for flow in dialogs.async_progress_by_handler(entry_id)
            if flow["step_id"] == "first"
        ]
        for flow_id in waiting:
            dialogs.async_abort(flow_id)
        return bool(waiting)

    async def async_step_first(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Right after pairing: only the tiles, many at once."""
        if user_input is not None:
            # Only what he changed: what the watch did while this dialog was open stays.
            wanted = clean_ids(user_input[CONF_TILES])
            return self._save(self._list.merged(self._shown, wanted))
        self._shown = self._list.ids
        entities = EntitySelector(
            EntitySelectorConfig(domain=Devices.DOMAINS, multiple=True, reorder=True)
        )
        schema = {probatio.Optional(CONF_TILES, default=self._shown): entities}
        return self.async_show_form(
            step_id="first",
            data_schema=probatio.Schema(schema),
            description_placeholders={"watch": self.config_entry.title},
        )

    async def async_step_tiles(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The tiles as a list for each page."""
        return self._edit(TileLists, user_input)

    async def async_step_yaml(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The tiles as YAML."""
        return self._edit(TileYaml, user_input)

    def _edit(self, kind: type[TileForm], user_input: dict[str, Any] | None) -> ConfigFlowResult:
        """One of the two forms. What can't be saved stays in it, with the reason."""
        if self._form is None or user_input is None:
            self._form = kind(self.hass, self._list)
            return self._show(self._form)
        try:
            if user_input.get(SWITCH):
                pages = self._form.left(user_input)
                other = TileYaml if kind is TileLists else TileLists
                self._form = other(self.hass, self._form.shown, pages)
                return self._show(self._form)
            pages = self._form.read(user_input)
            return self._save(self._list.edited(self._form.shown, pages))
        except TileProblem as problem:
            return self._show(self._form, user_input, problem)

    def _show(
        self,
        form: TileForm,
        sent: dict[str, Any] | None = None,
        problem: TileProblem | None = None,
    ) -> ConfigFlowResult:
        """One of the two forms; with what was sent when that couldn't be saved."""
        # The frontend shows an error only when all that its text names is there.
        places = {"watch": self.config_entry.title, "tile": "", "line": ""}
        return self.async_show_form(
            step_id=form.STEP,
            data_schema=form.schema(sent),
            errors={problem.form_field: problem.key} if problem else {},
            description_placeholders={**places, **(problem.places if problem else {})},
        )
