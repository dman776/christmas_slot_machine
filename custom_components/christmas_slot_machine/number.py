"""Number: Brightness (the same setting as Configure > Settings > Picture brightness)."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import SlotMachineConfigEntry
from .const import CONF_BRIGHTNESS, SIGNAL_UPDATE
from .entity import SlotMachineEntity
from .machine import SlotMachine


async def async_setup_entry(
    hass: HomeAssistant, entry: SlotMachineConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([BrightnessNumber(entry.runtime_data)])


class BrightnessNumber(SlotMachineEntity, NumberEntity):
    """Picture brightness, percent of full pixel value. Applies live, even mid-spin."""

    _attr_translation_key = "brightness"
    _attr_native_min_value = 1
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_mode = NumberMode.SLIDER

    def __init__(self, machine: SlotMachine) -> None:
        super().__init__(machine, CONF_BRIGHTNESS)

    @property
    def native_value(self) -> float:
        return float(self.machine.opt(CONF_BRIGHTNESS))

    async def async_set_native_value(self, value: float) -> None:
        entry = self.machine.entry
        # Stored in the entry's options, so the slider and the Configure screen stay in sync.
        self.hass.config_entries.async_update_entry(entry, options={**entry.options, CONF_BRIGHTNESS: int(value)})

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_UPDATE.format(self.machine.entry.entry_id), self._updated)
        )

    @callback
    def _updated(self) -> None:
        self.async_write_ha_state()
