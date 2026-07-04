"""Shared control polish helpers."""

from PySide6.QtWidgets import QComboBox, QListView


def polish_combo_box(combo: QComboBox, min_width: int = 150) -> QComboBox:
    combo.setMinimumWidth(min_width)
    combo.setMaxVisibleItems(8)
    view = QListView()
    view.setObjectName("comboPopup")
    view.setMinimumWidth(min_width)
    view.setUniformItemSizes(True)
    combo.setView(view)
    return combo
