"""Sensor: the picture the wheel last landed on (or 'spinning')."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import SlotMachineConfigEntry
from .const import SIGNAL_UPDATE
from .entity import SlotMachineEntity
from .machine import SlotMachine
from .pictures import PICTURES

SPINNING = "spinning"


async def async_setup_entry(
    hass: HomeAssistant, entry: SlotMachineConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([LastPictureSensor(entry.runtime_data)])


class LastPictureSensor(SlotMachineEntity, SensorEntity, RestoreEntity):
    _attr_translation_key = "last_picture"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [*PICTURES, SPINNING]

    def __init__(self, machine: SlotMachine) -> None:
        super().__init__(machine, "last_picture")

    @property
    def native_value(self) -> str | None:
        return SPINNING if self.machine.spinning else self.machine.last

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if self.machine.last is None and (old := await self.async_get_last_state()) and old.state in PICTURES:
            self.machine.last = old.state  # so a restart doesn't land on the same picture twice
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_UPDATE.format(self.machine.entry.entry_id), self._updated)
        )

    @callback
    def _updated(self) -> None:
        self.async_write_ha_state()
