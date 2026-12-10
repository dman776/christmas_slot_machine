"""Config and options flows for the Christmas Slot Machine."""

from __future__ import annotations

from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector as sel

from .const import (
    ALEXA_SOUNDS,
    CONF_ALEXA_DEVICE,
    CONF_BRIGHTNESS,
    CONF_BUTTON_ENTITY,
    CONF_DOUBLE_PRESS_PICTURE,
    CONF_DURATION,
    CONF_ENTITY,
    CONF_HOLD_SECONDS,
    CONF_HOST,
    CONF_IDLE_PRESET,
    CONF_ROLL_SECONDS,
    CONF_STOP_ON_SPIN,
    CONF_DISABLE_AUDIO,
    CONF_TYPE,
    CONF_VALUE,
    DEFAULT_REACTIONS,
    DEFAULTS,
    DOMAIN,
    R_NONE,
    R_SCRIPT,
    R_SONG,
    R_SOUND,
    R_SPEAK,
    R_TOGGLE,
    REACTION_PREFIX,
    REACTION_TYPES,
)
from .machine import async_probe
from .pictures import PICTURES

CONF_PICTURE = "picture"


def _picture_options() -> list[sel.SelectOptionDict]:
    return [sel.SelectOptionDict(value=k, label=name) for k, (name, _) in PICTURES.items()]


def _default_options() -> dict[str, Any]:
    opts: dict[str, Any] = dict(DEFAULTS)
    for key in PICTURES:
        opts[REACTION_PREFIX + key] = dict(DEFAULT_REACTIONS.get(key, {CONF_TYPE: R_NONE}))
    return opts


class SlotMachineConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a slot machine: just the WLED address. Everything else is in Configure."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip().removeprefix("http://").rstrip("/")
            await self.async_set_unique_id(host.lower())
            self._abort_if_unique_id_configured()
            try:
                info = await async_probe(self.hass, host)
            except (aiohttp.ClientError, TimeoutError, ValueError):
                errors["base"] = "cannot_connect"
            else:
                matrix = (info.get("leds") or {}).get("matrix") or {}
                if (matrix.get("w"), matrix.get("h")) != (16, 16):
                    errors["base"] = "not_16x16"
                else:
                    return self.async_create_entry(
                        title=f"Christmas Slot Machine ({info.get('name') or host})",
                        data={CONF_HOST: host},
                        options=_default_options(),
                    )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_HOST): sel.TextSelector()}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return SlotMachineOptionsFlow()


