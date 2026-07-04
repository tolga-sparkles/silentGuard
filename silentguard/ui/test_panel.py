"""Test panel for manually exercising SilentGuard subsystems."""
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QTextEdit,
)
from PySide6.QtCore import Signal, Slot

from silentguard.analytics import generate_insights, daily_summary, HealthScore
from silentguard.notifications import NotificationManager
from silentguard.database import Database
from silentguard.config import load_settings
from silentguard.reports import generate_html_report
from silentguard.utils import format_bytes


class TestPanel(QWidget):
    """Panel with buttons to manually test all subsystems."""

    log_message = Signal(str)

    def __init__(self, service, parent=None):
        super().__init__(parent)
        self._service = service
        self._db = service.get_database()
        self._notif = NotificationManager()
        self._settings = load_settings()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        title = QLabel("Test Paneli")
        title.setObjectName("subtitle")
        layout.addWidget(title)

        # Row 1: measurement & insights
        row1 = QHBoxLayout()
        row1.setSpacing(8)
        for label, handler in [
            ("Anlık Ölçüm", self._test_measure),
            ("Yorum Üret", self._test_insights),
            ("Günlük Özet", self._test_summary),
            ("Sağlık Puanı", self._test_health),
        ]:
            btn = QPushButton(label)
            btn.setObjectName("testBtn")
            btn.clicked.connect(handler)
            row1.addWidget(btn)
        layout.addLayout(row1)

        # Row 2: notifications & alerts
        row2 = QHBoxLayout()
        row2.setSpacing(8)
        for label, handler in [
            ("Bildirim Test", self._test_notification),
            ("Sahte Yüksek CPU", self._test_fake_cpu),
            ("Sahte Düşük Disk", self._test_fake_disk),
            ("Normale Döndür", self._test_fake_normal),
            ("DB Temizle", self._test_clear_db),
        ]:
            btn = QPushButton(label)
            btn.setObjectName("testBtn")
            btn.clicked.connect(handler)
            row2.addWidget(btn)
        layout.addLayout(row2)

        # Row 3: reports & baseline & service
        row3 = QHBoxLayout()
        row3.setSpacing(8)
        for label, handler in [
            ("HTML Rapor", self._test_report),
            ("Baseline Yenile", self._test_baseline),
            ("Servis Başlat", self._start_service),
            ("Servis Durdur", self._stop_service),
        ]:
            btn = QPushButton(label)
            btn.setObjectName("testBtn")
            btn.clicked.connect(handler)
            row3.addWidget(btn)
        layout.addLayout(row3)

        # Log output
        log_label = QLabel("Log Çıktısı")
        log_label.setObjectName("subtitle")
        layout.addWidget(log_label)
        self._log = QTextEdit()
        self._log.setReadOnly(True)
        self._log.setFixedHeight(160)
        layout.addWidget(self._log)

    def _log_msg(self, msg: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        self._log.append(f"[{ts}] {msg}")
        self.log_message.emit(msg)

    @Slot()
    def _test_measure(self) -> None:
        record = self._service._collect()
        self._db.insert_metric(record)
        self._log_msg(
            f"Ölçüm: CPU={record['cpu_percent']:.1f}% "
            f"RAM={record['ram_percent']:.1f}% "
            f"Disk={record.get('disk_free_percent', 0):.0f}% boş "
            f"Ağ={format_bytes(record.get('net_sent_speed', 0))}/s"
        )

    @Slot()
    def _test_insights(self) -> None:
        latest = self._db.get_latest(limit=1)
        if not latest:
            self._log_msg("Veri yok.")
            return
        insights = generate_insights(latest[0])
        if not insights:
            self._log_msg("Yorum yok: her şey normal.")
        for i in insights:
            self._log_msg(f"Yorum: {i}")

    @Slot()
    def _test_summary(self) -> None:
        summary = daily_summary(self._db)
        for line in summary.splitlines():
            self._log_msg(f"Özet: {line}")

    @Slot()
    def _test_health(self) -> None:
        latest = self._db.get_latest(limit=1)
        if not latest:
            self._log_msg("Veri yok.")
            return
        states = self._service.get_alert_engine().get_states()
        hs = HealthScore(self._db, self._service.get_baseline())
        result = hs.calculate(latest[0], states)
        self._log_msg(f"Sağlık Puanı: {result['score']}/100 — {result['label']}")
        for r in result["reasons"][:3]:
            self._log_msg(f"  → {r}")

    @Slot()
    def _test_notification(self) -> None:
        self._notif.warning(
            "SilentGuard Test",
            "Bu bir test bildirimidir. Sistem normal çalışıyor.",
        )
        self._log_msg("Bildirim gönderildi.")

    @Slot()
    def _test_fake_cpu(self) -> None:
        record = self._service._collect()
        record["cpu_percent"] = 95.0
        record["ram_percent"] = 88.0
        record["top_process_name"] = "FakeHeavyApp"
        record["top_process_cpu"] = 93.0
        self._db.insert_metric(record)
        self._service.force_alert("cpu", "critical", 95.0)
        self._service.force_alert("ram", "critical", 88.0)
        self._log_msg("Sahte yüksek CPU+RAM (force critical). Bildirim gönderildi.")

    @Slot()
    def _test_fake_disk(self) -> None:
        record = self._service._collect()
        record["disk_free_percent"] = 8.0
        self._db.insert_metric(record)
        self._service.force_alert("disk", "critical", 8.0)
        self._log_msg("Sahte düşük disk (force critical). Bildirim gönderildi.")

    @Slot()
    def _test_fake_normal(self) -> None:
        """Return all metrics to normal state (triggers 'returned to normal')."""
        for metric in ("cpu", "ram", "disk", "battery"):
            self._service.force_alert(metric, "normal", 50.0)
        self._log_msg("Tüm metrikler normale döndürüldü. Bildirim gönderildi.")

    @Slot()
    def _test_clear_db(self) -> None:
        with self._db._connect() as conn:
            conn.execute("DELETE FROM metrics")
            conn.execute("DELETE FROM alerts")
            conn.execute("DELETE FROM events")
            conn.execute("DELETE FROM baseline")
            conn.commit()
        self._log_msg("Veritabanı temizlendi.")

    @Slot()
    def _test_report(self) -> None:
        path = generate_html_report(self._db)
        self._log_msg(f"Rapor oluşturuldu: {path}")

    @Slot()
    def _test_baseline(self) -> None:
        result = self._service.get_baseline().compute_from_history()
        if result:
            self._log_msg(
                f"Baseline güncellendi: CPU avg={result['cpu_avg']:.1f}%, "
                f"RAM avg={result['ram_avg']:.1f}%, "
                f"örnek={result['sample_count']}"
            )
        else:
            self._log_msg("Baseline için yeterli veri yok (7 gün gerekli).")

    @Slot()
    def _start_service(self) -> None:
        if not self._service.isRunning():
            self._service.start()
            self._log_msg("Arka plan servisi başlatıldı.")
        else:
            self._log_msg("Servis zaten çalışıyor.")

    @Slot()
    def _stop_service(self) -> None:
        if self._service.isRunning():
            self._service.stop()
            self._log_msg("Arka plan servisi durduruldu.")
        else:
            self._log_msg("Servis zaten durmuş.")
