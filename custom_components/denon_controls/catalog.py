"""Receiver command vocabulary, UI labels and validated settings."""

from dataclasses import dataclass
from datetime import time

DOMAIN = "denon_controls"
ACTIVE = {"on", "idle", "playing", "buffering", "paused"}
CHANNELS = {
    "SW": "Subwoofer",
    "C": "Center",
    "FL": "Front left",
    "FR": "Front right",
    "SL": "Surround left",
    "SR": "Surround right",
    "SBL": "Back left",
    "SBR": "Back right",
    "SW2": "Subwoofer 2",
    "SW3": "Subwoofer 3",
    "SW4": "Subwoofer 4",
    **{
        prefix + side: f"{label} {name}"
        for prefix, label in (
            ("FH", "Front height"),
            ("RH", "Rear height"),
            ("TF", "Top front"),
            ("TM", "Top middle"),
            ("TR", "Top rear"),
            ("FW", "Front wide"),
        )
        for side, name in (("L", "left"), ("R", "right"))
    },
}
PROFILES = ("Normal", "Movie", "Night", "Quiet night")
KEEP = "Keep"
TIMES = {
    "weekday_start": "09:00",
    "weekday_end": "22:00",
    "weekend_start": "09:30",
    "weekend_end": "22:30",
}
ON_OFF = {"Off": "OFF", "On": "ON"}
# A key consists of a Denon prefix followed by an exact wire value.
CHOICES = {
    "dialogue": (
        "Dialogue enhancer",
        "PSDEH ",
        {"Off": "OFF", "Low": "LOW", "Medium": "MED", "High": "HIGH"},
    ),
    "dynamic_volume": (
        "Dynamic Volume",
        "PSDYNVOL ",
        {"Off": "OFF", "Light": "LIT", "Medium": "MED", "Heavy": "HEV"},
    ),
    "compression": (
        "Dynamic compression",
        "PSDRC ",
        {"Off": "OFF", "Auto": "AUTO", "Low": "LOW", "Medium": "MID", "High": "HI"},
    ),
    "dynamic_eq": ("Dynamic EQ", "PSDYNEQ ", ON_OFF),
    "reference": (
        "Reference offset",
        "PSREFLEV ",
        {f"{n} dB": str(n) for n in (0, 5, 10, 15)},
    ),
    "lfc": ("Low Frequency Containment", "PSLFC ", ON_OFF),
    "containment": (
        "Containment amount",
        "PSCNTAMT ",
        {str(i): f"{i:02}" for i in range(1, 8)},
    ),
    "display": (
        "Display",
        "DIM ",
        {"Bright": "BRI", "Dim": "DIM", "Dark": "DAR", "Off": "OFF"},
    ),
    "hdmi": (
        "HDMI monitor",
        "VSMONI",
        {"Auto": "AUTO", "Monitor 1": "1", "Monitor 2": "2"},
    ),
    "audio": ("HDMI audio", "VSAUDIO ", {"AVR": "AMP", "TV": "TV"}),
    "eco": ("Eco", "ECO", {"Off": "OFF", "Auto": "AUTO", "On": "ON"}),
    "preset": ("Speaker preset", "SPPR ", {"1": "1", "2": "2"}),
    "cinema": ("Cinema EQ", "PSCINEMA EQ.", ON_OFF),
    "spread": ("Center spread", "PSCES ", ON_OFF),
    "loudness": ("Loudness management", "PSLOM ", ON_OFF),
}
# Queries are sent only over the integration's already-open Telnet session.
QUERIES = (
    "CV?",
    "SLP?",
    "PSDELAY ?",
    *(
        prefix + (" " if key in ("hdmi", "cinema") else "") + "?"
        for key, (_, prefix, _) in CHOICES.items()
    ),
)
REMOTE = {
    "up": "MNCUP",
    "down": "MNCDN",
    "left": "MNCLT",
    "right": "MNCRT",
    "enter": "MNENT",
    "back": "MNRTN",
    "info": "MNINF",
    "options": "MNOPT",
    "setup": "MNMEN ON",
    "close_setup": "MNMEN OFF",
    "channel_menu": "MNCHL",
    "cycle_display": "DIM SEL",
    "delay_up": "PSDELAY UP",
    "delay_down": "PSDELAY DOWN",
    **{f"quick_{i}": f"MSQUICK{i}" for i in range(1, 5)},
}
STEPS = {
    "bass_down": "CVSW DOWN",
    "bass_up": "CVSW UP",
    "center_down": "CVC DOWN",
    "center_up": "CVC UP",
}
BASS = {"bass_normal": 0, "bass_reduced": -3, "bass_quiet": -6}
PROFILE_FIELDS = (
    "sub",
    "center",
    "surround",
    "dialogue",
    "dynamic_volume",
    "compression",
    "dynamic_eq",
    "lfc",
    "containment",
    "display",
)
LEVELS = {**{f"{n} dB": n for n in range(-12, 13)}}
LABELS = {
    "sub": "Subwoofer",
    "center": "Center",
    "surround": "Both surrounds",
    **{k: v[0] for k, v in CHOICES.items()},
}


