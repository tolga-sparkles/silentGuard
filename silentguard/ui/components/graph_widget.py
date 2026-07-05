"""GraphWidget — read-only chart widget using PyQtGraph."""
from typing import List, Optional

import pyqtgraph as pg
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Qt

from silentguard.ui.theme import get_palette

pg.setConfigOption("antialias", True)
pg.setConfigOption("useOpenGL", False)


class GraphWidget(QWidget):
    """A single read-only chart showing one metric over time."""

    def __init__(self, title: str, color: str = None,
                 unit: str = "%", y_max: float = 100, parent=None):
        super().__init__(parent)
        self._unit = unit
        self._pal = get_palette("light")
        self._color = color if color else self._pal.GRAPH_CPU
        self._y_max = y_max
        self.setMinimumHeight(280)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        self._title = QLabel(title)
        self._title.setObjectName("cardTitle")
        layout.addWidget(self._title)

        self._plot = pg.PlotWidget()
        self._plot.setMouseEnabled(False, False)
        self._plot.setMenuEnabled(False)
        self._plot.hideButtons()
        view_box = self._plot.getViewBox()
        view_box.setMouseEnabled(x=False, y=False)
        view_box.setMenuEnabled(False)
        view_box.wheelEvent = lambda event: event.ignore()
        self._plot.showGrid(x=False, y=True, alpha=0.12)
        if y_max:
            self._plot.setYRange(0, y_max, padding=0.08)
        self._plot.getAxis("bottom").setStyle(showValues=True)
        self._plot.getAxis("left").setTextPen(self._pal.TEXT_TERTIARY)
        self._plot.getAxis("bottom").setTextPen(self._pal.TEXT_TERTIARY)
        self._plot.setBackground(None)
        layout.addWidget(self._plot)

        self._curve = self._plot.plot(
            pen=pg.mkPen(color=self._color, width=2),
            fillLevel=0,
            brush=pg.mkBrush(self._color + "22"),
        )

        self._tooltip = self._setup_tooltip()

    def _setup_tooltip(self):
        label = pg.TextItem(anchor=(0.5, 0))
        label.setVisible(False)
        self._plot.addItem(label)

        self._vline = pg.InfiniteLine(angle=90, movable=False, pen=pg.mkPen(self._pal.TEXT_TERTIARY, width=1, style=Qt.DotLine))
        self._vline.setVisible(False)
        self._plot.addItem(self._vline)

        def on_mouse_moved(pos):
            if self._curve.xData is None or len(self._curve.xData) < 1:
                return
            vb = self._plot.getViewBox()
            mouse_point = vb.mapSceneToView(pos)
            x = mouse_point.x()
            xs = list(range(len(self._curve.yData))) if self._curve.yData is not None else []
            if not xs:
                return
            idx = min(int(x), len(xs) - 1)
            idx = max(0, idx)
            if idx >= len(self._curve.yData if self._curve.yData is not None else []):
                return
            y = self._curve.yData[idx]
            label.setText(f"{y:.1f} {self._unit}")
            label.setPos(idx, y)
            label.setVisible(True)
            self._vline.setPos(idx)
            self._vline.setVisible(True)

        self._plot.scene().sigMouseMoved.connect(on_mouse_moved)
        return label

    def update_data(self, values: List[float]) -> None:
        if values:
            self._curve.setData(values)

    def clear(self) -> None:
        self._curve.setData([])
