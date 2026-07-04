"""Design system package for SilentGuard.

All UI styling comes from here — colors, spacing, fonts, icons, stylesheets.
No magic values allowed in widget code.
"""
from .colors import get_palette, DarkPalette, LightPalette
from .spacing import *
from .fonts import *
from .icons import get_icon, shield_icon, battery_icon, clock_icon, tray_icon
from .style import get_stylesheet

__all__ = [
    "get_palette", "DarkPalette", "LightPalette",
    "get_stylesheet",
    "get_icon", "shield_icon", "battery_icon", "clock_icon", "tray_icon",
]
