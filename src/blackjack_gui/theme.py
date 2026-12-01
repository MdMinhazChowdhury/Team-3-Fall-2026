"""Colors and fonts. All text colors have at least 4.5:1 contrast on every table color (NFR8)."""

TABLE_COLORS = {
    "Green": "#0b5d2a",
    "Blue": "#123d6b",
    "Burgundy": "#5c1426",
    "Charcoal": "#2b2b2b",
}
CARD_BACKS = {
    "Blue": "#1f4e9c",
    "Red": "#a3162b",
    "Black": "#1a1a1a",
    "Purple": "#5b2a86",
}

TEXT = "#ffffff"
MUTED = "#e3e3e3"
ACCENT = "#f2c94c"       # gold: active hand, headings
ERROR = "#ffc2c2"
SUCCESS = "#b8f5c8"

BUTTON_BG = "#f4f1e8"
BUTTON_FG = "#111111"
BUTTON_DISABLED_FG = "#6b6b6b"
ENTRY_BG = "#ffffff"

CARD_FACE = "#ffffff"
CARD_RED = "#b00020"
CARD_BLACK = "#111111"

CHIP_COLORS = {25: ("#1e7d3a", "#ffffff"), 50: ("#1f4e9c", "#ffffff"), 100: ("#111111", "#ffffff")}

FAMILY = "DejaVu Sans"
TITLE = (FAMILY, 30, "bold")
HEADING = (FAMILY, 18, "bold")
BODY = (FAMILY, 13)
BODY_BOLD = (FAMILY, 13, "bold")
SMALL = (FAMILY, 11)
BUTTON = (FAMILY, 13, "bold")
