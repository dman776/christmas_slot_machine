"""Select: Spin target - the picture the next spin lands on (one spin only, then back to Random)."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import SlotMachineConfigEntry
from .const import SIGNAL_UPDATE
from .entity import SlotMachineEntity
from .machine import SlotMachine
from .pictures import PICTURES

RANDOM = "random"


async def async_setup_entry(
    hass: HomeAssistant, entry: SlotMachineConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([SpinTargetSelect(entry.runtime_data)])


class SpinTargetSelect(SlotMachineEntity, SelectEntity):
    """Rig the next spin. Used by the Spin button, a single press and the spin action without a picture."""

    _attr_translation_key = "spin_target"
    _attr_options = [RANDOM, *PICTURES]

    def __init__(self, machine: SlotMachine) -> None:
        super().__init__(machine, "spin_target")

    @property
    def current_option(self) -> str:
        return self.machine.target or RANDOM

    async def async_select_option(self, option: str) -> None:
        self.machine.target = None if option == RANDOM else option
        self.machine._update()

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_UPDATE.format(self.machine.entry.entry_id), self._updated)
        )

    @callback
    def _updated(self) -> None:
        self.async_write_ha_state()
