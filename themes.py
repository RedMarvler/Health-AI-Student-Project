"""Colour themes: ready-made presets plus a user-made "Custom" theme.

A custom theme only stores six colours (CUSTOM_KEYS). Everything else
(button hover, muted text, code background, ...) is derived from them.
"""

DEFAULT_THEME = "Dark"
CUSTOM_NAME = "Custom"

THEMES = {
    "Dark": {
        "BG": "#2c2c2c", "HEADER": "#3c3c3c", "SIDE": "#303433", "MSG": "#616161",
        "BTN": "#9a9a9a", "BTN_ACTIVE": "#b5b5b5", "BTN_TEXT": "black",
        "TEXT": "#e6e6e6", "ENTRY_TEXT": "white", "MUTED": "#888888",
        "DISABLED": "#bbbbbb", "CODE": "#3a3a3a", "ERR": "#ff7b7b", "OK": "#7bd88f",
    },
    "Light": {
        "BG": "#f5f5f5", "HEADER": "#e2e2e2", "SIDE": "#ebebeb", "MSG": "#d6d6d6",
        "BTN": "#bdbdbd", "BTN_ACTIVE": "#a5a5a5", "BTN_TEXT": "black",
        "TEXT": "#222222", "ENTRY_TEXT": "#111111", "MUTED": "#777777",
        "DISABLED": "#777777", "CODE": "#e3e3e3", "ERR": "#c62828", "OK": "#2e7d32",
    },
    "Ocean": {
        "BG": "#0f1b2d", "HEADER": "#16273f", "SIDE": "#12213a", "MSG": "#2a4262",
        "BTN": "#5b8bc9", "BTN_ACTIVE": "#7aa5dd", "BTN_TEXT": "black",
        "TEXT": "#dce8f7", "ENTRY_TEXT": "white", "MUTED": "#8aa0bd",
        "DISABLED": "#9fb3cf", "CODE": "#1b2f4d", "ERR": "#ff7b7b", "OK": "#7bd88f",
    },
    "Forest": {
        "BG": "#1b2a22", "HEADER": "#24382d", "SIDE": "#1f3127", "MSG": "#3f5a4a",
        "BTN": "#6fae85", "BTN_ACTIVE": "#8cc7a1", "BTN_TEXT": "black",
        "TEXT": "#e2f0e7", "ENTRY_TEXT": "white", "MUTED": "#8fae9b",
        "DISABLED": "#a7c4b2", "CODE": "#2a4034", "ERR": "#ff7b7b", "OK": "#7bd88f",
    },
}

# The colours a user picks when making a custom theme.
CUSTOM_KEYS = [
    ("BG", "Background"),
    ("HEADER", "Header bar"),
    ("SIDE", "Sidebar"),
    ("MSG", "Input boxes"),
    ("BTN", "Buttons"),
    ("TEXT", "Text"),
]
DEFAULT_CUSTOM = {k: THEMES[DEFAULT_THEME][k] for k, _ in CUSTOM_KEYS}


# ---------- colour helpers ----------
def norm_hex(value):
    """'#abc', 'abc' or '#AABBCC' -> '#aabbcc'. Returns None if it isn't a colour."""
    v = str(value).strip().lstrip("#")
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    if len(v) == 6 and all(c in "0123456789abcdefABCDEF" for c in v):
        return "#" + v.lower()
    return None


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _hex(rgb):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(c))) for c in rgb)


def mix(a, b, t):
    """Blend colour a towards colour b by fraction t (0..1)."""
    return _hex([x + (y - x) * t for x, y in zip(_rgb(a), _rgb(b))])


def luminance(h):
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in _rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def readable_on(bg):
    """Black or white, whichever is easier to read on this background."""
    return "#111111" if luminance(bg) > 0.179 else "#ffffff"


# ---------- custom themes ----------
def clean_custom(data):
    """Validate saved custom colours. Returns None if there are none."""
    if not isinstance(data, dict) or not data:
        return None
    return {k: norm_hex(data.get(k, "")) or DEFAULT_CUSTOM[k] for k, _ in CUSTOM_KEYS}


def build_theme(c):
    """Turn the six picked colours into a full palette."""
    bg, btn, msg, text = c["BG"], c["BTN"], c["MSG"], c["TEXT"]
    light = luminance(bg) > 0.4
    return {
        "BG": bg, "HEADER": c["HEADER"], "SIDE": c["SIDE"], "MSG": msg,
        "BTN": btn, "TEXT": text,
        "BTN_ACTIVE": mix(btn, "#000000" if luminance(btn) > 0.5 else "#ffffff", 0.18),
        "BTN_TEXT": readable_on(btn),
        "ENTRY_TEXT": readable_on(msg),
        "MUTED": mix(text, bg, 0.5),
        "DISABLED": mix(readable_on(msg), msg, 0.35),
        "CODE": mix(bg, text, 0.1),
        "ERR": "#c62828" if light else "#ff7b7b",
        "OK": "#2e7d32" if light else "#7bd88f",
    }


def theme_names():
    return list(THEMES) + [CUSTOM_NAME]


def get_theme(name, custom=None):
    """Palette for a theme name. Unknown names fall back to the default theme."""
    if name == CUSTOM_NAME:
        return build_theme(clean_custom(custom) or DEFAULT_CUSTOM)
    return THEMES.get(name) or THEMES[DEFAULT_THEME]