"""The slot machine engine: rolls the reel on a WLED matrix over DDP and runs reactions."""

from __future__ import annotations

import asyncio
import logging
import random
import socket
import struct
import time
from typing import Any

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_send

from .const import (
    CONF_ALEXA_DEVICE,
    CONF_BRIGHTNESS,
    CONF_DURATION,
    CONF_ENTITY,
    CONF_HOLD_SECONDS,
    CONF_HOST,
    CONF_IDLE_PRESET,
    CONF_ROLL_SECONDS,
    CONF_STOP_ON_SPIN,
    CONF_AUDIO,
    CONF_TYPE,
    CONF_VALUE,
    DDP_PORT,
    DEFAULT_REACTIONS,
    DEFAULTS,
    EVENT_LANDED,
    FPS,
    R_NONE,
    R_SCRIPT,
    R_SONG,
    R_SOUND,
    R_SPEAK,
    R_TOGGLE,
    REACTION_PREFIX,
    SIGNAL_UPDATE,
)
from .pictures import IDLE_ART, IDLE_PALETTE, PICTURES, render

_LOGGER = logging.getLogger(__name__)

SIZE = 16
ROW = SIZE * 3  # bytes per pixel row
GAP = 1  # blank rows above and below each picture on the reel
SLOT = SIZE + 2 * GAP  # rows per picture on the reel
OVERSHOOT_ROWS = (0, 1, 2, 3)  # each spin bounces a random number of rows past the winner
REEL_PICS = 14  # pictures that fly past before the winner
HOLD_REFRESH = 0.5  # WLED leaves realtime mode ~2.5 s after the last DDP packet


def _ease_back_for(rows: int, distance: int) -> float:
    """The easeOutBack constant whose bounce peaks `rows` rows past the end of a `distance`-row roll.

    easeOutBack overshoots by a fraction 4s^3 / (27 (s+1)^2) of the distance, which rises
    with s, so bisect for it. rows=0 gives s=0: a plain ease-out with no bounce.
    """
    target = rows / distance
    lo, hi = 0.0, 10.0
    for _ in range(50):
        mid = (lo + hi) / 2
        if 4 * mid**3 / (27 * (mid + 1) ** 2) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


