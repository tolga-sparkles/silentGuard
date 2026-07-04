"""Reference-aligned compact SilentGuard home screen."""

from typing import Any, Dict, List, Optional

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QPushButton,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from silentguard.ui.components import InfoCard, StatusCard
from silentguard.ui.theme import get_icon
from silentguard.ui.theme.colors import get_palette


RECOMMENDATION_ICONS = {
    "cpu": "activity",
    "ram": "memory",
    "memory": "memory",
    "disk": "harddrive",
    "storage": "harddrive",
    "network": "network",
    "battery": "battery_warning",
    "performance": "chart_alert",
    "trend": "chart_alert",
    "anomaly": "activity",
    "success": "check",
    "healthy": "check",
    "info": "info",
    "general": "info",
    "suggestion": "sparkles",
}


class HomePage(QWidget):
    diagnostic_requested = Signal()
    history_requested = Signal()
    reports_requested = Signal()
    settings_requested = Signal()

    def __init__(self, theme: str = "light", parent=None):
        super().__init__(parent)
        self.setObjectName("root")
        self._theme = theme

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self._content = QWidget()
        self._content.setObjectName("page")
        layout = QVBoxLayout(self._content)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(0)
        layout.addStretch(1)

        self._center_block = QWidget()
        self._center_block.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        center_layout = QVBoxLayout(self._center_block)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.setSpacing(0)

        self._status_card = StatusCard(theme)
        center_layout.addWidget(self._status_card)
        center_layout.addSpacing(16)

        cards = QHBoxLayout()
        cards.setSpacing(12)
        self._battery_card = InfoCard("battery", "Pil", theme)
        self._event_card = InfoCard("clock", "Son Olay", theme)
        self._suggestion_card = InfoCard("sparkles", "Öneri", theme)
        for card in (self._battery_card, self._event_card, self._suggestion_card):
            card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            cards.addWidget(card, 1)
        center_layout.addLayout(cards)
        center_layout.addSpacing(28)

        button_row = QHBoxLayout()
        button_row.addStretch()
        self._diagnose_button = QPushButton("Tanılama")
        self._diagnose_button.setObjectName("primaryBtn")
        self._diagnose_button.setFixedSize(176, 38)
        self._diagnose_button.clicked.connect(self.diagnostic_requested.emit)
        button_row.addWidget(self._diagnose_button)
        button_row.addStretch()
        center_layout.addLayout(button_row)
        layout.addWidget(self._center_block)
        layout.addStretch(1)
        outer.addWidget(self._content, 1)

        nav = QFrame()
        nav.setObjectName("bottomNav")
        nav_layout = QHBoxLayout(nav)
        nav_layout.setContentsMargins(34, 5, 34, 5)
        nav_layout.setSpacing(10)
        self._nav_group = QButtonGroup(nav)
        self._nav_group.setExclusive(True)
        self._nav_buttons: List[QToolButton] = []
        self._nav_icon_size = 20
        items = [
            ("home", "Ana Sayfa", None),
            ("activity", "Olaylar", self.history_requested.emit),
            ("report", "Raporlar", self.reports_requested.emit),
            ("gear", "Ayarlar", self.settings_requested.emit),
        ]
        for index, (icon_name, text, callback) in enumerate(items):
            button = QToolButton()
            button.setObjectName("navBottom")
            button.setText(text)
            button.setIcon(self._nav_icon(icon_name))
            button.setIconSize(QSize(self._nav_icon_size, self._nav_icon_size))
            button.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            button.setCheckable(True)
            button.setChecked(index == 0)
            button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            button.setFixedHeight(55)
            if callback:
                button.clicked.connect(lambda checked=False, cb=callback: self._open_external_nav(cb))
            self._nav_group.addButton(button, index)
            self._nav_buttons.append(button)
            nav_layout.addWidget(button, 1)
        outer.addWidget(nav)

    def _open_external_nav(self, callback) -> None:
        callback()
        self._reset_bottom_nav()

    def _reset_bottom_nav(self) -> None:
        if self._nav_buttons:
            self._nav_buttons[0].setChecked(True)

    def _nav_icon(self, icon_name: str) -> QIcon:
        palette = get_palette(self._theme)
        normal_pix = get_icon(
            icon_name,
            self._nav_icon_size,
            color=palette.TEXT_TERTIARY,
            theme=self._theme,
        ).pixmap(self._nav_icon_size, self._nav_icon_size)
        accent_pix = get_icon(
            icon_name,
            self._nav_icon_size,
            color=palette.ACCENT,
            theme=self._theme,
        ).pixmap(self._nav_icon_size, self._nav_icon_size)

        icon = QIcon()
        icon.addPixmap(normal_pix, QIcon.Normal, QIcon.Off)
        icon.addPixmap(accent_pix, QIcon.Active, QIcon.Off)
        icon.addPixmap(accent_pix, QIcon.Normal, QIcon.On)
        icon.addPixmap(accent_pix, QIcon.Active, QIcon.On)
        icon.addPixmap(accent_pix, QIcon.Selected, QIcon.Off)
        icon.addPixmap(accent_pix, QIcon.Selected, QIcon.On)
        return icon

    def update_status(
        self,
        score: int,
        label: str,
        problems: List[str],
        suggestions: List[str],
    ) -> None:
        self._status_card.update_status(score, label, problems, suggestions)

    def update_daily_summary(self, text: str) -> None:
        pass

    def update_top_consumers(self, procs: List[Dict[str, Any]]) -> None:
        pass

    def update_recommendations(self, items: List[Dict[str, str]]) -> None:
        if items:
            item = items[0]
            icon_name = RECOMMENDATION_ICONS.get(item.get("icon", ""), "sparkles")
            self._suggestion_card.set_icon(icon_name)
            self._suggestion_card.update_value(
                item.get("title", "Kontrol önerisi"),
                item.get("description", ""),
            )
        else:
            self._suggestion_card.set_icon("check")
            self._suggestion_card.update_value("Her şey yolunda!", "Ek bir işlem gerekmiyor.")

    def update_battery(self, percent: Optional[float], plugged: bool) -> None:
        if percent is None:
            self._battery_card.update_value("—", "Pil bilgisi henüz hazır değil.")
            return
        if plugged:
            hint = "Şarj oluyor"
        elif percent < 30:
            hint = "Uygun olduğunda şarja bağlayabilirsiniz"
        elif percent < 50:
            hint = "Yaklaşık 2 saat kaldı"
        else:
            hint = "Yaklaşık 5 saat kaldı"
        self._battery_card.update_value(f"%{percent:.0f}", hint, percent / 100)

    def update_last_event(self, timestamp: Optional[float], title: str) -> None:
        if title:
            self._event_card.update_value(
                title,
                "En çok işlemci kullanan uygulama",
            )
        else:
            self._event_card.update_value(
                "Veriler toplanıyor",
                "Uygulama kullanımı hazırlanıyor",
            )
