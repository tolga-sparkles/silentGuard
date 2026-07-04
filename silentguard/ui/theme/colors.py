"""Color palette for SilentGuard design system.

Two themes: dark and light.
All colors referenced by name — no magic hex values in UI code.
"""
from PySide6.QtGui import QColor


class DarkPalette:
    # Background layers (3-level contrast)
    BG_BASE = "#16161e"        # window background
    BG_CARD = "#1e1e28"        # card background
    BG_CARD_HOVER = "#252532"  # card hover
    BG_ELEVATED = "#333340"    # buttons, inputs

    # Text hierarchy
    TEXT_PRIMARY = "#ffffff"       # titles
    TEXT_SECONDARY = "#a0a0b0"     # subtitles
    TEXT_TERTIARY = "#888899"      # captions, hints
    TEXT_DISABLED = "#4a4a58"

    # Accent
    ACCENT = "#5b8def"         # primary action blue
    ACCENT_HOVER = "#6f9bf2"

    # Status colors
    GOOD = "#3dd68c"
    WARN = "#f5a623"
    CRIT = "#ec5f5f"
    NEUTRAL = "#8b8b9e"

    # Borders
    BORDER = "#383848"
    BORDER_HOVER = "#4a4a60"

    # Graph colors
    GRAPH_CPU = "#5b8def"
    GRAPH_RAM = "#3dd68c"
    GRAPH_NET = "#c4a7e7"
    GRAPH_DISK = "#f5a623"
    GRAPH_BAT = "#5ac8fa"

    # Badge backgrounds (semi-transparent pastel for dark)
    BADGE_CRIT_BG = "#3d2020"
    BADGE_WARN_BG = "#3d3010"
    BADGE_GOOD_BG = "#103d20"

    # Shadows
    SHADOW = QColor(0, 0, 0, 80)


class LightPalette:
    BG_BASE = "#f5f5f7"
    BG_CARD = "#ffffff"
    BG_CARD_HOVER = "#f0f0f2"
    BG_ELEVATED = "#e5e5ea"

    TEXT_PRIMARY = "#1d1d1f"
    TEXT_SECONDARY = "#6e6e73"
    TEXT_TERTIARY = "#86868b"
    TEXT_DISABLED = "#c7c7cc"

    ACCENT = "#0071e3"
    ACCENT_HOVER = "#0077ed"

    GOOD = "#059669"
    WARN = "#d97706"
    CRIT = "#dc2626"
    NEUTRAL = "#86868b"

    BORDER = "#e5e5ea"
    BORDER_HOVER = "#d2d2d7"

    # Graph colors
    GRAPH_CPU = "#0071e3"
    GRAPH_RAM = "#059669"
    GRAPH_NET = "#7c3aed"
    GRAPH_DISK = "#d97706"
    GRAPH_BAT = "#0ea5e9"

    # Badge backgrounds (pastel for light)
    BADGE_CRIT_BG = "#fee2e2"
    BADGE_WARN_BG = "#fef3c7"
    BADGE_GOOD_BG = "#d1fae5"

    SHADOW = QColor(0, 0, 0, 20)


def get_palette(theme: str = "light"):
    return DarkPalette if theme == "dark" else LightPalette
