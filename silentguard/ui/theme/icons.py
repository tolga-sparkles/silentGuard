"""SVG icon system for SilentGuard design system.

SVG files are preferred when available. QPainter drawers are kept as a
fallback for icons that do not have an SVG asset yet.
"""
from pathlib import Path
import re
from typing import Optional

from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QPen, QBrush, QPainterPath
from PySide6.QtCore import Qt, QPointF, QRectF, QByteArray
from PySide6.QtSvg import QSvgRenderer

from silentguard.ui.theme.colors import get_palette

_cache = {}
_svg_text_cache = {}
_SVG_DIR = Path(__file__).with_name("icons")

_SVG_FILES = {
    "startup": "startup.svg",
    "good": "good.svg",
    "normal": "normal.svg",
    "bad": "bad.svg",
    "battery": "battery.svg",
    "clock": "clock.svg",
    "chart": "chart.svg",
    "home": "home.svg",
    "cpu": "cpu.svg",
    "list": "list.svg",
    "timeline": "timeline.svg",
    "report": "report.svg",
    "gear": "gear.svg",
    "activity": "activity.svg",
    "memory": "memory.svg",
    "harddrive": "harddrive.svg",
    "network": "network.svg",
    "battery_warning": "battery_warning.svg",
    "chart_alert": "chart_alert.svg",
    "check": "check.svg",
    "info": "info.svg",
    "sparkles": "sparkles.svg",
}

_SHIELD_SVG_BY_STATE = {
    "good": "good",
    "warn": "normal",
    "critical": "bad",
    "idle": "startup",
}

_SOFT_FILL_COLORS = {
    "#d1fae5",
    "#fdf2e9",
    "#fee2e2",
}

def _svg_text(name: str) -> Optional[str]:
    filename = _SVG_FILES.get(name)
    if filename is None:
        return None

    path = _SVG_DIR / filename
    if not path.exists():
        return None

    cached = _svg_text_cache.get(path)
    if cached is not None:
        return cached

    text = path.read_text(encoding="utf-8")
    _svg_text_cache[path] = text
    return text


def _theme_svg(svg: str, color: str, fill_color: Optional[str] = None) -> str:
    """Apply theme colors to an SVG without changing transparent/none paints."""
    fill_color = fill_color or color

    def replace_attr(match):
        attr, value = match.group(1), match.group(2)
        if value.lower() == "none":
            return match.group(0)
        replacement = fill_color if attr == "fill" and value.lower() in _SOFT_FILL_COLORS else color
        return f'{attr}="{replacement}"'

    svg = re.sub(r'\b(stroke|fill)="([^"]+)"', replace_attr, svg)
    return svg


def _svg_pixmap(name: str, size: int, color: str, theme: str,
                fill_color: Optional[str] = None) -> Optional[QPixmap]:
    svg = _svg_text(name)
    if svg is None:
        return None

    renderer = QSvgRenderer(QByteArray(_theme_svg(svg, color, fill_color).encode("utf-8")))
    if not renderer.isValid():
        return None

    pix = QPixmap(size, size)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return pix


def _pixmap(draw_fn, size: int) -> QPixmap:
    pix = QPixmap(size, size)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    draw_fn(p, size)
    p.end()
    return pix


# ---- Shape drawers ----

def _shield(p, s, color, variant="good"):
    cx = s / 2
    path = QPainterPath()
    path.moveTo(cx, s * 0.12)
    path.lineTo(s * 0.85, s * 0.28)
    path.lineTo(s * 0.85, s * 0.55)
    path.cubicTo(s * 0.85, s * 0.78, cx, s * 0.92, cx, s * 0.92)
    path.cubicTo(cx, s * 0.92, s * 0.15, s * 0.78, s * 0.15, s * 0.55)
    path.lineTo(s * 0.15, s * 0.28)
    path.closeSubpath()
    p.setBrush(QBrush(color))
    p.setPen(QPen(color.darker(120), 2))
    p.drawPath(path)
    pen = QPen(QColor("#ffffff"), s * 0.035, Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    if variant == "good":
        check = QPainterPath()
        check.moveTo(s * 0.38, s * 0.52)
        check.lineTo(s * 0.47, s * 0.62)
        check.lineTo(s * 0.65, s * 0.40)
        p.drawPath(check)
    elif variant == "warn":
        p.drawLine(QPointF(cx, s * 0.38), QPointF(cx, s * 0.60))
        p.setBrush(QColor("#ffffff"))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(cx, s * 0.72), s * 0.03, s * 0.03)
    elif variant == "critical":
        p.drawLine(QPointF(s * 0.38, s * 0.42), QPointF(s * 0.62, s * 0.62))
        p.drawLine(QPointF(s * 0.62, s * 0.42), QPointF(s * 0.38, s * 0.62))


