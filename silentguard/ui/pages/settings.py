"""Settings page with sidebar navigation — Windows 11-style.

All text is proper Turkish. Controls use theme-aware QSS from style.py.
Theme change triggers live refresh of the entire app.
"""
from typing import Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QStackedWidget, QCheckBox, QComboBox, QSlider, QSpinBox,
    QFrame,
)
from PySide6.QtCore import Qt, Signal

from silentguard.config import load_settings, save_settings
from silentguard.ui.theme import (
    PAGE_PADDING, PAGE_GAP, CARD_GAP, SM, MD, LG,
)
from silentguard.ui.components import Sidebar


SETTINGS_PAGES = [
    ("gear", "Genel"),
    ("clock", "Bildirimler"),
    ("chart", "Tema"),
    ("cpu", "Performans"),
    ("report", "Raporlar"),
]

NOTIF_LEVELS = [
    ("info", "Bilgi"),
    ("warning", "Uyarı"),
    ("critical", "Kritik"),
    ("off", "Kapalı"),
]


class _SettingRow(QFrame):
    """A row with label on left and control on right."""

    def __init__(self, label: str, parent=None):
        super().__init__(parent)
        self.setObjectName("card")

        row = QHBoxLayout(self)
        row.setContentsMargins(LG, MD, LG, MD)
        row.setSpacing(LG)

        lbl = QLabel(label)
        lbl.setObjectName("cardStatus")
        lbl.setWordWrap(True)
        row.addWidget(lbl, 1)
        self._ctrl_area = QHBoxLayout()
        self._ctrl_area.setSpacing(SM)
        row.addLayout(self._ctrl_area)

    def add_widget(self, widget) -> None:
        self._ctrl_area.addWidget(widget)


class _GeneralPage(QWidget):
    """General settings."""

    def __init__(self, settings: dict, parent=None):
        super().__init__(parent)
        self._settings = settings
        layout = QVBoxLayout(self)
        layout.setContentsMargins(PAGE_PADDING, 0, 0, 0)
        layout.setSpacing(CARD_GAP)

        title = QLabel("Genel Ayarlar")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        self._startup_chk = QCheckBox("Sistemle başlat")
        self._startup_chk.setChecked(settings.get("run_at_startup", False))
        row = _SettingRow("Bilgisayar açıldığında SilentGuard otomatik başlasın.")
        row.add_widget(self._startup_chk)
        layout.addWidget(row)

        layout.addStretch()

    def save(self) -> dict:
        self._settings["run_at_startup"] = self._startup_chk.isChecked()
        return self._settings


class _NotificationsPage(QWidget):
    """Notification settings."""

    def __init__(self, settings: dict, parent=None):
        super().__init__(parent)
        self._settings = settings
        layout = QVBoxLayout(self)
        layout.setContentsMargins(PAGE_PADDING, 0, 0, 0)
        layout.setSpacing(CARD_GAP)

        title = QLabel("Bildirim Ayarları")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        row1 = _SettingRow("Bildirim seviyesi")
        self._level_combo = QComboBox()
        for value, label in NOTIF_LEVELS:
            self._level_combo.addItem(label, value)
        current = settings.get("notification_level", "warning")
        for i, (value, _) in enumerate(NOTIF_LEVELS):
            if value == current:
                self._level_combo.setCurrentIndex(i)
                break
        row1.add_widget(self._level_combo)
        layout.addWidget(row1)

        row2 = _SettingRow("Hatırlatma aralığı (saniye)")
        self._reminder_spin = QSpinBox()
        self._reminder_spin.setRange(60, 7200)
        self._reminder_spin.setSingleStep(60)
        self._reminder_spin.setValue(settings.get("reminder_interval_sec", 1800))
        row2.add_widget(self._reminder_spin)
        layout.addWidget(row2)

        layout.addStretch()

    def save(self) -> dict:
        self._settings["notification_level"] = self._level_combo.currentData()
        self._settings["reminder_interval_sec"] = self._reminder_spin.value()
        return self._settings


class _ThemePage(QWidget):
    """Theme settings."""

    def __init__(self, settings: dict, parent=None):
        super().__init__(parent)
        self._settings = settings
        layout = QVBoxLayout(self)
        layout.setContentsMargins(PAGE_PADDING, 0, 0, 0)
        layout.setSpacing(CARD_GAP)

        title = QLabel("Tema Ayarları")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        row = _SettingRow("Görünüm")
        self._theme_combo = QComboBox()
        self._theme_combo.addItem("Açık", "light")
        self._theme_combo.addItem("Koyu", "dark")
        current = settings.get("theme", "light")
        self._theme_combo.setCurrentIndex(0 if current == "light" else 1)
        row.add_widget(self._theme_combo)
        layout.addWidget(row)

        layout.addStretch()

    def save(self) -> dict:
        self._settings["theme"] = self._theme_combo.currentData()
        return self._settings


