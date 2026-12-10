"""Constants for the Christmas Slot Machine integration."""

from __future__ import annotations

DOMAIN = "christmas_slot_machine"

# Config entry data
CONF_HOST = "host"

# Options: general settings
CONF_BRIGHTNESS = "brightness"  # percent of full pixel value
CONF_ROLL_SECONDS = "roll_seconds"
CONF_HOLD_SECONDS = "hold_seconds"
CONF_IDLE_PRESET = "idle_preset"
CONF_ALEXA_DEVICE = "alexa_device"
CONF_STOP_ON_SPIN = "stop_on_spin"
CONF_AUDIO = "audio"
CONF_DISABLE_AUDIO_OLD = "disable_audio"  # old inverted option (entry minor version 1), migrated to CONF_AUDIO
CONF_BUTTON_ENTITY = "button_entity"
CONF_DOUBLE_PRESS_PICTURE = "double_press_picture"

# Options: one reaction per picture, stored under "reaction_<picture key>"
REACTION_PREFIX = "reaction_"
CONF_TYPE = "type"
CONF_VALUE = "value"
CONF_DURATION = "duration"
CONF_ENTITY = "entity"

R_NONE = "none"
R_SONG = "song"  # ask Alexa to play something, stop it after `duration` seconds
R_SOUND = "sound"  # Alexa built-in sound effect
R_SPEAK = "speak"  # Alexa says some text
R_TOGGLE = "toggle"  # toggle an entity (light, switch, ...)
R_SCRIPT = "script"  # run a script / scene / automation
REACTION_TYPES = [R_NONE, R_SONG, R_SOUND, R_SPEAK, R_TOGGLE, R_SCRIPT]

DEFAULTS = {
    CONF_BRIGHTNESS: 10,
    CONF_ROLL_SECONDS: 6.0,
    CONF_HOLD_SECONDS: 30,
    CONF_IDLE_PRESET: 1,
    CONF_STOP_ON_SPIN: True,
    CONF_AUDIO: True,
    CONF_DOUBLE_PRESS_PICTURE: "tree",
}

# Starting reactions (the songs picked when this was built as a script).
DEFAULT_REACTIONS: dict[str, dict] = {
    "santa": {CONF_TYPE: R_SONG, CONF_VALUE: "Santa Claus Is Coming to Town", CONF_DURATION: 180},
    "tree": {CONF_TYPE: R_NONE},
    "candy_cane": {CONF_TYPE: R_SONG, CONF_VALUE: "Candy Cane Lane by Sia", CONF_DURATION: 225},
    "snowman": {CONF_TYPE: R_SONG, CONF_VALUE: "Frosty the Snowman", CONF_DURATION: 180},
    "reindeer": {CONF_TYPE: R_SONG, CONF_VALUE: "Rudolph the Red-Nosed Reindeer", CONF_DURATION: 195},
    "present": {CONF_TYPE: R_SONG, CONF_VALUE: "Diddy Squat by Tasha Layton", CONF_DURATION: 210},
    "snowflake": {CONF_TYPE: R_SONG, CONF_VALUE: "Let It Snow! Let It Snow! Let It Snow!", CONF_DURATION: 165},
    "gingerbread_man": {CONF_TYPE: R_SONG, CONF_VALUE: "Christmas Cookies by George Strait", CONF_DURATION: 180},
    "star": {CONF_TYPE: R_SONG, CONF_VALUE: "O Holy Night", CONF_DURATION: 270},
    "wreath": {CONF_TYPE: R_SONG, CONF_VALUE: "Deck the Halls", CONF_DURATION: 180},
    "bell": {CONF_TYPE: R_SOUND, CONF_VALUE: "amzn_sfx_church_bell_1x_02"},
    "stocking": {CONF_TYPE: R_SONG, CONF_VALUE: "Hang Up Your Stockin' by Tasha Layton", CONF_DURATION: 210},
    "ornament": {CONF_TYPE: R_SONG, CONF_VALUE: "Blue Christmas by Elvis Presley", CONF_DURATION: 150},
    "train": {CONF_TYPE: R_SONG, CONF_VALUE: "Christmas Train by Carey Bell", CONF_DURATION: 210},
}

# Sound effects the Alexa Devices integration can play (alexa_devices.send_sound).
ALEXA_SOUNDS = [
    "air_horn_03", "amzn_sfx_cat_meow_1x_01", "amzn_sfx_church_bell_1x_02",
    "amzn_sfx_crowd_applause_01", "amzn_sfx_dog_med_bark_1x_02", "amzn_sfx_doorbell_01",
    "amzn_sfx_doorbell_chime_01", "amzn_sfx_doorbell_chime_02", "amzn_sfx_large_crowd_cheer_01",
    "amzn_sfx_lion_roar_02", "amzn_sfx_rooster_crow_01", "amzn_sfx_scifi_alarm_01",
    "amzn_sfx_scifi_alarm_04", "amzn_sfx_scifi_engines_on_02", "amzn_sfx_scifi_sheilds_up_01",
    "amzn_sfx_trumpet_bugle_04", "amzn_sfx_wolf_howl_02", "bell_02", "boing_01", "boing_03",
    "buzzers_pistols_01", "camera_01", "christmas_05", "clock_01", "futuristic_10",
    "halloween_bats", "halloween_crows", "halloween_footsteps", "halloween_wind",
    "halloween_wolf", "holiday_halloween_ghost", "horror_10",
    "med_system_alerts_minimal_dragon_short", "med_system_alerts_minimal_owl_short",
    "med_system_alerts_minimals_blue_wave_small", "med_system_alerts_minimals_galaxy_short",
    "med_system_alerts_minimals_panda_short", "med_system_alerts_minimals_tiger_short",
    "med_ui_success_generic_1-1", "squeaky_12", "zap_01",
]

# Button event types (event entity `event_type` attribute)
PRESS_SINGLE = ("single_press", "single", "press", "short_release", "initial_press")
PRESS_DOUBLE = ("multi_press", "double_press", "double", "multi_press_2")
PRESS_LONG = ("long_press_start", "long_press", "hold", "long_press_initial")

EVENT_LANDED = f"{DOMAIN}_landed"
SIGNAL_UPDATE = f"{DOMAIN}_update_{{}}"

DDP_PORT = 4048
FPS = 40
