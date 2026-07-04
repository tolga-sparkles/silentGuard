"""Application stylesheet matching the compact SilentGuard reference UI."""

from silentguard.ui.theme.colors import get_palette
from silentguard.ui.theme import fonts as F


def generate_qss(theme: str = "light") -> str:
    p = get_palette(theme)
    return f"""
    QWidget {{
        color: {p.TEXT_PRIMARY};
        font-family: {F.FONT_FAMILY};
        font-size: {F.SIZE_CAPTION}px;
    }}
    QWidget#root, QWidget#page, QStackedWidget {{
        background: {p.BG_BASE};
    }}
    QLabel {{ background: transparent; }}
    QLabel#heroTitle {{ font-size: {F.SIZE_HERO}px; font-weight: 700; }}
    QLabel#heroSubtitle {{ font-size: {F.SIZE_BODY}px; color: {p.TEXT_SECONDARY}; }}
    QLabel#pageTitle {{ font-size: {F.SIZE_TITLE}px; font-weight: 700; }}
    QLabel#sectionHeader {{ font-size: 16px; font-weight: 700; }}
    QLabel#sectionLabel, QLabel#cardTitle {{
        color: {p.TEXT_TERTIARY}; font-size: {F.SIZE_CAPTION}px; font-weight: 600;
    }}
    QLabel#cardValue {{ font-size: 19px; font-weight: 700; }}
    QLabel#cardStatus {{ font-size: {F.SIZE_BODY}px; font-weight: 600; }}
    QLabel#cardHint, QLabel#detail {{
        color: {p.TEXT_SECONDARY}; font-size: {F.SIZE_CAPTION}px;
    }}
    QLabel#good {{ color: {p.GOOD}; font-weight: 600; }}
    QLabel#warning {{ color: {p.WARN}; font-weight: 600; }}
    QLabel#critical {{ color: {p.CRIT}; font-weight: 600; }}

    QFrame#statusCard {{ background: transparent; border: none; }}
    QFrame#card, QFrame#homeInfoCard, QFrame#metricCard,
    QFrame#eventCard, QFrame#reportCard, QFrame#chartPanel,
    QFrame#statCard, QFrame#settingRow {{
        background: {p.BG_CARD};
        border: 1px solid {p.BORDER};
        border-radius: 8px;
    }}
    QFrame#homeInfoCard:hover, QFrame#eventCard:hover,
    QFrame#reportCard:hover {{ border-color: {p.BORDER_HOVER}; }}
    QFrame#bottomNav {{
        background: {p.BG_CARD};
        border-top: 1px solid {p.BORDER};
    }}

    QTabWidget::pane {{
        background: {p.BG_BASE};
        border: 1px solid {p.BORDER};
        border-radius: 6px;
        top: -1px;
    }}
    QTabBar::tab {{
        background: {p.BG_ELEVATED};
        color: {p.TEXT_SECONDARY};
        border: 1px solid {p.BORDER};
        border-bottom: none;
        padding: 7px 18px;
        min-width: 82px;
    }}
    QTabBar::tab:selected {{
        background: {p.BG_CARD};
        color: {p.TEXT_PRIMARY};
        font-weight: 700;
    }}
    QTabBar::tab:first {{
        border-top-left-radius: 6px;
    }}
    QTabBar::tab:last {{
        border-top-right-radius: 6px;
    }}
    QGroupBox {{
        background: transparent;
        color: {p.TEXT_PRIMARY};
        border: 1px solid {p.BORDER};
        border-radius: 6px;
        margin-top: 12px;
        padding: 12px 10px 10px 10px;
        font-weight: 600;
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        subcontrol-position: top left;
        left: 10px;
        padding: 0 6px;
        background: {p.BG_BASE};
        color: {p.TEXT_PRIMARY};
    }}

    QPushButton {{
        background: {p.BG_ELEVATED};
        color: {p.TEXT_PRIMARY};
        border: 1px solid {p.BORDER};
        border-radius: 6px;
        padding: 8px 16px;
        font-weight: 600;
    }}
    QPushButton:hover {{ background: {p.BG_CARD_HOVER}; border-color: {p.BORDER_HOVER}; }}
    QPushButton:pressed {{ background: {p.BORDER}; }}
    QPushButton#primaryBtn {{
        background: {p.ACCENT}; color: #ffffff; border: none;
        padding: 10px 24px; min-height: 18px;
    }}
    QPushButton#primaryBtn:hover {{ background: {p.ACCENT_HOVER}; }}
    QPushButton#ghostBtn {{ background: transparent; color: {p.TEXT_SECONDARY}; }}
    QPushButton#iconBtn {{
        background: transparent; border: none; padding: 6px;
    }}
    QPushButton#reportOpenBtn {{
        background: {p.ACCENT};
        color: #ffffff;
        border: none;
        border-radius: 6px;
        padding: 7px 12px;
        font-weight: 700;
    }}
    QPushButton#reportOpenBtn:hover {{ background: {p.ACCENT_HOVER}; }}
    QPushButton#reportOpenBtn:pressed {{ background: {p.ACCENT}; }}
    QPushButton#navBottom, QToolButton#navBottom {{
        background: transparent; border: none; border-radius: 0;
        color: {p.TEXT_TERTIARY}; padding: 7px 12px; font-weight: 500;
    }}
    QPushButton#navBottom:hover, QToolButton#navBottom:hover {{ color: {p.ACCENT}; }}
    QPushButton#navBottom:checked, QToolButton#navBottom:checked {{ color: {p.ACCENT}; font-weight: 700; }}

    QFrame#sidebar {{
        background: {p.BG_CARD};
        border-right: 1px solid {p.BORDER};
        border-radius: 0;
    }}
    QPushButton#navItem {{
        background: transparent; color: {p.TEXT_SECONDARY};
        border: none; border-radius: 6px; text-align: left;
        padding: 10px 12px; font-weight: 600;
    }}
    QPushButton#navItem:hover {{ background: {p.BG_CARD_HOVER}; }}
    QPushButton#navItem:checked {{
        background: {p.BG_ELEVATED}; color: {p.TEXT_PRIMARY};
    }}
    QFrame#segmentBar {{
        background: {p.BG_ELEVATED}; border: 1px solid {p.BORDER}; border-radius: 7px;
    }}
    QPushButton#segmentBtn {{
        background: transparent; border: none; border-radius: 5px;
        color: {p.TEXT_SECONDARY}; padding: 7px 12px; font-weight: 600;
    }}
    QPushButton#segmentBtn:checked {{
        background: {p.BG_CARD}; color: {p.ACCENT}; border: 1px solid {p.BORDER_HOVER};
    }}

    QLineEdit, QComboBox, QSpinBox {{
        background: {p.BG_CARD}; color: {p.TEXT_PRIMARY};
        border: 1px solid {p.BORDER}; border-radius: 6px;
        padding: 8px 28px 8px 10px; min-height: 18px;
    }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{ border-color: {p.ACCENT}; }}
    QComboBox::drop-down {{ border: none; width: 28px; }}
    QComboBox::down-arrow {{
        image: none;
        width: 0; height: 0;
        border-left: 4px solid transparent;
        border-right: 4px solid transparent;
        border-top: 5px solid {p.TEXT_TERTIARY};
        margin-right: 10px;
    }}
    QComboBox QAbstractItemView {{
        background: {p.BG_CARD}; color: {p.TEXT_PRIMARY};
        border: 1px solid {p.BORDER}; border-radius: 6px;
        padding: 4px;
        outline: none;
        selection-background-color: {p.BG_ELEVATED};
        selection-color: {p.TEXT_PRIMARY};
    }}
    QComboBox QAbstractItemView::item {{
        min-height: 30px;
        padding: 6px 12px;
        border-radius: 5px;
    }}
    QComboBox QAbstractItemView::item:hover {{
        background: {p.BG_CARD_HOVER};
    }}
    QComboBox QAbstractItemView::item:selected {{
        background: {p.BG_ELEVATED};
        color: {p.TEXT_PRIMARY};
    }}

    QTableWidget {{
        background: {p.BG_CARD}; color: {p.TEXT_PRIMARY};
        border: 1px solid {p.BORDER}; border-radius: 8px;
        gridline-color: {p.BORDER}; outline: none;
    }}
    QTableWidget::item {{ padding: 8px 10px; border-bottom: 1px solid {p.BORDER}; }}
    QTableWidget::item:selected {{ background: {p.BG_ELEVATED}; color: {p.TEXT_PRIMARY}; }}
    QHeaderView::section {{
        background: {p.BG_CARD}; color: {p.TEXT_TERTIARY};
        border: none; border-bottom: 1px solid {p.BORDER};
        padding: 9px 10px; font-weight: 700;
    }}

    QScrollArea, QAbstractScrollArea {{
        background: transparent; border: none;
    }}
    QScrollArea > QWidget > QWidget {{ background: transparent; }}
    QScrollBar:vertical {{ background: transparent; width: 6px; }}
    QScrollBar::handle:vertical {{
        background: {p.BORDER_HOVER}; border-radius: 3px; min-height: 30px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}

    QCheckBox {{ spacing: 8px; }}
    QCheckBox::indicator {{
        width: 17px; height: 17px; border: 1px solid {p.BORDER_HOVER};
        border-radius: 4px; background: {p.BG_CARD};
    }}
    QCheckBox::indicator:checked {{ background: {p.ACCENT}; border-color: {p.ACCENT}; }}
    QSlider::groove:horizontal {{ background: {p.BORDER}; height: 5px; border-radius: 2px; }}
    QSlider::sub-page:horizontal {{ background: {p.ACCENT}; border-radius: 2px; }}
    QSlider::handle:horizontal {{
        background: {p.ACCENT}; width: 15px; margin: -5px 0; border-radius: 7px;
    }}
    """


def get_stylesheet(theme: str = "light") -> str:
    return generate_qss(theme)
