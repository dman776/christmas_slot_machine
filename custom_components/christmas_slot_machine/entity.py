"""Base entity: one device per slot machine."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .machine import SlotMachine


class SlotMachineEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, machine: SlotMachine, key: str) -> None:
        self.machine = machine
        entry = machine.entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Christmas Slot Machine",
            manufacturer="dman776",
            model="16x16 WLED slot machine",
            configuration_url=f"http://{machine.host}",
        )
