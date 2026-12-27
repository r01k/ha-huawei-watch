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
    SelectSelectorMode,
)

from .api import DATA_DESK, async_register
from .const import (
    CONF_KEY_HASH,
    CONF_LOOKS,
    CONF_MODEL,
    CONF_NAME,
    CONF_TILES,
    CONF_USER_ID,
    DOMAIN,
    LABEL_NAME,
    SUPPORTED_DOMAINS,
)
from .looks import COLORS, Looks
from .pairing import PairingDesk, PairRequest
from .watch import hash_key

CONF_CODE = "code"
CONF_WATCH = "watch"
CONF_TILE = "tile"
CONF_COLOR = "color"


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
    """Change the user and the tiles of a watch, and the name and color of a tile."""

    def __init__(self) -> None:
        self._tile: str | None = None

    def _tiles(self) -> list[str]:
        """The list as it is at this moment."""
        return list(self.config_entry.options.get(CONF_TILES, []))

    def _shown_name(self, entity_id: str) -> str:
        """The look's name, else Home Assistant's name, else the id."""
        name = Looks(self.config_entry.options).of(entity_id).get(CONF_NAME)
        return name or self._ha_name(entity_id)

    def _ha_name(self, entity_id: str) -> str:
        state = self.hass.states.get(entity_id)
        if state is None:
            return entity_id
        return state.attributes.get("friendly_name") or entity_id

    def _closing(self) -> ConfigFlowResult:
        """Close the dialog with the options as they are."""
        return self.async_create_entry(data=dict(self.config_entry.options))

    def _options_with(self, looks: dict[str, dict[str, str]]) -> dict[str, Any]:
        """The options as they are now, with these looks (no key when there are none)."""
        options = {k: v for k, v in self.config_entry.options.items() if k != CONF_LOOKS}
        if looks:
            options[CONF_LOOKS] = looks
        return options

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The menu; with an empty list there is only the list to change."""
        if not self._tiles():
            return await self.async_step_tiles()
        return self.async_show_menu(step_id="init", menu_options=["tiles", "look"])

    async def async_step_tiles(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The user and the tiles again."""
        entry = self.config_entry
        if user_input is not None:
            tiles = clean_ids(user_input[CONF_TILES])
            data = {**entry.data, CONF_USER_ID: user_input[CONF_USER_ID]}
            self.hass.config_entries.async_update_entry(entry, data=data)
            # The options as they are now: a look saved while this dialog was open stays.
            options = self._options_with(Looks(entry.options).without_missing(tiles))
            options[CONF_TILES] = tiles
            return self.async_create_entry(data=options)
        schema = await watch_schema(self.hass, entry.data[CONF_USER_ID], self._tiles())
        return self.async_show_form(step_id="tiles", data_schema=schema)

    async def async_step_look(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Choose the tile whose name and color change."""
        tiles = self._tiles()
        if not tiles:
            return self._closing()
        errors = {}
        if user_input is not None:
            if user_input[CONF_TILE] in tiles:
                self._tile = user_input[CONF_TILE]
                return await self.async_step_edit()
            errors["base"] = "tile_gone"
        options = [{"value": i, "label": "%s (%s)" % (self._shown_name(i), i)} for i in tiles]
        picker = SelectSelector(SelectSelectorConfig(options=options))
        schema = probatio.Schema({probatio.Required(CONF_TILE): picker})
        return self.async_show_form(step_id="look", data_schema=schema, errors=errors)

    def _edit_schema(self, values: dict[str, str]) -> probatio.Schema:
        """The two fields, with suggested values (not defaults: a cleared field stays empty)."""
        selectors = {
            CONF_NAME: str,
            CONF_COLOR: SelectSelector(
                SelectSelectorConfig(
                    options=list(COLORS),
                    mode=SelectSelectorMode.DROPDOWN,
                    translation_key="color",
                )
            ),
        }
        fields: dict[Any, Any] = {}
        for key, selector in selectors.items():
            description = {"suggested_value": values[key]} if values.get(key) else None
            fields[probatio.Optional(key, description=description)] = selector
        return probatio.Schema(fields)

    async def async_step_edit(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Name and color of the chosen tile; both empty removes the look."""
        entry = self.config_entry
        tile = self._tile
        if tile is None or tile not in self._tiles():
            # The tile left the list meanwhile: the choice comes again, with the error.
            return await self.async_step_look({CONF_TILE: ""})
        values = Looks(entry.options).of(tile)
        if user_input is not None:
            values = {k: user_input.get(k) or "" for k in (CONF_NAME, CONF_COLOR)}
            fields = {
                CONF_NAME: Looks.clean_name(values[CONF_NAME]),
                CONF_COLOR: values[CONF_COLOR],
            }
            looks = Looks(entry.options).with_look(tile, fields)
            options = self._options_with(looks)
            self.hass.config_entries.async_update_entry(entry, options=options)
            return await self.async_step_saved()
        return self.async_show_form(
            step_id="edit",
            data_schema=self._edit_schema(values),
            description_placeholders={"name": self._ha_name(tile), "entity_id": tile},
        )

    async def async_step_saved(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Saved: another tile, or done."""
        return self.async_show_menu(step_id="saved", menu_options=["look", "done"])

    async def async_step_done(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Close with the options as they are."""
        return self._closing()
