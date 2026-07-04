"""ReportCard — card showing a generated report with download/delete actions."""
from pathlib import Path
from typing import Optional

from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QLabel, QPushButton
from PySide6.QtCore import Qt, Signal


class ReportCard(QFrame):
    """A single report item: name + date + actions."""

    download_clicked = Signal(str)
    delete_clicked = Signal(str)

    def __init__(self, filepath: str, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self._filepath = filepath
        path = Path(filepath)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(16)

        # Info column
        col = QVBoxLayout()
        col.setSpacing(4)
        name_lbl = QLabel(path.stem)
        name_lbl.setObjectName("cardStatus")
        col.addWidget(name_lbl)
        try:
            size_kb = path.stat().st_size / 1024
            size_text = f"{size_kb:.0f} KB • HTML"
        except (FileNotFoundError, OSError):
            size_text = "Silinmiş"
        size_lbl = QLabel(size_text)
        size_lbl.setObjectName("cardHint")
        col.addWidget(size_lbl)
        layout.addLayout(col, 1)

        # Actions
        dl_btn = QPushButton("Aç")
        dl_btn.setObjectName("ghostBtn")
        dl_btn.clicked.connect(lambda: self.download_clicked.emit(self._filepath))
        layout.addWidget(dl_btn)

        del_btn = QPushButton("Sil")
        del_btn.setObjectName("ghostBtn")
        del_btn.clicked.connect(lambda: self.delete_clicked.emit(self._filepath))
        layout.addWidget(del_btn)
