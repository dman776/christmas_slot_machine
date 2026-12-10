"""Switch: Disable audio (the same setting as Configure > Settings > Disable audio)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import SlotMachineConfigEntry
from .const import CONF_DISABLE_AUDIO, SIGNAL_UPDATE
from .entity import SlotMachineEntity
from .machine import SlotMachine


async def async_setup_entry(
    hass: HomeAssistant, entry: SlotMachineConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([DisableAudioSwitch(entry.runtime_data)])


class DisableAudioSwitch(SlotMachineEntity, SwitchEntity):
    """On = silent: nothing is sent to the Alexa device."""

    _attr_translation_key = "disable_audio"

    def __init__(self, machine: SlotMachine) -> None:
        super().__init__(machine, CONF_DISABLE_AUDIO)

    @property
    def is_on(self) -> bool:
        return bool(self.machine.opt(CONF_DISABLE_AUDIO))

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._set(False)

    def _set(self, value: bool) -> None:
        entry = self.machine.entry
        # Stored in the entry's options, so the switch and the Configure screen stay in sync.
        self.hass.config_entries.async_update_entry(entry, options={**entry.options, CONF_DISABLE_AUDIO: value})

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_UPDATE.format(self.machine.entry.entry_id), self._updated)
        )

    @callback
    def _updated(self) -> None:
        self.async_write_ha_state()
