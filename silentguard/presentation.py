"""User-facing Turkish copy for calm, factual system communication.

This module is intentionally free of Qt and storage dependencies so analytics,
alerts, notifications, and UI surfaces can share the same language.
"""

import re
from typing import Any, Dict, Tuple


HOME_STATUS_COPY = {
    "good": ("Her şey yolunda", "Bilgisayarınız dengeli çalışıyor."),
    "warn": (
        "Bilgisayarınız yoğun çalışıyor",
        "Bazı kaynaklar şu anda daha fazla kullanılıyor.",
    ),
    "critical": (
        "Dikkat gerektiren bir durum var",
        "Performansı korumak için önerileri gözden geçirin.",
    ),
}

METRIC_NAMES = {
    "cpu": "İşlemci",
    "ram": "Bellek",
    "disk": "Depolama",
    "battery": "Pil",
}


def home_status_copy(score: int) -> Tuple[str, str]:
    if score >= 85:
        return HOME_STATUS_COPY["good"]
    if score >= 50:
        return HOME_STATUS_COPY["warn"]
    return HOME_STATUS_COPY["critical"]


def metric_status_label(level: str, lower_is_worse: bool = False) -> str:
    if level == "critical":
        return "Dikkat"
    if level == "warning":
        return "Gözden geçir" if lower_is_worse else "Yoğun"
    return "Dengeli"


def recommendation_copy(
    metric: str,
    value: float,
    context: Dict[str, Any] | None = None,
) -> Dict[str, str]:
    context = context or {}
    if metric == "cpu":
        top = context.get("top_process_name") or "Bir uygulama"
        return {
            "icon": "cpu",
            "title": "İşlemci kullanımı arttı",
            "description": f"{top} şu anda en fazla işlemci kullanan uygulama.",
            "action": "Ayrıntılar",
        }
    if metric == "ram":
        return {
            "icon": "ram",
            "title": "Bellek yoğun",
            "description": (
                "Kullanmadığınız uygulamaları kapatmak performansa "
                "yardımcı olabilir."
            ),
            "action": "",
        }
    if metric == "disk":
        return {
            "icon": "disk",
            "title": "Depolama alanını gözden geçirin",
            "description": f"Kullanılabilir alan %{value:.0f} seviyesinde.",
            "action": "",
        }
    if metric == "battery":
        return {
            "icon": "battery",
            "title": f"Pil seviyesi %{value:.0f}",
            "description": "Uygun olduğunda cihazı şarja bağlayabilirsiniz.",
            "action": "",
        }
    return {
        "icon": "info",
        "title": "Sistem önerisi",
        "description": "Ayrıntıları gözden geçirebilirsiniz.",
        "action": "",
    }


def alert_message(
    metric: str,
    state: str,
    value: float,
    context: Dict[str, Any] | None = None,
) -> str:
    context = context or {}
    if metric == "cpu":
        top = context.get("top_process_name") or "Bilinmeyen uygulama"
        if state == "critical":
            return (
                f"İşlemci kullanımı uzun süredir çok yoğun (%{value:.0f}). "
                f"En fazla kaynak kullanan uygulama: {top}. "
                "Yanıt vermeyen uygulamaları kontrol edin."
            )
        if state == "warning":
            return (
                f"İşlemci kullanımı bir süredir yoğun (%{value:.0f}). "
                f"{top} şu anda en fazla işlemci kullanan uygulama."
            )
        return "İşlemci kullanımı yeniden dengeli seviyede."

    if metric == "ram":
        if state == "critical":
            return (
                f"Bellek kullanımı uzun süredir çok yoğun (%{value:.0f}). "
                "Kullanmadığınız uygulamaları kapatmak performansa yardımcı olabilir."
            )
        if state == "warning":
            return f"Bellek kullanımı bir süredir yoğun (%{value:.0f})."
        return "Bellek kullanımı yeniden dengeli seviyede."

    if metric == "disk":
        if state == "critical":
            return (
                f"Kullanılabilir depolama alanı %{value:.0f} seviyesinde. "
                "Yer açabileceğiniz dosyaları gözden geçirin."
            )
        if state == "warning":
            return (
                f"Kullanılabilir depolama alanı %{value:.0f} seviyesinde. "
                "Uygun olduğunda depolama alanını gözden geçirebilirsiniz."
            )
        return "Depolama alanı yeniden dengeli seviyede."

    if metric == "battery":
        if state == "critical":
            return (
                f"Pil seviyesi %{value:.0f}. "
                "Uygun olduğunda cihazı şarja bağlayın."
            )
        if state == "warning":
            return (
                f"Pil seviyesi %{value:.0f}. "
                "Uygun olduğunda cihazı şarja bağlayabilirsiniz."
            )
        return "Pil seviyesi yeterli aralıkta."

    return "Sistem durumu güncellendi."


def insight_message(
    metric: str,
    level: str,
    value: float,
    context: Dict[str, Any] | None = None,
) -> str:
    context = context or {}
    if level in ("warning", "critical"):
        return alert_message(metric, level, value, context)
    if metric == "cpu":
        return f"İşlemci kullanımı dengeli (%{value:.0f})."
    if metric == "ram":
        return f"Bellek kullanımı dengeli (%{value:.0f})."
    if metric == "disk":
        return f"Kullanılabilir depolama alanı %{value:.0f}."
    if metric == "battery":
        return f"Pil seviyesi %{value:.0f}."
    return "Sistem dengeli çalışıyor."


def present_event(event: Dict[str, Any]) -> Dict[str, Any]:
    """Return a display-only copy of an event, including legacy event text."""
    presented = dict(event)
    title = str(event.get("title", "Sistem etkinliği"))
    detail = str(event.get("detail", ""))
    event_type = event.get("event_type", "")

    if event_type == "process_change" and title.endswith(" öne çıktı"):
        process = title.removesuffix(" öne çıktı")
        presented["title"] = f"{process} en fazla kaynak kullanan uygulama oldu"
        presented["detail"] = detail.replace("Önceki:", "Önceki uygulama:")
        return presented

    if event_type != "alert":
        return presented

    metric_match = re.match(r"\[([A-Za-z]+)\]", title)
    metric = metric_match.group(1).lower() if metric_match else "system"
    metric_name = METRIC_NAMES.get(metric, "Sistem")
    value_match = re.search(r"%(\d+(?:[.,]\d+)?)", title)
    value = value_match.group(1) if value_match else ""
    severity = int(event.get("severity", 0) or 0)

    if severity >= 2:
        presented["title"] = f"{metric_name} kullanımı dikkat gerektiriyor"
        presented["detail"] = (
            f"Ölçülen değer %{value}. Önerileri gözden geçirin."
            if value
            else "Önerileri gözden geçirin."
        )
    elif severity == 1:
        presented["title"] = f"{metric_name} kullanımı için bir öneri var"
        presented["detail"] = (
            f"Ölçülen değer %{value}. Ayrıntıları inceleyebilirsiniz."
            if value
            else "Ayrıntıları inceleyebilirsiniz."
        )
    else:
        presented["title"] = f"{metric_name} kullanımı dengelendi"
        presented["detail"] = "Değerler yeniden dengeli aralıkta."
    return presented
