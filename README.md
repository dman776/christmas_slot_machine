# Christmas Slot Machine

A Home Assistant integration that turns a 16x16 WLED matrix into a Christmas slot machine.
Press a button and a reel of 17 pixel-art Christmas pictures rolls down the panel, slows
down, lands on one, holds it, then goes back to a "PUSH ME" screen. Each picture can trigger
its own reaction: a song on an Echo, an Alexa sound effect or line, toggling a light, or
running a script.

Everything is set up in the HA UI: the WLED address, the button, the Alexa device, timing,
brightness, and what each picture does.

## Install

1. Copy `custom_components/christmas_slot_machine` into `/config/custom_components/`, or add
   this repo to HACS as a custom repository.
2. Restart Home Assistant.
3. **Settings > Devices & services > Add integration > Christmas Slot Machine**, then enter
   the WLED's IP address. The WLED must be set up as a 16x16 matrix.
4. Open the integration's **Configure**:
   - **Settings:** pick the Alexa device, the button's event entity, which picture a
     double press lands on, spin length, hold time, brightness and idle preset.
   - **Picture reactions:** choose a picture, then what happens when the wheel lands on it.
   - **Save.**
5. Press the **Install idle screen** button entity once. It saves the PUSH ME screen as the
   idle WLED preset and makes it the boot preset.

## Button

| Press | What happens |
|---|---|
| Single | Spin and land on a random picture, never the same one twice in a row |
| Double | Spin and land on the picture set in Settings (default: tree) |
| Long | Stop the spin, stop whatever the Alexa device is playing, and turn the panel off. The next press turns it back on. |

Press names come from the button's event entity: `single_press`, `multi_press` and
`long_press_start`, plus common variants from other integrations.

## Reactions (per picture)

| Type | What it does |
|---|---|
| Play a song | Sends Alexa "play …" as soon as the spin starts, to hide Alexa's start-up delay. The song plays to the end. |
| Alexa sound effect | One of the built-in sounds, played when the wheel lands |
| Alexa says something | Sent through the device's Speak entity when the wheel lands |
| Toggle an entity | For example a light or a switch, when the wheel lands |
| Run a script, scene or automation | When the wheel lands |

**Audio** (Settings) turned off is a silent mode: nothing is sent to the Alexa device (no songs, sounds, speech or "stop"). The panel, toggles and scripts still work.

**Stop the Alexa device at the start of every spin** (on by default) stops whatever the Echo
is playing, so a new spin always cuts off the previous song.

## Entities and actions

| Entity | |
|---|---|
| `button.christmas_slot_machine_spin` | Spin |
| `button.christmas_slot_machine_panel_off` | Stop and turn the panel off |
| `button.christmas_slot_machine_stop_audio` | Stop whatever the Alexa device is playing (works even with Audio off) |
| `button.christmas_slot_machine_install_idle_screen` | Save the PUSH ME preset (config entity) |
| `number.christmas_slot_machine_brightness` | Picture brightness, 1-100% (same as the Picture brightness setting); applies straight away, even mid-spin |
| `select.christmas_slot_machine_spin_target` | Random, or the picture the next spin lands on (Spin button, single press, or the spin action without a picture). Used once, then back to Random |
| `sensor.christmas_slot_machine_last_picture` | Last picture landed on, or `spinning` |
| `switch.christmas_slot_machine_audio` | Off = silent mode (same as the Audio setting); changing it never interrupts a spin |

Actions:
- `christmas_slot_machine.spin`: optional `picture` to always land on it. Returns the
  picture it will land on.
- `christmas_slot_machine.off`
- `christmas_slot_machine.stop_audio`
- `christmas_slot_machine.install_idle_screen`

Event: `christmas_slot_machine_landed` (`picture`, `entry_id`) fires when the wheel stops,
for your own automations.

## How it works

- The reel is streamed to WLED over **DDP** (UDP 4048) at 40 fps. Pictures sit 2 blank rows
  apart on the reel (1 above and 1 below each), with an easeOutBack
  slow-down that bounces a random 0-3 rows past the winner before settling.
- The winner is chosen before the roll starts, so a song can start while the wheel is still
  spinning.
- During the hold, the picture is re-sent every 0.5 s because WLED drops realtime mode after
  about 2.5 s. Afterwards WLED is told to load the idle preset.
- WLED gamma-corrects JSON colours but not DDP, so the idle-screen preset colours are
  pre-compensated to match the pictures. The preset is saved as an API-command preset with
  `"o": true`, so the pixel data is kept.

## Repository layout

| Path | |
|---|---|
| `custom_components/christmas_slot_machine/` | The integration |
| `custom_components/christmas_slot_machine/pictures.py` | The 17 pictures and the idle screen, as 16x16 letter grids plus a palette |
| `wled/preset_1_push_me.json` | Reference copy of the idle preset |

## Adding a picture

Add a 16x16 letter grid to `PICTURES` in `pictures.py`, with any new colours added to
`PALETTE`. Then add its name to `translations/en.json` and `strings.json` (`entity.sensor.last_picture.state`
and `selector.picture`) and to the `spin` options in `services.yaml`. Restart HA. Its
reaction is then set under Configure.
