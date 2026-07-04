"""StatusCard — the hero status card on the main page.

Large shield icon + hero title + subtitle.
State changes via QSS property + polish (border color transition).
"""
from typing import List, Optional

from PySide6.QtWidgets import QFrame, QVBoxLayout, QLabel, QSizePolicy
from PySide6.QtCore import Qt

from silentguard.ui.theme import shield_icon, HERO_PADDING, HERO_RADIUS, HERO_ICON_SIZE


class StatusCard(QFrame):
    """The main status card — shield icon + status text."""

    def __init__(self, theme: str = "light", parent=None):
        super().__init__(parent)
        self.setObjectName("heroCard")
        self.setProperty("heroCardIdle", True)
        self.setMinimumHeight(260)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self._theme = theme
        self._current_state = "idle"

        layout = QVBoxLayout(self)
        layout.setContentsMargins(HERO_PADDING, HERO_PADDING, HERO_PADDING, HERO_PADDING)
        layout.setSpacing(0)
        layout.addStretch(1)

        self._icon_label = QLabel()
        self._icon_label.setAlignment(Qt.AlignCenter)
        self._icon_label.setFixedSize(HERO_ICON_SIZE, HERO_ICON_SIZE)
        self._set_icon("idle")
        layout.addWidget(self._icon_label, alignment=Qt.AlignCenter)
        layout.addSpacing(20)

        self._title = QLabel("Bilgisayar durumu kontrol ediliyor...")
        self._title.setObjectName("heroTitle")
        self._title.setAlignment(Qt.AlignCenter)
        self._title.setWordWrap(True)
        layout.addWidget(self._title)
        layout.addSpacing(8)

        self._subtitle = QLabel("Lütfen bekleyin...")
        self._subtitle.setObjectName("heroSubtitle")
        self._subtitle.setAlignment(Qt.AlignCenter)
        self._subtitle.setWordWrap(True)
        layout.addWidget(self._subtitle)

        layout.addStretch(2)

    def _set_icon(self, state: str) -> None:
        icon = shield_icon(state, HERO_ICON_SIZE, self._theme)
        self._icon_label.setPixmap(icon.pixmap(HERO_ICON_SIZE, HERO_ICON_SIZE))

    def _state_for_score(self, score: int) -> str:
        if score >= 85:
            return "good"
        elif score >= 50:
            return "warn"
        else:
            return "critical"

    def _subtitle_for_state(self, state: str) -> str:
        return {
            "good": "Tüm sistemler sağlıklı çalışıyor.",
            "warn": "Küçük notlar var, endişelenecek bir şey yok.",
            "critical": "Dikkat gereken durumlar var, lütfen kontrol edin.",
            "idle": "Sisteminizi değerlendiriyoruz...",
        }.get(state, "...")

    def update_status(self, score: int, label: str,
                      problems: List[str] = None, suggestions: List[str] = None) -> None:
        new_state = self._state_for_score(score)

        self._set_icon(new_state)
        self._title.setText(label)
        self._subtitle.setText(self._subtitle_for_state(new_state))

        for s in ("heroCardGood", "heroCardWarn", "heroCardCritical", "heroCardIdle"):
            self.setProperty(s, False)
        state_map = {
            "good": "heroCardGood",
            "warn": "heroCardWarn",
            "critical": "heroCardCritical",
            "idle": "heroCardIdle",
        }
        self.setProperty(state_map.get(new_state, "heroCardIdle"), True)
        self.style().unpolish(self)
        self.style().polish(self)

        self._current_state = new_state