class SlotMachine:
    """One WLED matrix slot machine."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.keys = list(PICTURES)
        self.last: str | None = None  # last picture landed on
        self.spinning = False
        self.options_snapshot: dict = {}
        self._run_task: asyncio.Task | None = None
        self._song_task: asyncio.Task | None = None
        self._sock: socket.socket | None = None
        self._addr: tuple | None = None
        self._seq = 0

    # ---------- settings ----------
    @property
    def host(self) -> str:
        return self.entry.data[CONF_HOST]

    def opt(self, key: str) -> Any:
        return self.entry.options.get(key, DEFAULTS.get(key))

    def reaction(self, key: str) -> dict:
        return self.entry.options.get(REACTION_PREFIX + key, DEFAULT_REACTIONS.get(key, {CONF_TYPE: R_NONE}))

    def frame(self, key: str) -> bytes:
        return render(PICTURES[key][1], self.opt(CONF_BRIGHTNESS) / 100)

    # ---------- public actions ----------
    async def async_spin(self, land: str | None = None) -> str:
        """Start a spin. Returns the picture it will land on."""
        if land is not None and land not in PICTURES:
            raise ValueError(f"Unknown picture {land!r}; choose from {', '.join(PICTURES)}")
        await self._cancel_run()
        if self.opt(CONF_STOP_ON_SPIN):
            await self._stop_song(send_stop=True)
        else:
            await self._stop_song(send_stop=self._song_task is not None)

        prev = self.last
        win = land or random.choice([k for k in self.keys if k != prev])
        # Songs start now, while the wheel is still spinning, to hide Alexa's start-up delay.
        reaction = self.reaction(win)
        if reaction.get(CONF_TYPE) == R_SONG:
            await self._start_song(reaction)
        self.spinning = True
        self._update()
        self._run_task = self.hass.async_create_background_task(
            self._run(prev, win), f"{self.entry.entry_id} slot machine spin"
        )
        return win

    async def async_off(self) -> None:
        """Stop any spin, stop the Alexa device (whatever it is playing) and turn the panel off."""
        await self._cancel_run()
        await self._stop_song(send_stop=True)
        await self._post({"live": False, "on": False, "tt": 0})
        self.spinning = False
        self._update()

    async def async_stop_audio(self) -> None:
        """Stop whatever the Alexa device is playing (and the slot machine's song timer)."""
        task, self._song_task = self._song_task, None
        if task and not task.done():
            task.cancel()
        await self._alexa("send_text_command", force=True, text_command="stop")

    async def async_install_idle_screen(self) -> None:
        """Save the PUSH ME screen as the idle preset and make it WLED's boot preset."""
        preset = int(self.opt(CONF_IDLE_PRESET))
        info = await self._get("/json/cfg")
        gamma = float(info.get("light", {}).get("gc", {}).get("col") or 1.0)
        target = render(IDLE_ART, self.opt(CONF_BRIGHTNESS) / 100, IDLE_PALETTE)
        # WLED gamma-corrects JSON colours (not DDP), so pre-invert it to match the pictures.
        pre = bytes(round(255 * (v / 255) ** (1 / gamma)) if v else 0 for v in target)
        leds = [pre[i : i + 3].hex().upper() for i in range(0, len(pre), 3)]
        await self._post(
            {
                "psave": preset, "n": "Push me", "ib": True, "sb": True, "o": True,
                "on": True, "tt": 0, "seg": [{"id": 0, "n": "", "fx": 0, "frz": False, "i": leds}],
            }
        )
        await self._post({"def": {"ps": preset}}, path="/json/cfg")
        await self._post({"ps": preset, "live": False, "tt": 0})

    async def async_shutdown(self) -> None:
        await self._cancel_run()
        if self._song_task:
            self._song_task.cancel()
        if self._sock:
            self._sock.close()
            self._sock = None

    # ---------- the roll ----------
    async def _run(self, prev: str | None, win: str) -> None:
        try:
            await self._resolve()
            await self._roll(prev, win)
            self.last = win
            self.spinning = False
            self._update()
            self.hass.bus.async_fire(EVENT_LANDED, {"entry_id": self.entry.entry_id, "picture": win})
            reaction = self.reaction(win)
            if reaction.get(CONF_TYPE) not in (R_NONE, R_SONG, None):
                self.hass.async_create_task(self._react(reaction))
            await self._hold(self.frame(win), float(self.opt(CONF_HOLD_SECONDS)))
            await self._post({"live": False, "ps": int(self.opt(CONF_IDLE_PRESET)), "tt": 0})
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001 - keep the integration alive, log the problem
            _LOGGER.exception("Slot machine spin failed")
        finally:
            self.spinning = False

    async def _roll(self, prev: str | None, win: str) -> None:
        seq = [prev or random.choice([k for k in self.keys if k != win])]
        for _ in range(REEL_PICS):
            seq.append(random.choice([k for k in self.keys if k not in (seq[-1], win)]))
        seq += [win, random.choice([k for k in self.keys if k != win])]  # peeks in on a 3-row bounce (past the 2-row gap)
        blank = bytes(GAP * ROW)
        strip = b"".join(blank + self.frame(k) + blank for k in reversed(seq))
        # Row offsets of the first picture and the winner (second slot from the top) in the strip.
        start_off, end_off = SLOT * (len(seq) - 1) + GAP, SLOT + GAP
        back = _ease_back_for(random.choice(OVERSHOOT_ROWS), start_off - end_off)

        def ease(t: float) -> float:
            t -= 1
            return 1 + (back + 1) * t**3 + back * t**2

        self._send(strip[start_off * ROW : (start_off + SIZE) * ROW])  # enter realtime first...
        await self._post({"on": True, "tt": 0})  # ...then switch on (it may have been turned off)
        secs = float(self.opt(CONF_ROLL_SECONDS))
        t0 = time.monotonic()
        while (t := (time.monotonic() - t0) / secs) < 1:
            off = max(0, min(round(start_off + (end_off - start_off) * ease(t)), start_off))
            self._send(strip[off * ROW : (off + SIZE) * ROW])
            await asyncio.sleep(1 / FPS)
        self._send(self.frame(win))

    async def _hold(self, data: bytes, secs: float) -> None:
        end = time.monotonic() + secs
        while time.monotonic() < end:
            self._send(data)
            await asyncio.sleep(HOLD_REFRESH)

    async def _cancel_run(self) -> None:
        task, self._run_task = self._run_task, None
        if task and not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

    # ---------- reactions ----------
    async def _start_song(self, reaction: dict) -> None:
        if not await self._alexa("send_text_command", text_command=f"play {reaction.get(CONF_VALUE, '')}"):
            return
        duration = float(reaction.get(CONF_DURATION) or 0)
        if duration > 0:
            self._song_task = self.hass.async_create_background_task(
                self._song_timer(duration), f"{self.entry.entry_id} slot machine song"
            )

    async def _song_timer(self, duration: float) -> None:
        await asyncio.sleep(duration)
        self._song_task = None
        await self._alexa("send_text_command", text_command="stop")

    async def _stop_song(self, send_stop: bool) -> None:
        task, self._song_task = self._song_task, None
        if task and not task.done():
            task.cancel()
        if send_stop:
            await self._alexa("send_text_command", text_command="stop")

    async def _react(self, reaction: dict) -> None:
        kind = reaction.get(CONF_TYPE)
        try:
            if kind == R_SOUND:
                await self._alexa("send_sound", sound=reaction.get(CONF_VALUE))
            elif kind == R_SPEAK and self.opt(CONF_AUDIO):
                notify = self._alexa_speak_entity()
                if notify:
                    await self.hass.services.async_call(
                        "notify", "send_message", {"message": reaction.get(CONF_VALUE, "")},
                        target={"entity_id": notify}, blocking=True,
                    )
                else:
                    _LOGGER.warning("No Alexa 'speak' entity found for the configured device")
            elif kind == R_TOGGLE and reaction.get(CONF_ENTITY):
                await self.hass.services.async_call(
                    "homeassistant", "toggle", target={"entity_id": reaction[CONF_ENTITY]}, blocking=True
                )
            elif kind == R_SCRIPT and reaction.get(CONF_ENTITY):
                await self.hass.services.async_call(
                    "homeassistant", "turn_on", target={"entity_id": reaction[CONF_ENTITY]}, blocking=True
                )
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Slot machine reaction %s failed", reaction)

    async def _alexa(self, service: str, force: bool = False, **data: Any) -> bool:
        device = self.opt(CONF_ALEXA_DEVICE)
        if not device or (not self.opt(CONF_AUDIO) and not force):
            return False
        try:
            await self.hass.services.async_call(
                "alexa_devices", service, {"device_id": device, **data}, blocking=True
            )
        except Exception:  # noqa: BLE001
            _LOGGER.exception("alexa_devices.%s failed", service)
            return False
        return True

    def _alexa_speak_entity(self) -> str | None:
        device = self.opt(CONF_ALEXA_DEVICE)
        if not device:
            return None
        for ent in er.async_entries_for_device(er.async_get(self.hass), device):
            if ent.domain == "notify" and ent.translation_key == "speak":
                return ent.entity_id
        return None

    # ---------- WLED I/O ----------
    async def _resolve(self) -> None:
        if self._sock is None:
            infos = await self.hass.loop.getaddrinfo(self.host, DDP_PORT, type=socket.SOCK_DGRAM)
            family, _, _, _, addr = infos[0]
            self._sock = socket.socket(family, socket.SOCK_DGRAM)
            self._sock.setblocking(False)
            self._addr = addr

    def _send(self, data: bytes) -> None:
        if not self._sock:
            return
        self._seq = self._seq % 15 + 1
        header = struct.pack("!BBBBIH", 0x41, self._seq, 0x0B, 1, 0, len(data))
        try:
            self._sock.sendto(header + data, self._addr)
        except OSError as err:
            _LOGGER.debug("DDP send failed: %s", err)

    async def _post(self, body: dict, path: str = "/json/state") -> None:
        session = async_get_clientsession(self.hass)
        try:
            async with session.post(f"http://{self.host}{path}", json=body, timeout=aiohttp.ClientTimeout(total=5)) as resp:
                await resp.read()
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            _LOGGER.warning("WLED %s request failed: %s", path, err)

    async def _get(self, path: str) -> dict:
        session = async_get_clientsession(self.hass)
        async with session.get(f"http://{self.host}{path}", timeout=aiohttp.ClientTimeout(total=5)) as resp:
            return await resp.json(content_type=None)

    def _update(self) -> None:
        async_dispatcher_send(self.hass, SIGNAL_UPDATE.format(self.entry.entry_id))


async def async_probe(hass: HomeAssistant, host: str) -> dict:
    """Read /json/info from a WLED device (used by the config flow)."""
    session = async_get_clientsession(hass)
    async with session.get(f"http://{host}/json/info", timeout=aiohttp.ClientTimeout(total=5)) as resp:
        return await resp.json(content_type=None)
