"""Sidebar — navigation sidebar for the diagnostic window.

Vertical button list with icons. Uses checkable buttons for page selection.
"""
from typing import List, Tuple

from PySide6.QtWidgets import QFrame, QVBoxLayout, QPushButton, QButtonGroup
from PySide6.QtCore import Signal, QSize

from silentguard.ui.theme import (
    get_icon, SIDEBAR_WIDTH, SIDEBAR_ITEM_PADDING, SIDEBAR_ICON_SIZE, LG,
)


class Sidebar(QFrame):
    """Vertical navigation sidebar with icon + label buttons."""

    page_changed = Signal(int)

    def __init__(self, pages: List[Tuple[str, str]], theme: str = "light",
                 parent=None):
        """
        Args:
            pages: list of (icon_name, label) tuples
        """
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(SIDEBAR_WIDTH)
        self._theme = theme

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 18, 10, 18)
        layout.setSpacing(7)

        self._btn_group = QButtonGroup(self)
        self._btn_group.setExclusive(True)
        self._buttons: List[QPushButton] = []

        for i, (icon_name, label) in enumerate(pages):
            btn = QPushButton(f"  {label}")
            btn.setObjectName("navItem")
            btn.setCheckable(True)
            btn.setChecked(i == 0)
            icon = get_icon(icon_name, SIDEBAR_ICON_SIZE, theme=theme)
            btn.setIcon(icon)
            btn.setIconSize(QSize(SIDEBAR_ICON_SIZE, SIDEBAR_ICON_SIZE))
            btn.setFixedHeight(43)
            btn.clicked.connect(lambda checked, idx=i: self._on_clicked(idx))
            self._btn_group.addButton(btn, i)
            self._buttons.append(btn)
            layout.addWidget(btn)

        layout.addStretch()

    def _on_clicked(self, index: int) -> None:
        self.page_changed.emit(index)

    def set_current(self, index: int) -> None:
        if 0 <= index < len(self._buttons):
            self._buttons[index].setChecked(True)
            self.page_changed.emit(index)