class _PerformancePage(QWidget):
    """Performance threshold settings."""

    def __init__(self, settings: dict, parent=None):
        super().__init__(parent)
        self._settings = settings
        layout = QVBoxLayout(self)
        layout.setContentsMargins(PAGE_PADDING, 0, 0, 0)
        layout.setSpacing(CARD_GAP)

        title = QLabel("Performans Eşik Değerleri")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        self._sliders: dict = {}
        self._slider_labels: dict = {}

        for key, label, rng in [
            ("cpu_warning_threshold", "CPU uyarı eşiği (%)", (30, 95)),
            ("cpu_critical_threshold", "CPU kritik eşiği (%)", (50, 100)),
            ("ram_warning_threshold", "RAM uyarı eşiği (%)", (30, 95)),
            ("ram_critical_threshold", "RAM kritik eşiği (%)", (50, 100)),
        ]:
            val = int(settings.get(key, 70))
            row = _SettingRow(label)
            slider = QSlider(Qt.Horizontal)
            slider.setRange(rng[0], rng[1])
            slider.setValue(val)
            slider.setFixedWidth(200)

            val_label = QLabel(f"%{val}")
            val_label.setObjectName("cardHint")
            val_label.setFixedWidth(40)
            val_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

            slider.valueChanged.connect(
                lambda v, lbl=val_label: lbl.setText(f"%{v}")
            )

            row.add_widget(slider)
            row.add_widget(val_label)
            self._sliders[key] = slider
            self._slider_labels[key] = val_label
            layout.addWidget(row)

        layout.addStretch()

    def save(self) -> dict:
        for key, slider in self._sliders.items():
            self._settings[key] = float(slider.value())
        return self._settings


class _ReportsPage(QWidget):
    """Report settings."""

    def __init__(self, settings: dict, parent=None):
        super().__init__(parent)
        self._settings = settings
        layout = QVBoxLayout(self)
        layout.setContentsMargins(PAGE_PADDING, 0, 0, 0)
        layout.setSpacing(CARD_GAP)

        title = QLabel("Rapor Ayarları")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        row1 = _SettingRow("Ham veri saklama süresi (gün)")
        self._raw_spin = QSpinBox()
        self._raw_spin.setRange(1, 90)
        self._raw_spin.setValue(settings.get("retention_raw_days", 30))
        row1.add_widget(self._raw_spin)
        layout.addWidget(row1)

        layout.addStretch()

    def save(self) -> dict:
        self._settings["retention_raw_days"] = self._raw_spin.value()
        return self._settings


class SettingsWindow(QWidget):
    """Settings window with sidebar navigation."""

    theme_changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__()
        self.setObjectName("root")
        self.setWindowTitle("SilentGuard Ayarlar")
        self.setMinimumSize(720, 520)
        self.resize(780, 560)
        self._settings = load_settings()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(PAGE_PADDING, PAGE_PADDING, PAGE_PADDING, PAGE_PADDING)
        outer.setSpacing(PAGE_GAP)

        content = QHBoxLayout()
        content.setSpacing(PAGE_GAP)

        sidebar = Sidebar(SETTINGS_PAGES, theme=self._settings.get("theme", "light"))
        sidebar.page_changed.connect(self._on_page_changed)
        content.addWidget(sidebar)

        self._stack = QStackedWidget()
        self._pages: list = []
        pages_cls = [_GeneralPage, _NotificationsPage, _ThemePage, _PerformancePage, _ReportsPage]
        for cls in pages_cls:
            page = cls(self._settings)
            self._pages.append(page)
            self._stack.addWidget(page)
        content.addWidget(self._stack, 1)
        outer.addLayout(content)

        btn_row = QHBoxLayout()
        self._status = QLabel("")
        self._status.setObjectName("cardHint")
        self._save_btn = QPushButton("Kaydet")
        self._save_btn.setObjectName("primaryBtn")
        self._save_btn.clicked.connect(self._save)
        self._cancel_btn = QPushButton("İptal")
        self._cancel_btn.setObjectName("ghostBtn")
        self._cancel_btn.clicked.connect(self.close)
        btn_row.addWidget(self._status)
        btn_row.addStretch()
        btn_row.addWidget(self._cancel_btn)
        btn_row.addWidget(self._save_btn)
        outer.addLayout(btn_row)

    def _on_page_changed(self, index: int) -> None:
        self._stack.setCurrentIndex(index)

    def _save(self) -> None:
        for page in self._pages:
            self._settings = page.save()
        save_settings(self._settings)
        self._status.setText("Ayarlar kaydedildi.")
        self.theme_changed.emit(self._settings.get("theme", "light"))