def _battery(p, s, color, level=1.0):
    p.setPen(QPen(color, s * 0.025))
    p.setBrush(Qt.NoBrush)
    body = QRectF(s * 0.18, s * 0.30, s * 0.55, s * 0.40)
    p.drawRoundedRect(body, s * 0.04, s * 0.04)
    cap = QRectF(s * 0.73, s * 0.40, s * 0.08, s * 0.20)
    p.drawRoundedRect(cap, s * 0.02, s * 0.02)
    fill_w = (s * 0.55 - s * 0.06) * max(0, min(1, level))
    fill = QRectF(s * 0.21, s * 0.33, fill_w, s * 0.34)
    p.setBrush(QBrush(color))
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(fill, s * 0.02, s * 0.02)


def _clock(p, s, color):
    cx, cy = s / 2, s / 2
    r = s * 0.36
    p.setPen(QPen(color, s * 0.025))
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(QPointF(cx, cy), r, r)
    pen = QPen(color, s * 0.03, Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    p.drawLine(QPointF(cx, cy), QPointF(cx, cy - r * 0.65))
    p.drawLine(QPointF(cx, cy), QPointF(cx + r * 0.45, cy))


def _chart(p, s, color):
    pen = QPen(color, s * 0.03, Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    p.drawLine(QPointF(s * 0.20, s * 0.20), QPointF(s * 0.20, s * 0.80))
    p.drawLine(QPointF(s * 0.20, s * 0.80), QPointF(s * 0.80, s * 0.80))
    path = QPainterPath()
    path.moveTo(s * 0.25, s * 0.65)
    path.lineTo(s * 0.40, s * 0.45)
    path.lineTo(s * 0.55, s * 0.55)
    path.lineTo(s * 0.75, s * 0.30)
    p.drawPath(path)


def _home(p, s, color):
    pen = QPen(color, s * 0.035, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    path = QPainterPath()
    path.moveTo(s * 0.50, s * 0.20)
    path.lineTo(s * 0.82, s * 0.48)
    path.lineTo(s * 0.82, s * 0.80)
    path.lineTo(s * 0.60, s * 0.80)
    path.lineTo(s * 0.60, s * 0.60)
    path.lineTo(s * 0.40, s * 0.60)
    path.lineTo(s * 0.40, s * 0.80)
    path.lineTo(s * 0.18, s * 0.80)
    path.lineTo(s * 0.18, s * 0.48)
    path.closeSubpath()
    p.drawPath(path)


def _cpu(p, s, color):
    pen = QPen(color, s * 0.03, Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(QRectF(s * 0.25, s * 0.25, s * 0.50, s * 0.50), s * 0.06, s * 0.06)
    p.drawRoundedRect(QRectF(s * 0.35, s * 0.35, s * 0.30, s * 0.30), s * 0.03, s * 0.03)
    for i in range(4):
        x = s * (0.35 + i * 0.10)
        p.drawLine(QPointF(x, s * 0.15), QPointF(x, s * 0.25))
        p.drawLine(QPointF(x, s * 0.75), QPointF(x, s * 0.85))


def _list(p, s, color):
    pen = QPen(color, s * 0.03, Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    for i in range(4):
        y = s * (0.25 + i * 0.18)
        p.drawLine(QPointF(s * 0.20, y), QPointF(s * 0.30, y))
        p.drawLine(QPointF(s * 0.40, y), QPointF(s * 0.80, y))


def _timeline(p, s, color):
    pen = QPen(color, s * 0.03, Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    p.drawLine(QPointF(s * 0.30, s * 0.15), QPointF(s * 0.30, s * 0.85))
    for i in range(4):
        y = s * (0.22 + i * 0.20)
        p.setBrush(QBrush(color))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(s * 0.30, y), s * 0.04, s * 0.04)
        pen = QPen(color, s * 0.025)
        p.setPen(pen)
        p.drawLine(QPointF(s * 0.36, y), QPointF(s * 0.80, y))


def _report(p, s, color):
    pen = QPen(color, s * 0.03, Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    path = QPainterPath()
    path.moveTo(s * 0.25, s * 0.15)
    path.lineTo(s * 0.65, s * 0.15)
    path.lineTo(s * 0.80, s * 0.30)
    path.lineTo(s * 0.80, s * 0.85)
    path.lineTo(s * 0.25, s * 0.85)
    path.closeSubpath()
    p.drawPath(path)
    p.drawLine(QPointF(s * 0.35, s * 0.45), QPointF(s * 0.65, s * 0.45))
    p.drawLine(QPointF(s * 0.35, s * 0.55), QPointF(s * 0.65, s * 0.55))
    p.drawLine(QPointF(s * 0.35, s * 0.65), QPointF(s * 0.55, s * 0.65))


def _gear(p, s, color):
    cx, cy = s / 2, s / 2
    r_out = s * 0.32
    r_in = s * 0.22
    pen = QPen(color, s * 0.03)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(QPointF(cx, cy), r_out, r_out)
    p.drawEllipse(QPointF(cx, cy), r_in, r_in)
    for i in range(8):
        import math
        a = i * math.pi / 4
        x1 = cx + r_out * math.cos(a)
        y1 = cy + r_out * math.sin(a)
        x2 = cx + (r_out + s * 0.08) * math.cos(a)
        y2 = cy + (r_out + s * 0.08) * math.sin(a)
        p.drawLine(QPointF(x1, y1), QPointF(x2, y2))


# ---- Modern outline icons for recommendations ----

def _activity(p, s, color):
    """Activity / pulse line — for CPU anomalies."""
    pen = QPen(color, s * 0.04, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    path = QPainterPath()
    path.moveTo(s * 0.10, s * 0.50)
    path.lineTo(s * 0.32, s * 0.50)
    path.lineTo(s * 0.38, s * 0.28)
    path.lineTo(s * 0.46, s * 0.72)
    path.lineTo(s * 0.54, s * 0.20)
    path.lineTo(s * 0.62, s * 0.50)
    path.lineTo(s * 0.90, s * 0.50)
    p.drawPath(path)


def _memory(p, s, color):
    """Memory stick — for RAM recommendations."""
    pen = QPen(color, s * 0.035, Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    body = QRectF(s * 0.18, s * 0.28, s * 0.64, s * 0.34)
    p.drawRoundedRect(body, s * 0.04, s * 0.04)
    for i in range(4):
        x = s * (0.28 + i * 0.12)
        p.drawLine(QPointF(x, s * 0.28), QPointF(x, s * 0.40))
    for i in range(3):
        y = s * (0.72 + i * 0.04)
        p.drawLine(QPointF(s * 0.30, y), QPointF(s * 0.70, y))


def _harddrive(p, s, color):
    """Hard drive — for disk recommendations."""
    pen = QPen(color, s * 0.035, Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(QRectF(s * 0.18, s * 0.22, s * 0.64, s * 0.56), s * 0.06, s * 0.06)
    p.drawEllipse(QPointF(s * 0.50, s * 0.50), s * 0.16, s * 0.16)
    p.drawEllipse(QPointF(s * 0.50, s * 0.50), s * 0.06, s * 0.06)


def _network(p, s, color):
    """Network / globe — for network recommendations."""
    pen = QPen(color, s * 0.03, Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    cx, cy = s / 2, s / 2
    r = s * 0.36
    p.drawEllipse(QPointF(cx, cy), r, r)
    p.drawLine(QPointF(cx - r, cy), QPointF(cx + r, cy))
    p.drawLine(QPointF(cx, cy - r), QPointF(cx, cy + r))
    path = QPainterPath()
    path.moveTo(cx, cy - r)
    path.cubicTo(cx + r * 0.7, cy - r * 0.5, cx + r * 0.7, cy + r * 0.5, cx, cy + r)
    path.moveTo(cx, cy - r)
    path.cubicTo(cx - r * 0.7, cy - r * 0.5, cx - r * 0.7, cy + r * 0.5, cx, cy + r)
    p.drawPath(path)


def _battery_warning(p, s, color):
    """Battery with warning — for battery recommendations."""
    pen = QPen(color, s * 0.03, Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    body = QRectF(s * 0.15, s * 0.30, s * 0.60, s * 0.40)
    p.drawRoundedRect(body, s * 0.04, s * 0.04)
    cap = QRectF(s * 0.75, s * 0.40, s * 0.08, s * 0.20)
    p.drawRoundedRect(cap, s * 0.02, s * 0.02)
    cx = s * 0.45
    p.drawLine(QPointF(cx, s * 0.40), QPointF(cx, s * 0.52))
    p.setBrush(QBrush(color))
    p.setPen(Qt.NoPen)
    p.drawEllipse(QPointF(cx, s * 0.58), s * 0.02, s * 0.02)


def _chart_alert(p, s, color):
    """Chart with alert — for performance anomaly recommendations."""
    pen = QPen(color, s * 0.03, Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    p.drawLine(QPointF(s * 0.15, s * 0.20), QPointF(s * 0.15, s * 0.80))
    p.drawLine(QPointF(s * 0.15, s * 0.80), QPointF(s * 0.55, s * 0.80))
    p.drawLine(QPointF(s * 0.25, s * 0.65), QPointF(s * 0.35, s * 0.50))
    p.drawLine(QPointF(s * 0.35, s * 0.50), QPointF(s * 0.45, s * 0.60))
    tri = QPainterPath()
    tri.moveTo(s * 0.68, s * 0.35)
    tri.lineTo(s * 0.85, s * 0.65)
    tri.lineTo(s * 0.51, s * 0.65)
    tri.closeSubpath()
    p.drawPath(tri)
    p.drawLine(QPointF(s * 0.68, s * 0.46), QPointF(s * 0.68, s * 0.56))
    p.setBrush(QBrush(color))
    p.setPen(Qt.NoPen)
    p.drawEllipse(QPointF(s * 0.68, s * 0.61), s * 0.015, s * 0.015)


def _check(p, s, color):
    """Circle check — for healthy/general recommendations."""
    pen = QPen(color, s * 0.035, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    cx, cy = s / 2, s / 2
    p.drawEllipse(QPointF(cx, cy), s * 0.34, s * 0.34)
    path = QPainterPath()
    path.moveTo(s * 0.36, s * 0.50)
    path.lineTo(s * 0.46, s * 0.60)
    path.lineTo(s * 0.66, s * 0.38)
    p.drawPath(path)


def _info(p, s, color):
    """Info circle — for general info recommendations."""
    pen = QPen(color, s * 0.035, Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    cx, cy = s / 2, s / 2
    p.drawEllipse(QPointF(cx, cy), s * 0.34, s * 0.34)
    p.drawLine(QPointF(cx, s * 0.42), QPointF(cx, s * 0.44))
    p.drawLine(QPointF(cx, s * 0.50), QPointF(cx, s * 0.64))
    p.setBrush(QBrush(color))
    p.setPen(Qt.NoPen)
    p.drawEllipse(QPointF(cx, s * 0.36), s * 0.02, s * 0.02)


def _sparkles(p, s, color):
    """Sparkles — for general positive recommendations."""
    pen = QPen(color, s * 0.03, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    cx = s * 0.42
    path = QPainterPath()
    path.moveTo(cx, s * 0.20)
    path.lineTo(cx + s * 0.06, s * 0.36)
    path.lineTo(cx + s * 0.14, s * 0.42)
    path.lineTo(cx + s * 0.06, s * 0.48)
    path.lineTo(cx, s * 0.64)
    path.lineTo(cx - s * 0.06, s * 0.48)
    path.lineTo(cx - s * 0.14, s * 0.42)
    path.lineTo(cx - s * 0.06, s * 0.36)
    path.closeSubpath()
    p.drawPath(path)
    cx2 = s * 0.68
    path2 = QPainterPath()
    path2.moveTo(cx2, s * 0.52)
    path2.lineTo(cx2 + s * 0.04, s * 0.60)
    path2.lineTo(cx2 + s * 0.10, s * 0.64)
    path2.lineTo(cx2 + s * 0.04, s * 0.68)
    path2.lineTo(cx2, s * 0.76)
    path2.lineTo(cx2 - s * 0.04, s * 0.68)
    path2.lineTo(cx2 - s * 0.10, s * 0.64)
    path2.lineTo(cx2 - s * 0.04, s * 0.60)
    path2.closeSubpath()
    p.drawPath(path2)


# ---- Public API ----

_DRAWERS = {
    "shield": _shield,
    "battery": _battery,
    "clock": _clock,
    "chart": _chart,
    "home": _home,
    "cpu": _cpu,
    "list": _list,
    "timeline": _timeline,
    "report": _report,
    "gear": _gear,
    "activity": _activity,
    "memory": _memory,
    "harddrive": _harddrive,
    "network": _network,
    "battery_warning": _battery_warning,
    "chart_alert": _chart_alert,
    "check": _check,
    "info": _info,
    "sparkles": _sparkles,
}

# State → variant mapping for shield
_SHIELD_VARIANTS = {
    "good": "good",
    "warn": "warn",
    "critical": "critical",
    "idle": "good",
}


def get_icon(name: str, size: int = 32, color: str = None,
             theme: str = "light", state: str = None) -> QIcon:
    """Get a cached icon by name.

    Args:
        name: icon name (shield, battery, clock, chart, home, cpu, list, etc.)
        size: pixel size
        color: hex color string, or None to use theme default
        theme: 'dark' or 'light'
        state: for shield icons — 'good', 'warn', 'critical', 'idle'
    """
    pal = get_palette(theme)
    if color is None:
        color = pal.TEXT_TERTIARY
    if state and name == "shield":
        state_colors = {"good": pal.GOOD, "warn": pal.WARN,
                        "critical": pal.CRIT, "idle": pal.NEUTRAL}
        color = state_colors.get(state, pal.NEUTRAL)

    cache_key = (name, size, color, state, theme)
    if cache_key in _cache:
        return _cache[cache_key]

    svg_name = _SHIELD_SVG_BY_STATE.get(state, "good") if name == "shield" else name
    fill_colors = {
        "good": pal.BADGE_GOOD_BG,
        "normal": pal.BADGE_WARN_BG,
        "bad": pal.BADGE_CRIT_BG,
    }
    svg_pix = _svg_pixmap(svg_name, size, color, theme, fill_colors.get(svg_name))
    if svg_pix is not None:
        icon = QIcon(svg_pix)
        _cache[cache_key] = icon
        return icon

    drawer = _DRAWERS.get(name)
    if drawer is None:
        return QIcon()

    qcolor = QColor(color)
    variant = _SHIELD_VARIANTS.get(state, "good") if name == "shield" else None

    if name == "shield":
        def draw(p, s, c=qcolor, v=variant):
            _shield(p, s, c, v)
    elif name == "battery":
        level = 1.0
        def draw(p, s, c=qcolor, lvl=level):
            _battery(p, s, c, lvl)
    else:
        def draw(p, s, c=qcolor):
            drawer(p, s, c)

    pix = _pixmap(draw, size)
    icon = QIcon(pix)
    _cache[cache_key] = icon
    return icon


def shield_icon(state: str = "good", size: int = 96,
                theme: str = "light") -> QIcon:
    return get_icon("shield", size, state=state, theme=theme)


def battery_icon(level: float = 1.0, size: int = 32,
                 theme: str = "light") -> QIcon:
    """Battery icon with fill level."""
    pal = get_palette(theme)
    key = ("battery_level", size, level, theme)
    if key in _cache:
        return _cache[key]
    pix = _pixmap(lambda p, s: _battery(p, s, QColor(pal.ACCENT), level), size)
    icon = QIcon(pix)
    _cache[key] = icon
    return icon


def clock_icon(size: int = 32, theme: str = "light") -> QIcon:
    return get_icon("clock", size, theme=theme)


def tray_icon(size: int = 64, theme: str = "light") -> QIcon:
    return shield_icon("idle", size, theme)
