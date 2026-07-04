"""Single report list row."""

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from silentguard.ui.theme import get_icon, get_palette


class ReportCard(QFrame):
    download_clicked = Signal(str)
    delete_clicked = Signal(str)

    def __init__(self, filepath: str, theme: str = "light", parent=None):
        super().__init__(parent)
        self.setObjectName("reportCard")
        self._filepath = filepath
        path = Path(filepath)
        palette = get_palette(theme)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 12, 12, 12)
        layout.setSpacing(12)

        icon = QLabel()
        icon.setFixedSize(22, 22)
        icon.setPixmap(get_icon("report", 22, color=palette.ACCENT, theme=theme).pixmap(22, 22))
        layout.addWidget(icon)
        details = QVBoxLayout()
        details.setSpacing(3)
        name = QLabel(path.stem.replace("_", " "))
        name.setObjectName("cardStatus")
        details.addWidget(name)
        try:
            stamp = datetime.fromtimestamp(path.stat().st_mtime).strftime("%d.%m.%Y %H:%M")
            size = path.stat().st_size / (1024 * 1024)
            metadata = f"Oluşturulma: {stamp}"
            size_text = f"{size:.1f} MB"
        except OSError:
            metadata, size_text = "Dosya bulunamadı", "—"
        meta = QLabel(metadata)
        meta.setObjectName("cardHint")
        details.addWidget(meta)
        layout.addLayout(details, 1)
        size_label = QLabel(size_text)
        size_label.setObjectName("cardHint")
        layout.addWidget(size_label)
        open_button = QPushButton("Aç")
        open_button.setObjectName("reportOpenBtn")
        open_button.setToolTip("Raporu aç")
        open_button.setIcon(get_icon("report", 16, color="#ffffff", theme=theme))
        open_button.setFixedSize(76, 34)
        open_button.clicked.connect(lambda: self.download_clicked.emit(self._filepath))
        layout.addWidget(open_button)
