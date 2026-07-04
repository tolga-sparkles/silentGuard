"""UI components package for SilentGuard.

Each component is self-contained and responsible only for its own display.
No business logic here — components receive data and render it.
"""
from .status_card import StatusCard
from .info_card import InfoCard
from .metric_card import MetricCard
from .sidebar import Sidebar
from .graph_widget import GraphWidget
from .process_table import ProcessTable
from .timeline_widget import TimelineWidget
from .report_card import ReportCard
from .recommendation_card import RecommendationCard
from .section_header import SectionHeader

__all__ = [
    "StatusCard",
    "InfoCard",
    "MetricCard",
    "Sidebar",
    "GraphWidget",
    "ProcessTable",
    "TimelineWidget",
    "ReportCard",
    "RecommendationCard",
    "SectionHeader",
]
