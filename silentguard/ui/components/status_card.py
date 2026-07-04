"""Compact health status header used by the main window."""

from typing import List

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget,
)

from silentguard.ui.theme import HERO_ICON_SIZE, get_icon, get_palette, shield_icon
from silentguard.presentation import home_status_copy


class StatusCard(QFrame):
    def __init__(self, theme: str = "light", parent=None):
        super().__init__(parent)
        self.setObjectName("statusCard")
        self.setMinimumHeight(150)
        self._theme = theme
        self._state = "idle"

        layout = QHBoxLayout(self)
        layout.setContentsMargins(34, 18, 34, 18)
        layout.setSpacing(28)
        layout.addStretch(1)

        self._icon_label = QLabel()
        self._icon_label.setFixedSize(HERO_ICON_SIZE, HERO_ICON_SIZE)
        self._icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self._icon_label)

        text_widget = QWidget()
        text_widget.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        text = QVBoxLayout(text_widget)
        text.setContentsMargins(0, 0, 0, 16)
        text.setSpacing(7)
        text.addStretch()

        self._title = QLabel("Bilgisayarınız kontrol ediliyor")
        self._title.setObjectName("heroTitle")
        self._title.setWordWrap(False)
        text.addWidget(self._title)

        self._subtitle = QLabel("Sistem ölçümleri değerlendiriliyor.")
        self._subtitle.setObjectName("heroSubtitle")
        self._subtitle.setWordWrap(False)
        text.addWidget(self._subtitle)

        check_row = QHBoxLayout()
        check_row.setSpacing(7)
        self._check_icon = QLabel()
        self._check_icon.setFixedSize(16, 16)
        check_row.addWidget(self._check_icon)
        self._check_text = QLabel("Son kontrol: Az önce")
        self._check_text.setObjectName("cardHint")
        check_row.addWidget(self._check_text)
        check_row.addStretch()
        text.addSpacing(7)
        text.addLayout(check_row)
        text.addStretch()
        layout.addWidget(text_widget)
        layout.addStretch(1)
        self._apply_state("idle")

    @staticmethod
    def _state_for_score(score: int) -> str:
        if score >= 85:
            return "good"
        if score >= 50:
            return "warn"
        return "critical"

    def _apply_state(self, state: str) -> None:
        palette = get_palette(self._theme)
        color = {
            "good": palette.GOOD,
            "warn": palette.WARN,
            "critical": palette.CRIT,
            "idle": palette.NEUTRAL,
        }[state]
        icon = shield_icon(state, HERO_ICON_SIZE, self._theme)
        self._icon_label.setPixmap(icon.pixmap(HERO_ICON_SIZE, HERO_ICON_SIZE))
        check = get_icon("activity", 16, color=color, theme=self._theme)
        self._check_icon.setPixmap(check.pixmap(16, 16))
        self._check_text.setStyleSheet(f"color: {color};")
        self._state = state

    def update_status(
        self,
        score: int,
        label: str,
        problems: List[str] = None,
        suggestions: List[str] = None,
    ) -> None:
        state = self._state_for_score(score)
        title, subtitle = home_status_copy(score)
        self._title.setText(title)
        self._subtitle.setText(subtitle)
        self._check_text.setText("Son kontrol: Az önce")
        self._apply_state(state)
