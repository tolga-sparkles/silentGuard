"""Stylesheet generator for SilentGuard design system.

Generates QSS from color/spacing/font constants — no magic values.
"""
from silentguard.ui.theme.colors import get_palette
from silentguard.ui.theme import spacing as S
from silentguard.ui.theme import fonts as F


def generate_qss(theme: str = "light") -> str:
    p = get_palette(theme)

    return f"""
    /* ===== Base ===== */
    QWidget#root {{ background-color: {p.BG_BASE}; }}
    QScrollArea {{ background-color: {p.BG_BASE}; border: none; }}
    QScrollArea > QWidget > QWidget {{ background-color: {p.BG_BASE}; }}
    QAbstractScrollArea {{ background-color: {p.BG_BASE}; }}
    QLabel {{
        color: {p.TEXT_PRIMARY};
        font-family: {F.FONT_FAMILY};
    }}

    /* ===== Typography ===== */
    QLabel#heroTitle    {{ font-size: {F.SIZE_HERO}px; font-weight: {F.WEIGHT_SEMIBOLD}; color: {p.TEXT_PRIMARY}; }}
    QLabel#heroSubtitle {{ font-size: {F.SIZE_BODY}px; font-weight: {F.WEIGHT_REGULAR}; color: {p.TEXT_SECONDARY}; }}
    QLabel#pageTitle    {{ font-size: {F.SIZE_TITLE}px; font-weight: {F.WEIGHT_SEMIBOLD}; color: {p.TEXT_PRIMARY}; }}
    QLabel#sectionLabel {{ font-size: {F.SIZE_CAPTION}px; font-weight: {F.WEIGHT_SEMIBOLD}; color: {p.TEXT_TERTIARY}; letter-spacing: 1px; }}
    QLabel#cardTitle    {{ font-size: {F.SIZE_CAPTION}px; font-weight: {F.WEIGHT_MEDIUM}; color: {p.TEXT_TERTIARY}; }}
    QLabel#cardValue    {{ font-size: {F.SIZE_TITLE}px; font-weight: {F.WEIGHT_SEMIBOLD}; color: {p.TEXT_PRIMARY}; }}
    QLabel#cardStatus   {{ font-size: {F.SIZE_BODY}px; font-weight: {F.WEIGHT_MEDIUM}; color: {p.TEXT_PRIMARY}; }}
    QLabel#cardHint     {{ font-size: {F.SIZE_CAPTION}px; font-weight: {F.WEIGHT_REGULAR}; color: {p.TEXT_TERTIARY}; }}
    QLabel#detail       {{ font-size: {F.SIZE_BODY}px; font-weight: {F.WEIGHT_REGULAR}; color: {p.TEXT_SECONDARY}; }}
    QLabel#warning      {{ font-size: {F.SIZE_BODY}px; font-weight: {F.WEIGHT_MEDIUM}; color: {p.WARN}; }}
    QLabel#critical     {{ font-size: {F.SIZE_BODY}px; font-weight: {F.WEIGHT_MEDIUM}; color: {p.CRIT}; }}
    QLabel#good         {{ font-size: {F.SIZE_BODY}px; font-weight: {F.WEIGHT_MEDIUM}; color: {p.GOOD}; }}

    /* ===== Severity dots (timeline) ===== */
    QLabel#severityNone    {{ color: {p.TEXT_TERTIARY}; font-size: {F.SIZE_BODY}px; font-weight: {F.WEIGHT_BOLD}; }}
    QLabel#severityWarn    {{ color: {p.WARN}; font-size: {F.SIZE_BODY}px; font-weight: {F.WEIGHT_BOLD}; }}
    QLabel#severityCrit    {{ color: {p.CRIT}; font-size: {F.SIZE_BODY}px; font-weight: {F.WEIGHT_BOLD}; }}

    /* ===== Recommendation Card ===== */
    QFrame#recCard {{
        background-color: {p.BG_CARD};
        border-radius: {S.CARD_RADIUS}px;
    }}
    QFrame#recCard:hover {{ background-color: {p.BG_CARD_HOVER}; }}

    /* ===== Section Header ===== */
    QLabel#sectionHeader {{
        font-size: {F.SIZE_TITLE}px;
        font-weight: {F.WEIGHT_SEMIBOLD};
        color: {p.TEXT_PRIMARY};
    }}

    /* ===== Hero Card ===== */
    QFrame#heroCard {{
        background-color: {p.BG_CARD};
        border-radius: {S.HERO_RADIUS}px;
    }}
    QFrame#heroCardGood     {{ border: 2px solid {p.GOOD}; }}
    QFrame#heroCardWarn     {{ border: 2px solid {p.WARN}; }}
    QFrame#heroCardCritical {{ border: 2px solid {p.CRIT}; }}
    QFrame#heroCardIdle     {{ border: 2px solid {p.BORDER}; }}

    /* ===== Card ===== */
    QFrame#card {{
        background-color: {p.BG_CARD};
        border-radius: {S.CARD_RADIUS}px;
    }}
    QFrame#card:hover {{ background-color: {p.BG_CARD_HOVER}; }}

    /* ===== Metric Card (diagnostic) ===== */
    QFrame#metricCard {{
        background-color: {p.BG_CARD};
        border-radius: {S.METRIC_RADIUS}px;
    }}
    QFrame#metricCardOk   {{ border-left: 3px solid {p.GOOD}; }}
    QFrame#metricCardWarn {{ border-left: 3px solid {p.WARN}; }}
    QFrame#metricCardCrit {{ border-left: 3px solid {p.CRIT}; }}

    /* ===== Buttons ===== */
    QPushButton {{
        background-color: {p.BG_ELEVATED};
        color: {p.TEXT_PRIMARY};
        border: none;
        border-radius: {S.BTN_RADIUS}px;
        padding: {S.BTN_PADDING_V}px {S.BTN_PADDING_H}px;
        font-size: {F.SIZE_CAPTION}px;
        font-weight: {F.WEIGHT_MEDIUM};
    }}
    QPushButton:hover {{ background-color: {p.BORDER_HOVER}; }}
    QPushButton:pressed {{ background-color: {p.TEXT_TERTIARY}; }}
    QPushButton#primaryBtn {{
        background-color: {p.ACCENT};
        color: #ffffff;
        font-weight: {F.WEIGHT_SEMIBOLD};
        border-radius: {S.BTN_RADIUS}px;
        padding: {S.BTN_PADDING_V}px {S.BTN_PADDING_H + 4}px;
    }}
    QPushButton#primaryBtn:hover {{ background-color: {p.ACCENT_HOVER}; }}
    QPushButton#ghostBtn {{
        background-color: transparent;
        color: {p.TEXT_TERTIARY};
        border: 1px solid {p.BORDER};
    }}
    QPushButton#ghostBtn:hover {{ background-color: {p.BG_CARD}; color: {p.TEXT_PRIMARY}; }}

    /* ===== Sidebar ===== */
    QFrame#sidebar {{ background-color: {p.BG_CARD}; border-radius: {S.CARD_RADIUS}px; }}
    QPushButton#navItem {{
        background-color: transparent;
        color: {p.TEXT_TERTIARY};
        border: none;
        border-radius: {S.SM}px;
        padding: {S.SIDEBAR_ITEM_PADDING}px {S.LG}px;
        font-size: {F.SIZE_CAPTION}px;
        font-weight: {F.WEIGHT_MEDIUM};
        text-align: left;
    }}
    QPushButton#navItem:hover {{ background-color: {p.BG_ELEVATED}; color: {p.TEXT_SECONDARY}; }}
    QPushButton#navItem:checked {{
        background-color: {p.ACCENT};
        color: #ffffff;
        font-weight: {F.WEIGHT_SEMIBOLD};
    }}

    /* ===== Tabs ===== */
    QTabWidget::pane {{ border: none; background: transparent; }}
    QTabBar::tab {{
        background: transparent;
        color: {p.TEXT_TERTIARY};
        padding: {S.SM}px {S.LG}px;
        margin: 0 {S.XS}px;
        border: none;
        border-bottom: 2px solid transparent;
        font-size: {F.SIZE_CAPTION}px;
        font-weight: {F.WEIGHT_MEDIUM};
    }}
    QTabBar::tab:selected {{ color: {p.ACCENT}; border-bottom: 2px solid {p.ACCENT}; }}
    QTabBar::tab:hover:!selected {{ color: {p.TEXT_SECONDARY}; }}

    /* ===== Table ===== */
    QTableWidget {{
        background-color: {p.BG_CARD};
        color: {p.TEXT_PRIMARY};
        border: none;
        border-radius: {S.CARD_RADIUS}px;
        gridline-color: {p.BORDER};
        font-size: {F.SIZE_CAPTION}px;
    }}
    QTableWidget::item {{ padding: {S.SM}px {S.MD}px; border-bottom: 1px solid {p.BORDER}; }}
    QTableWidget::item:selected {{ background-color: {p.BG_ELEVATED}; }}
    QHeaderView::section {{
        background-color: transparent;
        color: {p.TEXT_TERTIARY};
        border: none;
        border-bottom: 2px solid {p.BORDER};
        padding: {S.SM}px {S.MD}px;
        font-size: {F.SIZE_CAPTION}px;
        font-weight: {F.WEIGHT_SEMIBOLD};
    }}

    /* ===== Text Edit ===== */
    QTextEdit {{
        background-color: {p.BG_CARD};
        color: {p.TEXT_SECONDARY};
        border: 1px solid {p.BORDER};
        border-radius: {S.CARD_RADIUS}px;
        padding: {S.LG}px;
        font-family: {F.FONT_FAMILY_MONO};
        font-size: {F.SIZE_CAPTION}px;
    }}

    /* ===== Scrollbar ===== */
    QScrollBar:vertical {{ background: transparent; width: 6px; }}
    QScrollBar::handle:vertical {{
        background: {p.BORDER};
        border-radius: 3px;
        min-height: 30px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar:horizontal {{ background: transparent; height: 6px; }}
    QScrollBar::handle:horizontal {{
        background: {p.BORDER};
        border-radius: 3px;
        min-width: 30px;
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}

    /* ===== StackedWidget transitions ===== */
    QStackedWidget {{ background: transparent; }}

    /* ===== Checkbox ===== */
    QCheckBox {{
        color: {p.TEXT_PRIMARY};
        font-size: {F.SIZE_BODY}px;
        spacing: {S.SM}px;
    }}
    QCheckBox::indicator {{
        width: 18px;
        height: 18px;
        border: 2px solid {p.BORDER};
        border-radius: 4px;
        background: {p.BG_ELEVATED};
    }}
    QCheckBox::indicator:hover {{ border-color: {p.ACCENT}; }}
    QCheckBox::indicator:checked {{
        background: {p.ACCENT};
        border-color: {p.ACCENT};
    }}

    /* ===== ComboBox ===== */
    QComboBox {{
        background-color: {p.BG_ELEVATED};
        color: {p.TEXT_PRIMARY};
        border: 1px solid {p.BORDER};
        border-radius: {S.SM}px;
        padding: {S.SM}px {S.MD}px;
        font-size: {F.SIZE_CAPTION}px;
        min-width: 120px;
    }}
    QComboBox:hover {{ border-color: {p.ACCENT}; }}
    QComboBox::drop-down {{
        border: none;
        width: 24px;
    }}
    QComboBox::down-arrow {{
        width: 10px;
        height: 10px;
        background: transparent;
    }}
    QComboBox QAbstractItemView {{
        background-color: {p.BG_CARD};
        color: {p.TEXT_PRIMARY};
        border: 1px solid {p.BORDER};
        border-radius: {S.SM}px;
        selection-background-color: {p.ACCENT};
        selection-color: #ffffff;
        padding: {S.SM}px;
    }}

    /* ===== Slider ===== */
    QSlider::groove:horizontal {{
        background: {p.BG_ELEVATED};
        height: 6px;
        border-radius: 3px;
    }}
    QSlider::sub-page:horizontal {{
        background: {p.ACCENT};
        border-radius: 3px;
    }}
    QSlider::handle:horizontal {{
        background: {p.ACCENT};
        width: 16px;
        height: 16px;
        margin: -5px 0;
        border-radius: 8px;
    }}
    QSlider::handle:horizontal:hover {{ background: {p.ACCENT_HOVER}; }}

    /* ===== SpinBox ===== */
    QSpinBox {{
        background-color: {p.BG_ELEVATED};
        color: {p.TEXT_PRIMARY};
        border: 1px solid {p.BORDER};
        border-radius: {S.SM}px;
        padding: {S.SM}px {S.MD}px;
        font-size: {F.SIZE_CAPTION}px;
        min-width: 80px;
    }}
    QSpinBox:hover {{ border-color: {p.ACCENT}; }}
    QSpinBox::up-button, QSpinBox::down-button {{
        background: transparent;
        border: none;
        width: 20px;
    }}
    QSpinBox::up-button:hover, QSpinBox::down-button:hover {{
        background: {p.BG_CARD_HOVER};
    }}

    /* ===== LineEdit (search) ===== */
    QLineEdit {{
        background-color: {p.BG_ELEVATED};
        color: {p.TEXT_PRIMARY};
        border: 1px solid {p.BORDER};
        border-radius: {S.SM}px;
        padding: {S.SM}px {S.MD}px;
        font-size: {F.SIZE_CAPTION}px;
    }}
    QLineEdit:focus {{ border-color: {p.ACCENT}; }}
    QLineEdit::placeholder {{ color: {p.TEXT_TERTIARY}; }}
    """


def get_stylesheet(theme: str = "light") -> str:
    return generate_qss(theme)
