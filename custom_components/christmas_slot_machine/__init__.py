"""Christmas Slot Machine: a slot-machine reel of Christmas pictures on a 16x16 WLED matrix."""

from __future__ import annotations

import logging

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.typing import ConfigType

from .const import (
    CONF_AUDIO,
    CONF_BRIGHTNESS,
    CONF_BUTTON_ENTITY,
    CONF_DISABLE_AUDIO_OLD,
    CONF_DOUBLE_PRESS_PICTURE,
    DEFAULTS,
    DOMAIN,
    PRESS_DOUBLE,
    PRESS_LONG,
    PRESS_SINGLE,
)
from .machine import SlotMachine
from .pictures import PICTURES

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.BUTTON, Platform.NUMBER, Platform.SELECT, Platform.SENSOR, Platform.SWITCH]

type SlotMachineConfigEntry = ConfigEntry[SlotMachine]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

ATTR_PICTURE = "picture"
ATTR_ENTRY = "config_entry_id"
SPIN_SCHEMA = vol.Schema(
    {vol.Optional(ATTR_PICTURE): vol.In(list(PICTURES)), vol.Optional(ATTR_ENTRY): cv.string}
)
OFF_SCHEMA = vol.Schema({vol.Optional(ATTR_ENTRY): cv.string})


def _machines(hass: HomeAssistant, call: ServiceCall) -> list[SlotMachine]:
    entries = [
        e for e in hass.config_entries.async_loaded_entries(DOMAIN)
        if ATTR_ENTRY not in call.data or e.entry_id == call.data[ATTR_ENTRY]
    ]
    if not entries:
        raise ServiceValidationError("No Christmas Slot Machine is set up (or the config_entry_id is wrong)")
    return [e.runtime_data for e in entries]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the actions (spin, off, install_idle_screen)."""

    async def spin(call: ServiceCall) -> ServiceResponse:
        results = {}
        for machine in _machines(hass, call):
            results[machine.entry.entry_id] = await machine.async_spin(call.data.get(ATTR_PICTURE))
        return {"pictures": results}

    async def off(call: ServiceCall) -> None:
        for machine in _machines(hass, call):
            await machine.async_off()

    async def stop_audio(call: ServiceCall) -> None:
        for machine in _machines(hass, call):
            await machine.async_stop_audio()

    async def install_idle(call: ServiceCall) -> None:
        for machine in _machines(hass, call):
            await machine.async_install_idle_screen()

    hass.services.async_register(DOMAIN, "spin", spin, SPIN_SCHEMA, supports_response=SupportsResponse.OPTIONAL)
    hass.services.async_register(DOMAIN, "off", off, OFF_SCHEMA)
    hass.services.async_register(DOMAIN, "stop_audio", stop_audio, OFF_SCHEMA)
    hass.services.async_register(DOMAIN, "install_idle_screen", install_idle, OFF_SCHEMA)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: SlotMachineConfigEntry) -> bool:
    machine = SlotMachine(hass, entry)
    machine.options_snapshot = dict(entry.options)
    entry.runtime_data = machine
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    button = entry.options.get(CONF_BUTTON_ENTITY)
    if button:

        @callback
        def _pressed(event: Event[EventStateChangedData]) -> None:
            old, new = event.data["old_state"], event.data["new_state"]
            if old is None or new is None or new.state in ("unavailable", "unknown"):
                return
            press = new.attributes.get("event_type")
            if press in PRESS_SINGLE:
                hass.async_create_task(machine.async_spin())
            elif press in PRESS_DOUBLE:
                land = entry.options.get(CONF_DOUBLE_PRESS_PICTURE, DEFAULTS[CONF_DOUBLE_PRESS_PICTURE])
                hass.async_create_task(machine.async_spin(land if land in PICTURES else None))
            elif press in PRESS_LONG:
                hass.async_create_task(machine.async_off())

        entry.async_on_unload(async_track_state_change_event(hass, [button], _pressed))

    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


# Options read live on every use, so changing them (e.g. from the switch or slider) needs no reload.
LIVE_OPTIONS = (CONF_AUDIO, CONF_BRIGHTNESS)


def _without_live(options: dict) -> dict:
    return {k: v for k, v in options.items() if k not in LIVE_OPTIONS}


async def _reload(hass: HomeAssistant, entry: SlotMachineConfigEntry) -> None:
    machine = entry.runtime_data
    if _without_live(machine.options_snapshot) == _without_live(dict(entry.options)):
        # Only "Audio" or "Brightness" changed (e.g. the switch or slider): no reload,
        # which would cut off a spin that's in progress.
        machine.options_snapshot = dict(entry.options)
        machine._update()
        return
    await hass.config_entries.async_reload(entry.entry_id)


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Entry 1.1 -> 1.2: "Disable audio" (on = silent) became "Audio" (on = sound)."""
    if entry.version > 1:
        return False
    if entry.minor_version < 2:
        options = dict(entry.options)
        if CONF_DISABLE_AUDIO_OLD in options:
            options[CONF_AUDIO] = not options.pop(CONF_DISABLE_AUDIO_OLD)
        ent_reg = er.async_get(hass)
        old_uid = f"{entry.entry_id}_{CONF_DISABLE_AUDIO_OLD}"
        if entity_id := ent_reg.async_get_entity_id(Platform.SWITCH, DOMAIN, old_uid):
            updates: dict = {"new_unique_id": f"{entry.entry_id}_{CONF_AUDIO}"}
            new_entity_id = entity_id.removesuffix("_disable_audio") + "_audio"
            if entity_id.endswith("_disable_audio") and not ent_reg.async_get(new_entity_id):
                updates["new_entity_id"] = new_entity_id
            ent_reg.async_update_entity(entity_id, **updates)
        hass.config_entries.async_update_entry(entry, options=options, minor_version=2)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SlotMachineConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_shutdown()
    return unloaded
