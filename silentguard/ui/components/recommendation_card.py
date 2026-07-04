"""RecommendationCard — suggestion card with semantic modern icons.

Icons are selected by category via RecommendationIconProvider.
All icons are outline-style, theme-aware, single-color.
"""
from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QLabel, QPushButton
from PySide6.QtCore import Qt, Signal

from silentguard.ui.theme import CARD_PADDING, SM, LG, get_icon


class RecommendationIconProvider:
    """Maps recommendation categories to semantic icon names.

    Usage:
        icon_name = RecommendationIconProvider.get_icon("cpu")
    """

    _CATEGORY_ICONS = {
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
        "security": "shield",
        "general": "info",
        "info": "info",
        "success": "check",
        "healthy": "check",
        "suggestion": "sparkles",
    }

    @classmethod
    def get_icon(cls, category: str) -> str:
        """Return icon name for a recommendation category.

        Falls back to 'info' for unknown categories.
        """
        return cls._CATEGORY_ICONS.get(category, "info")

    @classmethod
    def register(cls, category: str, icon_name: str) -> None:
        """Register a new category → icon mapping."""
        cls._CATEGORY_ICONS[category] = icon_name


class RecommendationCard(QFrame):
    """A card suggesting an action the user can take."""

    action_clicked = Signal()

    def __init__(self, icon_name: str, title: str, description: str,
                 action_text: str = "", theme: str = "light", parent=None):
        super().__init__(parent)
        self.setObjectName("recCard")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(CARD_PADDING, LG, CARD_PADDING, LG)
        layout.setSpacing(SM + LG)

        resolved_icon = RecommendationIconProvider.get_icon(icon_name)

        icon_lbl = QLabel()
        icon_lbl.setFixedSize(22, 22)
        icon = get_icon(resolved_icon, 22, theme=theme)
        icon_lbl.setPixmap(icon.pixmap(22, 22))
        layout.addWidget(icon_lbl, alignment=Qt.AlignVCenter)

        col = QVBoxLayout()
        col.setSpacing(4)

        title_lbl = QLabel(title)
        title_lbl.setObjectName("cardStatus")
        title_lbl.setWordWrap(True)
        col.addWidget(title_lbl)

        desc_lbl = QLabel(description)
        desc_lbl.setObjectName("cardHint")
        desc_lbl.setWordWrap(True)
        col.addWidget(desc_lbl)

        layout.addLayout(col, 1)

        if action_text:
            btn = QPushButton(action_text)
            btn.setObjectName("primaryBtn")
            btn.clicked.connect(self.action_clicked.emit)
            layout.addWidget(btn, alignment=Qt.AlignVCenter | Qt.AlignRight)
