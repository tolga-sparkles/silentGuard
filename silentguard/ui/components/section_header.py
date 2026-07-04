"""SectionHeader — a labeled section divider for page layouts."""
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel
from PySide6.QtCore import Qt


class SectionHeader(QWidget):
    """A simple text header used to separate page sections."""

    def __init__(self, text: str, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        label = QLabel(text)
        label.setObjectName("sectionHeader")
        layout.addWidget(label)
        layout.addStretch()