@dataclass(frozen=True)
class Setting:
    name: str
    default: str
    options: tuple[str, ...]


SETTINGS = {
    "day_profile": Setting("Daytime profile", "Normal", PROFILES),
    "night_profile": Setting("Nighttime profile", "Night", PROFILES),
}
for profile, bass in zip(PROFILES, (0, 0, -6, -10), strict=True):
    for key in PROFILE_FIELDS:
        values = LEVELS if key in ("sub", "center", "surround") else CHOICES[key][2]
        SETTINGS[f"profile_{PROFILES.index(profile)}_{key}"] = Setting(
            f"{profile} · {LABELS[key]}",
            f"{bass} dB" if key == "sub" else KEEP,
            (KEEP, *values),
        )

TRIMS = {i / 2: str(50 + i // 2) + ("5" if i % 2 else "") for i in range(-24, 25)}
TRIMS_BACK = {code: n for n, code in TRIMS.items()}


def encode(key, value):
    """No arbitrary receiver commands from the dashboard or service data."""
    if key in CHANNELS:
        return f"CV{key} {TRIMS[value]}"
    if key == "sleep":
        if value != int(value) or not 0 <= value <= 119:
            raise ValueError("Sleep must be 0–119 minutes")
        return f"SLP{int(value):03}" if value else "SLPOFF"
    _, prefix, options = CHOICES[key]
    return prefix + options[value]


def decode(line):
    if line.startswith("CV"):
        channel, _, raw = line[2:].partition(" ")
        if channel in CHANNELS and raw in TRIMS_BACK:
            return channel, TRIMS_BACK[raw]
    if line.startswith("SLP"):
        raw = line[3:]
        if raw == "OFF":
            return "sleep", 0
        if raw.isdigit() and int(raw) <= 119:
            return "sleep", int(raw)
    if line.startswith("PSDELAY ") and line[8:].isdigit():
        return "delay", int(line[8:])
    for key, (_, prefix, options) in CHOICES.items():
        if line.startswith(prefix):
            for label, raw in options.items():
                if line == prefix + raw:
                    return key, label
    return None


def is_day(now, options):
    """Use local wall time. Equal start and end mean quiet all day."""
    group = "weekday" if now.weekday() < 5 else "weekend"
    start, end = (
        time.fromisoformat(options.get(k, TIMES[k]))
        for k in (group + "_start", group + "_end")
    )
    wall = now.time()
    if start > end:
        return wall >= start or wall < end
    return start <= wall < end


def profile_changes(profile, options):
    for key in PROFILE_FIELDS:
        setting = f"profile_{PROFILES.index(profile)}_{key}"
        value = options.get(setting, SETTINGS[setting].default)
        if value == KEEP:
            continue
        if key in ("sub", "center", "surround"):
            for channel in {"sub": ["SW"], "center": ["C"], "surround": ["SL", "SR"]}[
                key
            ]:
                yield channel, LEVELS[value]
        else:
            yield key, value