class SlotMachineOptionsFlow(OptionsFlow):
    """Configure: general settings, and the reaction for each picture."""

    def __init__(self) -> None:
        self._opts: dict[str, Any] | None = None
        self._picture: str | None = None

    @property
    def opts(self) -> dict[str, Any]:
        if self._opts is None:
            self._opts = {**_default_options(), **self.config_entry.options}
        return self._opts

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_show_menu(step_id="init", menu_options=["settings", "pick_picture", "done"])

    async def async_step_done(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_create_entry(data=self.opts)

    def _save(self) -> None:
        """Store the options right away, so closing the dialog never loses a submitted form."""
        self.hass.config_entries.async_update_entry(self.config_entry, options=dict(self.opts))

    # ----- general settings -----
    async def async_step_settings(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            for key in (CONF_ALEXA_DEVICE, CONF_BUTTON_ENTITY):
                if not user_input.get(key):
                    user_input.pop(key, None)
                    self.opts.pop(key, None)
            self.opts.update(user_input)
            self._save()
            return await self.async_step_init()

        o = self.opts
        schema = vol.Schema(
            {
                vol.Optional(CONF_ALEXA_DEVICE, description={"suggested_value": o.get(CONF_ALEXA_DEVICE)}):
                    sel.DeviceSelector(sel.DeviceSelectorConfig(integration="alexa_devices")),
                vol.Required(CONF_DISABLE_AUDIO, default=o[CONF_DISABLE_AUDIO]): sel.BooleanSelector(),
                vol.Optional(CONF_BUTTON_ENTITY, description={"suggested_value": o.get(CONF_BUTTON_ENTITY)}):
                    sel.EntitySelector(sel.EntitySelectorConfig(domain="event")),
                vol.Required(CONF_DOUBLE_PRESS_PICTURE, default=o[CONF_DOUBLE_PRESS_PICTURE]):
                    sel.SelectSelector(sel.SelectSelectorConfig(options=_picture_options(), mode=sel.SelectSelectorMode.DROPDOWN)),
                vol.Required(CONF_STOP_ON_SPIN, default=o[CONF_STOP_ON_SPIN]): sel.BooleanSelector(),
                vol.Required(CONF_BRIGHTNESS, default=o[CONF_BRIGHTNESS]):
                    sel.NumberSelector(sel.NumberSelectorConfig(min=1, max=100, step=1, unit_of_measurement="%", mode=sel.NumberSelectorMode.SLIDER)),
                vol.Required(CONF_ROLL_SECONDS, default=o[CONF_ROLL_SECONDS]):
                    sel.NumberSelector(sel.NumberSelectorConfig(min=1, max=20, step=0.5, unit_of_measurement="s", mode=sel.NumberSelectorMode.BOX)),
                vol.Required(CONF_HOLD_SECONDS, default=o[CONF_HOLD_SECONDS]):
                    sel.NumberSelector(sel.NumberSelectorConfig(min=0, max=600, step=1, unit_of_measurement="s", mode=sel.NumberSelectorMode.BOX)),
                vol.Required(CONF_IDLE_PRESET, default=o[CONF_IDLE_PRESET]):
                    sel.NumberSelector(sel.NumberSelectorConfig(min=1, max=250, step=1, mode=sel.NumberSelectorMode.BOX)),
            }
        )
        return self.async_show_form(step_id="settings", data_schema=schema)

    # ----- per-picture reactions -----
    async def async_step_pick_picture(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._picture = user_input[CONF_PICTURE]
            return await self.async_step_reaction()
        options = [
            sel.SelectOptionDict(value=k, label=f"{name}: {self._describe(self.opts.get(REACTION_PREFIX + k, {}))}")
            for k, (name, _) in PICTURES.items()
        ]
        schema = vol.Schema(
            {vol.Required(CONF_PICTURE): sel.SelectSelector(sel.SelectSelectorConfig(options=options, mode=sel.SelectSelectorMode.LIST))}
        )
        return self.async_show_form(step_id="pick_picture", data_schema=schema)

    async def async_step_reaction(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        key = self._picture
        assert key is not None
        current = self.opts.get(REACTION_PREFIX + key, {CONF_TYPE: R_NONE})
        errors: dict[str, str] = {}
        if user_input is not None:
            kind = user_input[CONF_TYPE]
            reaction: dict[str, Any] = {CONF_TYPE: kind}
            if kind in (R_SONG, R_SPEAK):
                reaction[CONF_VALUE] = (user_input.get(CONF_VALUE) or "").strip()
                if not reaction[CONF_VALUE]:
                    errors[CONF_VALUE] = "required"
            if kind == R_SONG:
                reaction[CONF_DURATION] = int(user_input.get(CONF_DURATION) or 0)
            if kind == R_SOUND:
                reaction[CONF_VALUE] = user_input.get("sound") or ALEXA_SOUNDS[0]
            if kind in (R_TOGGLE, R_SCRIPT):
                reaction[CONF_ENTITY] = user_input.get(CONF_ENTITY)
                if not reaction[CONF_ENTITY]:
                    errors[CONF_ENTITY] = "required"
            if not errors:
                self.opts[REACTION_PREFIX + key] = reaction
                self._save()
                return await self.async_step_init()

        sound = current.get(CONF_VALUE) if current.get(CONF_TYPE) == R_SOUND else None
        text = current.get(CONF_VALUE) if current.get(CONF_TYPE) in (R_SONG, R_SPEAK) else None
        schema = vol.Schema(
            {
                vol.Required(CONF_TYPE, default=current.get(CONF_TYPE, R_NONE)):
                    sel.SelectSelector(sel.SelectSelectorConfig(options=REACTION_TYPES, translation_key="reaction_type", mode=sel.SelectSelectorMode.LIST)),
                vol.Optional(CONF_VALUE, description={"suggested_value": text}): sel.TextSelector(),
                vol.Optional(CONF_DURATION, default=current.get(CONF_DURATION, 180)):
                    sel.NumberSelector(sel.NumberSelectorConfig(min=0, max=1800, step=5, unit_of_measurement="s", mode=sel.NumberSelectorMode.BOX)),
                vol.Optional("sound", description={"suggested_value": sound}):
                    sel.SelectSelector(sel.SelectSelectorConfig(options=ALEXA_SOUNDS, mode=sel.SelectSelectorMode.DROPDOWN)),
                vol.Optional(CONF_ENTITY, description={"suggested_value": current.get(CONF_ENTITY)}):
                    sel.EntitySelector(sel.EntitySelectorConfig()),
            }
        )
        return self.async_show_form(
            step_id="reaction",
            data_schema=schema,
            errors=errors,
            description_placeholders={"picture": PICTURES[key][0]},
        )

    @staticmethod
    def _describe(r: dict) -> str:
        kind = r.get(CONF_TYPE, R_NONE)
        if kind == R_SONG:
            return f"play {r.get(CONF_VALUE)}"
        if kind == R_SOUND:
            return f"sound {r.get(CONF_VALUE)}"
        if kind == R_SPEAK:
            return f"say \"{r.get(CONF_VALUE)}\""
        if kind == R_TOGGLE:
            return f"toggle {r.get(CONF_ENTITY)}"
        if kind == R_SCRIPT:
            return f"run {r.get(CONF_ENTITY)}"
        return "nothing"
