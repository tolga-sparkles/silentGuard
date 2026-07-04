"""Tests for calm, action-oriented user-facing language."""

import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from silentguard.alerts import AlertEngine, AlertEvent, CRITICAL, NORMAL, WARNING
from silentguard.analytics import HealthScore, daily_summary
from silentguard.reports.html_report import generate_html_report
from silentguard.presentation import (
    alert_message,
    home_status_copy,
    metric_status_label,
    present_event,
    recommendation_copy,
)
from silentguard.service import MeasurementService


class _FakeDatabase:
    def count_alerts_since(self, since):
        return 0


class _LearningBaseline:
    def is_learning(self):
        return True


class _SummaryDatabase:
    def get_daily_summary(self, date):
        return {
            "avg_cpu": 10,
            "avg_ram": 85,
            "max_cpu": 20,
            "battery_start": 90,
            "battery_end": 50,
            "top_apps": "[]",
            "critical_count": 1,
            "warning_count": 0,
        }


class _ReportDatabase:
    def get_range(self, start, end):
        return []

    def get_alerts(self, limit=50):
        return [{
            "timestamp": 1,
            "metric": "cpu",
            "old_state": "warning",
            "new_state": "critical",
            "severity": 2,
            "message": "İşlemci %95 ile kritik seviyede.",
        }]


class PresentationCopyTests(unittest.TestCase):
    def test_home_status_copy_for_all_score_bands(self):
        self.assertEqual(
            home_status_copy(90),
            ("Her şey yolunda", "Bilgisayarınız dengeli çalışıyor."),
        )
        self.assertEqual(
            home_status_copy(70),
            (
                "Bilgisayarınız yoğun çalışıyor",
                "Bazı kaynaklar şu anda daha fazla kullanılıyor.",
            ),
        )
        self.assertEqual(
            home_status_copy(30),
            (
                "Dikkat gerektiren bir durum var",
                "Performansı korumak için önerileri gözden geçirin.",
            ),
        )

    def test_metric_labels_are_calm_and_clear(self):
        self.assertEqual(metric_status_label("normal"), "Dengeli")
        self.assertEqual(metric_status_label("warning"), "Yoğun")
        self.assertEqual(metric_status_label("warning", True), "Gözden geçir")
        self.assertEqual(metric_status_label("critical"), "Dikkat")

    def test_recommendations_use_factual_actionable_copy(self):
        cpu = recommendation_copy(
            "cpu", 82, {"top_process_name": "Chrome"}
        )
        self.assertEqual(cpu["title"], "İşlemci kullanımı arttı")
        self.assertIn("Chrome", cpu["description"])
        self.assertNotIn("yüksek", cpu["title"].lower())

        battery = recommendation_copy("battery", 18)
        self.assertIn("şarja bağlayabilirsiniz", battery["description"])

    def test_alert_copy_keeps_severity_but_avoids_alarmist_wording(self):
        critical = alert_message(
            "cpu", CRITICAL, 96, {"top_process_name": "Chrome"}
        )
        self.assertIn("uzun süredir çok yoğun", critical)
        self.assertIn("Chrome", critical)
        self.assertNotIn("kritik", critical.lower())

        normal = alert_message("ram", NORMAL, 50)
        self.assertIn("dengeli", normal)

    def test_every_metric_has_copy_for_every_state(self):
        values = {"cpu": 96, "ram": 94, "disk": 8, "battery": 12}
        for metric, value in values.items():
            for state in (NORMAL, WARNING, CRITICAL):
                with self.subTest(metric=metric, state=state):
                    message = alert_message(
                        metric,
                        state,
                        value,
                        {"top_process_name": "Chrome"},
                    )
                    self.assertTrue(message)
                    self.assertNotIn("kritik", message.lower())

    def test_legacy_events_are_rewritten_only_for_display(self):
        legacy = {
            "timestamp": 1,
            "event_type": "alert",
            "title": "[CPU] İşlemci %95 ile kritik seviyede.",
            "detail": "warning → critical",
            "severity": 2,
        }
        shown = present_event(legacy)
        self.assertEqual(shown["title"], "İşlemci kullanımı dikkat gerektiriyor")
        self.assertIn("%95", shown["detail"])
        self.assertIn("kritik", legacy["title"])

        process = present_event({
            "event_type": "process_change",
            "title": "Chrome öne çıktı",
            "detail": "Önceki: Python",
            "severity": 0,
        })
        self.assertEqual(
            process["title"],
            "Chrome en fazla kaynak kullanan uygulama oldu",
        )

    def test_health_score_shape_is_compatible(self):
        health = HealthScore(_FakeDatabase(), _LearningBaseline())
        result = health.calculate(
            {"cpu_percent": 20, "ram_percent": 40, "battery_percent": 80},
            {"cpu": NORMAL, "ram": NORMAL, "disk": NORMAL, "battery": NORMAL},
        )
        self.assertEqual(set(result), {"score", "label", "reasons"})
        self.assertEqual(result["label"], "Her şey yolunda.")
        self.assertIn("dengeli", result["reasons"][0])

    def test_alert_engine_preserves_internal_state_and_severity(self):
        engine = AlertEngine()
        event = engine.force_state(
            "cpu",
            CRITICAL,
            96,
            {"top_process_name": "Chrome"},
        )
        self.assertIsNotNone(event)
        self.assertEqual(event.new_state, CRITICAL)
        self.assertEqual(event.severity, 2)
        self.assertNotIn("kritik", event.message.lower())

    def test_normal_transition_uses_info_notification(self):
        event = AlertEvent(
            metric="cpu",
            old_state=WARNING,
            new_state=NORMAL,
            message="İşlemci kullanımı yeniden dengeli seviyede.",
            severity=0,
        )
        calls = []
        fake = SimpleNamespace(
            _alert_engine=SimpleNamespace(evaluate=lambda record: [event]),
            _db=SimpleNamespace(add_alert=lambda **kwargs: None),
            _timeline=SimpleNamespace(record_alert=lambda value: None),
            alert_ready=SimpleNamespace(emit=lambda *args: None),
            _notif=SimpleNamespace(
                info=lambda *args: calls.append(("info", args)),
                warning=lambda *args: calls.append(("warning", args)),
                critical=lambda *args: calls.append(("critical", args)),
            ),
        )
        MeasurementService._process_alerts(fake, {})
        self.assertEqual([kind for kind, _ in calls], ["info"])

    def test_daily_summary_is_factual_and_solution_oriented(self):
        text = daily_summary(_SummaryDatabase(), datetime(2026, 7, 4))
        self.assertIn("rahat ve dengeli çalıştı", text)
        self.assertIn("Kullanılabilir bellek gün içinde sınırlı kaldı", text)
        self.assertIn("dikkat bildirimi", text)
        self.assertNotIn("sorun", text.lower())

    def test_html_report_rewrites_legacy_alert_copy(self):
        with TemporaryDirectory() as temp_dir:
            with patch(
                "silentguard.reports.html_report.DATA_DIR",
                Path(temp_dir),
            ):
                path = generate_html_report(
                    _ReportDatabase(),
                    datetime(2026, 7, 4),
                )
            html = Path(path).read_text(encoding="utf-8")
        self.assertIn("<h2>Bildirimler</h2>", html)
        self.assertIn("İşlemci kullanımı dikkat gerektiriyor", html)
        self.assertNotIn("kritik seviyede", html)


if __name__ == "__main__":
    unittest.main()
