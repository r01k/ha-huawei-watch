"""The rows of the watch's tiles: the templates that build A of the watch app sent."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.template import Template

from .scripts import ScriptFields

MAX_ROWS = 41
# Bytes of tile text at which no more rows are added: the reply escapes every quote again.
TEXT_BYTES = 5200
# The details of one entity stay under 6 KB, with room for the wrapper of a call's answer.
ENTITY_BYTES = 6000

# Key: icon. A key is `domain`, `domain/device_class`, `domain:state` or
# `domain/device_class:state`; the template tries them in that order, most exact first.
ICONS = (
    "'light': 'lightbulb', 'switch': 'toggle-switch', 'switch/outlet': 'power-plug', "
    "'input_boolean': 'toggle-switch-outline', 'automation': 'robot', 'siren': 'bullhorn', "
    "'humidifier': 'air-humidifier', 'group': 'google-circles-communities', 'fan': 'fan', "
    "'cover': 'blinds', 'cover:open': 'blinds-open', 'cover/garage': 'garage', "
    "'cover/garage:open': 'garage-open', 'lock': 'lock', 'lock:unlocked': 'lock-open-variant', "
    "'lock:open': 'lock-open-variant', 'lock:jammed': 'lock-alert', 'climate': 'thermostat', "
    "'scene': 'palette', 'script': 'script-text', 'button': 'gesture-tap-button', "
    "'input_button': 'gesture-tap-button', 'timer': 'timer-outline', 'number': 'numeric', "
    "'input_number': 'numeric', 'select': 'format-list-bulleted', "
    "'input_select': 'format-list-bulleted', 'binary_sensor': 'eye', "
    "'binary_sensor/motion': 'motion-sensor', 'binary_sensor/door': 'door-closed', "
    "'binary_sensor/door:on': 'door-open', 'sensor': 'gauge', "
    "'sensor/temperature': 'thermometer', 'sensor/humidity': 'water-percent', "
    "'sensor/battery': 'battery', 'sensor/power': 'flash', 'sun': 'white-balance-sunny', "
    "'weather': 'weather-partly-cloudy', 'person': 'account', 'device_tracker': 'map-marker', "
    "'media_player': 'play-circle-outline', 'input_text': 'form-textbox', "
    "'text': 'form-textbox', 'update': 'package-up'"
)
ROW = (
    "{% set d = e.split('.')[0] %}{% set s = states(e) %}"
    "{% set dc = state_attr(e, 'device_class') or '' %}"
    "{% set feat = state_attr(e, 'supported_features') | int(0) %}"
    "{% set press = d in ['scene', 'script', 'button', 'input_button'] %}"
    "{% set gone = s in ['unavailable', 'unknown'] and not (press and s == 'unknown') %}"
    "{% set r = namespace(tone='', text='', act='info', detail='', state=s, left=0) %}"
    "{% if gone %}{% set r.tone = 'off' %}{% set r.text = 'Unavailable' %}"
    "{% set r.act = 'none' %}"
    "{% elif d == 'light' %}{% set modes = state_attr(e, 'supported_color_modes') or [] %}"
    "{% set dim = modes | reject('in', ['onoff', 'unknown']) | list | length > 0 %}"
    "{% set r.act = 'switch' %}"
    "{% if s == 'on' %}{% set r.tone = 'amber' %}{% endif %}"
    "{% if dim %}{% set r.detail = 'bar' %}{% endif %}"
    "{% if dim and s == 'on' %}"
    "{% set r.text = (((state_attr(e, 'brightness') | int(0)) * 100 / 255) | round | int) ~ '"
    " %' %}{% endif %}"
    "{% elif d in ['switch', 'input_boolean', 'automation', 'siren', 'humidifier'] or (d =="
    " 'group' and s in ['on', 'off']) %}{% set r.act = 'switch' %}"
    "{% if s == 'on' %}{% set r.tone = 'amber' %}{% endif %}"
    "{% elif d == 'fan' %}{% set speeds = (feat | bitwise_and(1)) > 0 %}"
    "{% set r.act = 'switch' %}"
    "{% if s == 'on' %}{% set r.tone = 'cyan' %}{% endif %}"
    "{% if speeds %}{% set r.detail = 'bar' %}{% endif %}"
    "{% if speeds and s == 'on' and state_attr(e, 'percentage') is number %}"
    "{% set r.text = (state_attr(e, 'percentage') | round | int) ~ ' %' %}{% endif %}"
    "{% elif d == 'cover' %}{% set pos = (feat | bitwise_and(4)) > 0 %}"
    "{% set moving = s in ['opening', 'closing'] %}"
    "{% set cp = state_attr(e, 'current_position') %}"
    "{% if s != 'closed' %}{% set r.tone = 'purple' %}{% endif %}"
    "{% if pos and not moving and cp is number %}{% set r.text = (cp | round | int) ~ ' %' %}"
    "{% else %}{% set r.text = state_translated(e) %}{% endif %}"
    "{% set kind = 'cover' if dc in ['awning', 'blind', 'curtain', 'shade', 'shutter', 'window']"
    " else 'door' %}"
    "{% if moving %}{% set r.act = 'stop' if (feat | bitwise_and(8)) > 0 else 'none' %}"
    "{% elif s == 'closed' %}"
    "{% set r.act = kind if (feat | bitwise_and(1)) > 0 else 'info' %}"
    "{% else %}{% set r.act = kind if (feat | bitwise_and(2)) > 0 else 'info' %}{% endif %}"
    "{% if pos %}{% set r.detail = 'bar' %}"
    "{% elif (feat | bitwise_and(11)) > 0 %}{% set r.detail = 'cover' %}{% endif %}"
    "{% elif d == 'lock' %}{% set r.act = 'lock' %}{% set r.text = state_translated(e) %}"
    "{% set r.tone = 'green' if s == 'locked' else 'red' %}"
    "{% elif d == 'climate' %}{% set r.act = 'climate' %}"
    "{% if s != 'off' %}{% set r.tone = 'orange' %}{% endif %}"
    "{% set cur = state_attr(e, 'current_temperature') %}"
    "{% if cur is number %}{% set r.text = cur ~ (' ' if deg | length > 1 else '') ~ deg %}"
    "{% else %}{% set r.text = state_translated(e) %}{% endif %}"
    "{% elif press %}{% set r.act = 'run' if d == 'script' else 'press' %}"
    "{% set ran = state_attr(e, 'last_triggered') if d == 'script' else s %}"
    "{% set r.state = (as_timestamp(ran, 0) | int) | string %}"
    "{% elif d == 'timer' %}{% set r.act = 'timer' %}"
    "{% if s == 'active' %}{% set r.tone = 'amber' %}"
    "{% set r.left = [(as_timestamp(state_attr(e, 'finishes_at'), 0) - as_timestamp(utcnow()))"
    " | round | int, 0] | max %}"
    "{% elif s == 'paused' %}"
    "{% set parts = (state_attr(e, 'remaining') or '0:0:0').split(':') %}"
    "{% set r.left = (parts[0] | int(0)) * 3600 + (parts[1] | int(0)) * 60 + (parts[2] |"
    " float(0) | round | int) %}{% endif %}"
    "{% elif d in ['number', 'input_number'] %}{% set r.act = 'number' %}"
    "{% set r.text = states(e, rounded=True, with_unit=True) %}"
    "{% elif d in ['select', 'input_select'] %}{% set r.act = 'select' %}{% set r.text = s %}"
    "{% elif d == 'binary_sensor' %}"
    "{% if s == 'on' %}{% set r.tone = 'amber' %}{% endif %}"
    "{% set r.text = state_translated(e) %}"
    "{% elif s | is_number %}{% set r.text = states(e, rounded=True, with_unit=True) %}"
    "{% else %}{% set r.text = state_translated(e) %}{% endif %}"
    "{% if r.act == 'switch' and not r.text %}{% set r.text = state_translated(e) %}{% endif %}"
    "{% set key = [d ~ '/' ~ dc ~ ':' ~ s, d ~ '/' ~ dc, d ~ ':' ~ s, d] | select('in', icons)"
    " | first | default('') %}{% set icon = icons[key] if key else 'help-circle-outline' %}"
    "{% set lk = looks[e] if e in looks else {} %}"
    "{% set name = (lk.get('name') or state_attr(e, 'friendly_name') or e)[:24] %}"
    "{% set hue = lk.get('color') or '' %}"
    "{% if d in ['light', 'switch', 'input_boolean', 'automation', 'siren', 'humidifier', 'fan',"
    " 'cover', 'climate', 'timer', 'binary_sensor'] %}{% set active = r.tone != '' %}"
    "{% elif d == 'group' %}{% set active = s in ['on', 'home', 'open'] %}"
    "{% else %}{% set active = d != 'lock' and (press or s not in ['off', 'not_home', 'standby',"
    " 'below_horizon']) %}{% endif %}"
    "{% set lit = active and not gone %}"
    "{% set color = hue if lit else '' %}"
    "{% set row = [e, name, icon, r.tone, r.text[:18], r.act, r.detail, r.state, r.left] %}"
    "{% if color %}{% set row = row + [color] %}{% endif %}"
)
ENTITY_TAIL = (
    "{% set exists = states[e] is not none %}{% set bri = state_attr(e, 'brightness') %}"
    "{% set lt = state_attr(e, 'last_triggered') %}"
    "{% set dp = (state_attr(e, 'duration') | string).split(':') if d == 'timer' else [] %}"
    "{% set extra = {} %}"
    "{% if d == 'timer' and dp | length == 3 %}"
    "{% set extra = {'dur': (dp[0] | int(0)) * 3600 + (dp[1] | int(0)) * 60 + (dp[2] | float(0)"
    " | round | int)} %}"
    "{% elif d == 'cover' %}{% set extra = {'door': 1 if kind == 'door' else 0} %}"
    "{% elif d == 'script' %}"
    "{% set extra = {'ago': ([(as_timestamp(utcnow()) - as_timestamp(lt, 0)) | round | int, 0]"
    " | max)"
    " if lt else none} %}{% endif %}"
    "{% if color %}{% set extra = extra | combine({'color': color}) %}{% endif %}"
    "{% if hue %}{% set extra = extra | combine({'hue': hue}) %}{% endif %}"
    "{{ {'id': e, 'name': name, 'icon': icon, 'tone': r.tone, 'text': r.text[:18], 'act':"
    " r.act, 'detail': r.detail, 'state': r.state, 'left': r.left, 'raw': s, 'here': exists,"
    " 'bri': ((bri * 100 / 255) | round | int) if bri is number else none, 'pct':"
    " state_attr(e, 'percentage'), 'pos': state_attr(e, 'current_position'), 'feat': feat,"
    " 'cur': state_attr(e, 'current_temperature'), 'tgt': state_attr(e, 'temperature'), 'low':"
    " state_attr(e, 'target_temp_low'), 'high': state_attr(e, 'target_temp_high'), 'step':"
    " state_attr(e, 'target_temp_step') or state_attr(e, 'percentage_step') or state_attr(e,"
    " 'step'), 'min': state_attr(e, 'min_temp') if d == 'climate' else state_attr(e, 'min'),"
    " 'max': state_attr(e, 'max_temp') if d == 'climate' else state_attr(e, 'max'), 'modes':"
    " state_attr(e, 'hvac_modes'), 'hvac': state_attr(e, 'hvac_action'),"
    " 'unit': deg if d == 'climate' else state_attr(e, 'unit_of_measurement'), 'val': s,"
    " 'opts': state_attr(e, 'options'), 'age':"
    " ((as_timestamp(utcnow()) - as_timestamp(states[e].last_changed)) | round | int) if"
    " exists else none } | combine(extra) | to_json(ensure_ascii=False) }}"
)

# The ids come as given and keep their order. Ids without a state are left out.
TILES = (
    "{% set icons = {" + ICONS + "} %}"
    + "{% set ns = namespace(rows=[], size=0, full=false) %}"
    + "{% for e in ids %}"
    + "{% if states[e] is not none and not ns.full"
    + " and ns.rows | length < " + str(MAX_ROWS) + " %}"
    + ROW
    + "{% set wide = row | to_json(ensure_ascii=False) %}"
    + "{% set bytes = ((wide | base64_encode | length) * 3 / 4) | int %}"
    + "{% if ns.size + bytes + 1 <= " + str(TEXT_BYTES) + " %}"
    + "{% set ns.rows = ns.rows + [row] %}{% set ns.size = ns.size + bytes + 1 %}"
    + "{% else %}{% set ns.full = true %}{% endif %}"
    + "{% endif %}"
    + "{% endfor %}"
    + "{{ {'s': 1 if is_state('sun.sun', 'above_horizon') else 0, 'n': ids | length,"
    + " 't': ns.rows} | to_json(ensure_ascii=False) }}"
)

ENTITY = (
    "{% set icons = {" + ICONS + "} %}"
    + "{% set e = id %}"
    + ROW
    + ENTITY_TAIL
)


class RowMaker:
    """Renders the tile and entity templates with Home Assistant's own template engine."""

    def __init__(self, hass: HomeAssistant, get_looks: Callable[[], dict[str, Any]]) -> None:
        self._hass = hass
        # Asked at every render, so a look saved in the dialog shows at the next question.
        self._get_looks = get_looks
        # Built once: compiling these texts for every question would be wasted work.
        self._tiles = Template(TILES, hass)
        self._entity = Template(ENTITY, hass)
        self._scripts = ScriptFields(hass)

    def _render(self, template: Template, variables: dict[str, Any]) -> dict[str, Any]:
        # A climate's temperatures are in the unit of the system.
        unit = self._hass.config.units.temperature_unit
        variables = {**variables, "deg": unit, "looks": self._get_looks()}
        return json.loads(template.async_render(variables, parse_result=False))

    def tiles(self, ids: list[str]) -> dict[str, Any]:
        """The answer {s, n, t} for a list of entity ids."""
        return self._render(self._tiles, {"ids": ids})

    def entity(self, entity_id: str) -> dict[str, Any]:
        """The details of one entity."""
        answer = self._render(self._entity, {"id": entity_id})
        if entity_id.startswith("script."):
            # Fields are not in the state, so Python adds what the template can't.
            answer["miss"] = self._scripts.missing(entity_id)
        self._fit_options(answer)
        return answer

    @staticmethod
    def _size(data: Any) -> int:
        return len(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode())

    def _fit_options(self, answer: dict[str, Any]) -> None:
        """Cut `opts` so the answer stays under ENTITY_BYTES, with the current option kept."""
        options = answer.get("opts")
        if not isinstance(options, list) or self._size(answer) <= ENTITY_BYTES:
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
