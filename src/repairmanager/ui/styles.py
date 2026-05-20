"""
UI styling for RepairManager with macOS-inspired design.
"""

# Color palette - professional, clean design
COLORS = {
    "primary": "#0071E3",
    "secondary": "#555555",
    "accent": "#34C759",
    "success": "#34C759",
    "warning": "#FF9500",
    "error": "#FF3B30",
    "background": "#FFFFFF",
    "background_dark": "#F5F5F7",
    "border": "#D2D2D7",
    "text_primary": "#000000",
    "text_secondary": "#555555",
    "text_tertiary": "#999999",
}

COLORS_DARK = {
    "primary": "#0A84FF",
    "secondary": "#EBEBF0",
    "accent": "#34C759",
    "success": "#34C759",
    "warning": "#FF9500",
    "error": "#FF453A",
    "background": "#1C1C1E",
    "background_dark": "#2C2C2E",
    "border": "#424245",
    "text_primary": "#FFFFFF",
    "text_secondary": "#EBEBF0",
    "text_tertiary": "#8E8E93",
}


STYLESHEET = """
    QMainWindow {{
        background-color: {background};
        color: {text_primary};
    }}

    QWidget {{
        color: {text_primary};
    }}

    /* Sidebar */
    #sidebar {{
        background-color: {background_dark};
        border-right: 1px solid {border};
    }}

    #sidebarButton {{
        background-color: transparent;
        color: {text_primary};
        border: none;
        padding: 8px 16px;
        text-align: left;
        font-size: 14px;
        font-weight: 500;
        margin: 2px 8px;
        border-radius: 6px;
    }}

    #sidebarButton:hover {{
        background-color: {border};
    }}

    #sidebarButton:pressed {{
        background-color: {primary};
        color: white;
    }}

    /* Table */
    QTableWidget {{
        background-color: {background};
        alternate-background-color: {background_dark};
        gridline-color: {border};
        border: none;
    }}

    QTableWidget::item {{
        padding: 6px;
        border: none;
    }}

    QTableWidget::item:selected {{
        background-color: {primary};
        color: white;
    }}

    QHeaderView::section {{
        background-color: {background_dark};
        color: {text_primary};
        padding: 6px;
        border: none;
        border-right: 1px solid {border};
        font-weight: 600;
        font-size: 12px;
    }}

    /* Buttons */
    QPushButton {{
        background-color: {primary};
        color: white;
        border: none;
        border-radius: 6px;
        padding: 8px 16px;
        font-weight: 500;
        font-size: 13px;
    }}

    QPushButton:hover {{
        background-color: #0056B3;
    }}

    QPushButton:pressed {{
        background-color: #004085;
    }}

    QPushButton#secondaryButton {{
        background-color: {background_dark};
        color: {text_primary};
        border: 1px solid {border};
    }}

    QPushButton#secondaryButton:hover {{
        background-color: {border};
    }}

    QPushButton#dangerButton {{
        background-color: {error};
    }}

    QPushButton#dangerButton:hover {{
        background-color: #E63C2E;
    }}

    /* Input fields */
    QLineEdit, QTextEdit, QComboBox {{
        background-color: {background};
        color: {text_primary};
        border: 1px solid {border};
        border-radius: 6px;
        padding: 8px;
        font-size: 13px;
    }}

    QLineEdit:focus, QTextEdit:focus, QComboBox:focus {{
        border: 2px solid {primary};
    }}

    QComboBox::drop-down {{
        border: none;
    }}

    /* Labels */
    QLabel {{
        color: {text_primary};
        font-size: 13px;
    }}

    QLabel#headingLabel {{
        font-weight: 700;
        font-size: 16px;
    }}

    QLabel#secondaryLabel {{
        color: {text_secondary};
        font-size: 12px;
    }}

    /* Tabs */
    QTabWidget::pane {{
        border: 1px solid {border};
    }}

    QTabBar::tab {{
        background-color: {background_dark};
        color: {text_secondary};
        padding: 8px 16px;
        border-bottom: 2px solid transparent;
        font-weight: 500;
    }}

    QTabBar::tab:selected {{
        background-color: {background};
        color: {text_primary};
        border-bottom: 2px solid {primary};
    }}

    /* Dialogs */
    QDialog {{
        background-color: {background};
    }}

    /* Scrollbars */
    QScrollBar:vertical {{
        background-color: transparent;
        width: 12px;
    }}

    QScrollBar::handle:vertical {{
        background-color: {border};
        border-radius: 6px;
        min-height: 20px;
    }}

    QScrollBar::handle:vertical:hover {{
        background-color: {text_tertiary};
    }}

    /* Traffic light buttons (macOS style) */
    #trafficRedButton {{
        background-color: #FF5F56;
        border-radius: 50%;
    }}

    #trafficYellowButton {{
        background-color: #FFBD2E;
        border-radius: 50%;
    }}

    #trafficGreenButton {{
        background-color: #27C93F;
        border-radius: 50%;
    }}
"""


def get_stylesheet(dark_mode: bool = False) -> str:
    """Get stylesheet with appropriate color palette."""
    colors = COLORS_DARK if dark_mode else COLORS
    return STYLESHEET.format(**colors)


def get_font_families() -> dict:
    """Return optimal font families for each platform."""
    return {
        "primary": "SF Pro Display",  # macOS
        "monospace": "SF Mono",
        "fallback": "Segoe UI"
    }
