"""Buttons: spin, panel off, install idle screen."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import SlotMachineConfigEntry
from .entity import SlotMachineEntity
from .machine import SlotMachine


@dataclass(frozen=True, kw_only=True)
class SlotButtonDescription(ButtonEntityDescription):
    press: Callable[[SlotMachine], Awaitable]


BUTTONS = (
    SlotButtonDescription(key="spin", translation_key="spin", press=lambda m: m.async_spin()),
    SlotButtonDescription(key="off", translation_key="off", press=lambda m: m.async_off()),
    SlotButtonDescription(key="stop_audio", translation_key="stop_audio", press=lambda m: m.async_stop_audio()),
    SlotButtonDescription(
        key="install_idle_screen",
        translation_key="install_idle_screen",
        entity_category=EntityCategory.CONFIG,
        press=lambda m: m.async_install_idle_screen(),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: SlotMachineConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities(SlotButton(entry.runtime_data, d) for d in BUTTONS)


class SlotButton(SlotMachineEntity, ButtonEntity):
    entity_description: SlotButtonDescription

    def __init__(self, machine: SlotMachine, description: SlotButtonDescription) -> None:
        super().__init__(machine, description.key)
        self.entity_description = description

    async def async_press(self) -> None:
        await self.entity_description.press(self.machine)
