
"""Centralized visual theme for MovieMatch."""

from PyQt6.QtGui import QFont, QColor, QPalette
from PyQt6.QtWidgets import QApplication


# ==================================================
# DESIGN TOKENS
# ==================================================

# Backgrounds and surfaces
BACKGROUND = "#101012"
SURFACE = "#1B1B20"
SURFACE_ALT = "#29292F"
BORDER = "#48484E"

# Brand colors
PRIMARY = "#F97316"
PRIMARY_HOVER = "#FB923C"
PRIMARY_PRESSED = "#EA580C"

# Interaction colors
FOCUS = "#FFB547"
DANGER = "#DC3526"
DANGER_TEXT = "#FF7468"

# Typography colors
TEXT = "#F2F0EA"
TEXT_MUTED = "#A6A6AE"
TEXT_DISABLED = "#777780"

# Disabled surfaces
DISABLED_BACKGROUND = "#202024"

# Corner radii
CONTROL_RADIUS = 2
PANEL_RADIUS = 4
SCROLLBAR_RADIUS = 0

# Typography
FONT_FAMILY = "Graphik Bold"
FONT_BODY = 14
FONT_HEADING = 28
FONT_SECTION = 20
FONT_METADATA = 12


# ==================================================
# APPLICATION STYLESHEET
# ==================================================

STYLESHEET = f"""

/* ==================================================
   BASE APPLICATION
   ================================================== */

QWidget {{
    color: {TEXT};
    font-family: "{FONT_FAMILY}";
    font-size: {FONT_BODY}px;
}}

QWidget[page="true"],
QMainWindow,
QDialog,
QMessageBox {{
    background-color: {BACKGROUND};
}}

QLabel {{
    background-color: transparent;
}}


/* ==================================================
   TYPOGRAPHY
   ================================================== */

QLabel[role="heading"] {{
    font-size: {FONT_HEADING}px;
    font-weight: 600;
}}

QLabel[role="section"] {{
    font-size: {FONT_SECTION}px;
    font-weight: 600;
}}

QLabel[role="muted"] {{
    color: {TEXT_MUTED};
}}

QLabel[role="metadata"] {{
    color: {TEXT_MUTED};
    font-size: {FONT_METADATA}px;
}}

QLabel[role="error"] {{
    color: {DANGER_TEXT};
}}


/* ==================================================
   PANELS
   ================================================== */

QWidget[role="panel"],
QFrame[role="panel"] {{
    background-color: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: {PANEL_RADIUS}px;
}}

QFrame[role="divider"] {{
    background-color: {BORDER};
    border: none;
    min-height: 1px;
    max-height: 1px;
}}


/* ==================================================
   BUTTONS — DEFAULT / SECONDARY
   ================================================== */

QPushButton {{
    background-color: {SURFACE_ALT};
    color: {TEXT};
    border: 2px solid {BORDER};
    border-radius: {CONTROL_RADIUS}px;
    padding: 8px 12px;
    min-height: 20px;
    font-weight: 500;
}}

QPushButton:hover {{
    background-color: {BORDER};
}}

QPushButton:pressed {{
    background-color: {SURFACE};
}}

QPushButton:checked {{
    background-color: {SURFACE_ALT};
    color: {FOCUS};
    border-color: {PRIMARY};
}}


/* ==================================================
   BUTTONS — PRIMARY
   ================================================== */

QPushButton[role="primary"] {{
    background-color: {PRIMARY};
    color: {BACKGROUND};
    border-color: {PRIMARY};
    font-weight: 600;
}}

QPushButton[role="primary"]:hover {{
    background-color: {PRIMARY_HOVER};
    border-color: {PRIMARY_HOVER};
}}

QPushButton[role="primary"]:pressed {{
    background-color: {PRIMARY_PRESSED};
    border-color: {PRIMARY_PRESSED};
}}


/* ==================================================
   BUTTONS — DESTRUCTIVE
   ================================================== */

QPushButton[role="danger"] {{
    background-color: {SURFACE};
    color: {DANGER_TEXT};
    border-color: {DANGER};
}}

QPushButton[role="danger"]:hover {{
    background-color: #382020;
}}

QPushButton[role="danger"]:pressed {{
    background-color: #482020;
}}


/* ==================================================
   BUTTONS — FOCUS AND DISABLED STATES
   ================================================== */

QPushButton:focus,
QPushButton[role="primary"]:focus,
QPushButton[role="danger"]:focus {{
    border: 2px solid {FOCUS};
}}

QPushButton:disabled,
QPushButton[role="primary"]:disabled,
QPushButton[role="danger"]:disabled {{
    background-color: {DISABLED_BACKGROUND};
    color: {TEXT_DISABLED};
    border-color: {SURFACE_ALT};
}}


/* ==================================================
   TEXT INPUTS
   ================================================== */

QLineEdit,
QTextEdit,
QPlainTextEdit {{
    background-color: {SURFACE_ALT};
    color: {TEXT};
    border: 2px solid {BORDER};
    border-radius: {CONTROL_RADIUS}px;
    padding: 8px 12px;
    selection-background-color: {PRIMARY};
    selection-color: {BACKGROUND};
}}

QLineEdit {{
    min-height: 20px;
}}

QLineEdit:focus,
QTextEdit:focus,
QPlainTextEdit:focus {{
    border-color: {FOCUS};
}}

QLineEdit:disabled,
QTextEdit:disabled,
QPlainTextEdit:disabled {{
    color: {TEXT_DISABLED};
    background-color: {SURFACE};
    border-color: {SURFACE_ALT};
}}


/* ==================================================
   COMBO BOXES
   ================================================== */

QComboBox {{
    background-color: {SURFACE_ALT};
    color: {TEXT};
    border: 2px solid {BORDER};
    border-radius: {CONTROL_RADIUS}px;
    padding: 8px 12px;
    min-height: 20px;
}}

QComboBox:hover {{
    border-color: {TEXT_MUTED};
}}

QComboBox:focus {{
    border-color: {FOCUS};
}}

QComboBox:disabled {{
    background-color: {DISABLED_BACKGROUND};
    color: {TEXT_DISABLED};
    border-color: {SURFACE_ALT};
}}

QComboBox QAbstractItemView {{
    background-color: {SURFACE};
    color: {TEXT};
    selection-background-color: {PRIMARY};
    selection-color: {BACKGROUND};
    border: 1px solid {BORDER};
    outline: none;
}}


/* ==================================================
   SCROLL AREAS
   ================================================== */

QScrollArea {{
    background-color: transparent;
    border: none;
}}


/* ==================================================
   VERTICAL SCROLLBARS
   ================================================== */

QScrollBar:vertical {{
    background-color: {BACKGROUND};
    width: 10px;
    margin: 0;
}}

QScrollBar::handle:vertical {{
    background-color: {BORDER};
    border-radius: {SCROLLBAR_RADIUS}px;
    min-height: 30px;
}}

QScrollBar::handle:vertical:hover {{
    background-color: {TEXT_MUTED};
}}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {{
    height: 0;
}}

QScrollBar::add-page:vertical,
QScrollBar::sub-page:vertical {{
    background: transparent;
}}


/* ==================================================
   HORIZONTAL SCROLLBARS
   ================================================== */

QScrollBar:horizontal {{
    background-color: {BACKGROUND};
    height: 10px;
    margin: 0;
}}

QScrollBar::handle:horizontal {{
    background-color: {BORDER};
    border-radius: {SCROLLBAR_RADIUS}px;
    min-width: 30px;
}}

QScrollBar::handle:horizontal:hover {{
    background-color: {TEXT_MUTED};
}}

QScrollBar::add-line:horizontal,
QScrollBar::sub-line:horizontal {{
    width: 0;
}}

QScrollBar::add-page:horizontal,
QScrollBar::sub-page:horizontal {{
    background: transparent;
}}


/* ==================================================
   PROGRESS INDICATORS
   ================================================== */

QProgressBar {{
    background-color: {SURFACE_ALT};
    border: 1px solid {BORDER};
    border-radius: {CONTROL_RADIUS}px;
    text-align: center;
    color: {TEXT};
}}

QProgressBar::chunk {{
    background-color: {PRIMARY};
    border-radius: {CONTROL_RADIUS}px;
}}


/* ==================================================
   TOOLTIPS
   ================================================== */

QToolTip {{
    background-color: {SURFACE};
    color: {TEXT};
    border: 1px solid {BORDER};
    padding: 6px;
}}


/* ==================================================
   AUTHENTICATION
   ================================================== */

QFrame#authBrandPanel {{
    background-color: #1B1715;
    border: none;
    border-right: 1px solid {BORDER};
}}

QLabel#authBrandName {{
    font-size: 36px;
    font-weight: 700;
}}

QLabel#authHeadline {{
    font-size: 32px;
    font-weight: 600;
    color: {TEXT};
}}

QFrame#authAccent {{
    background-color: {PRIMARY};
    border: none;
}}

QLabel#authTitle {{
    font-size: 30px;
    font-weight: 600;
}}

QLabel#authFieldLabel {{
    font-size: 14px;
    font-weight: 500;
}}

/* Movie cards */

QWidget#movieCard {{
    background-color: {SURFACE};
    border: 2px solid {BORDER};
    border-radius: {PANEL_RADIUS}px;
}}

QWidget#movieCard:hover {{
    background-color: {SURFACE_ALT};
    border: 2px solid {TEXT_MUTED};
}}

QWidget#movieCard:focus {{
    border: 2px solid {FOCUS};
}}

QLabel#movieCardTitle {{
    font-size: 19px;
    font-weight: 600;
    color: {TEXT};
}}

QLabel#movieCardMetadata {{
    font-size: 13px;
    color: {TEXT_MUTED};
}}

QLabel#movieCardRating {{
    font-size: 15px;
    font-weight: 600;
    color: {FOCUS};
}}

QLabel#movieCardPoster {{
    background-color: {BACKGROUND};
    border: none;
}}

QLabel#movieCardArrow {{
    font-size: 26px;
    color: {TEXT_MUTED};
}}

/* Catalog */

QFrame#catalogHeader {{
    background-color: {SURFACE};
    border: none;
    border-bottom: 1px solid {BORDER};
}}

QLabel#catalogBrand {{
    font-size: 25px;
    font-weight: 700;
}}

QLabel#catalogHeading {{
    font-size: 28px;
    font-weight: 600;
}}

/* Movie details */

QLabel#detailTitle {{
    font-size: 34px;
    font-weight: 700;
    color: {TEXT};
}}

QLabel#detailInfo {{
    font-size: 16px;
    font-weight: 600;
    color: {FOCUS};
}}

QLabel#detailSynopsis {{
    font-size: 15px;
    color: {TEXT};
}}

QLabel#detailPoster {{
    background-color: {SURFACE};
    border: 1px solid {BORDER};
}}

QFrame#detailActions {{
    background-color: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: {PANEL_RADIUS}px;
}}

/* Recommendations */

QLabel#recommendationEyebrow {{
    color: {PRIMARY};
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 2px;
}}

QLabel#recommendationHeading {{
    font-size: 32px;
    font-weight: 700;
    color: {TEXT};
}}

QFrame#recommendationBanner {{
    background-color: {SURFACE};
    border: 1px solid {BORDER};
    border-left: 3px solid {PRIMARY};
    border-radius: {PANEL_RADIUS}px;
}}

QLabel#recommendationMode {{
    font-size: 18px;
    font-weight: 600;
    color: {TEXT};
}}

QLabel#recommendationIcon {{
    font-size: 28px;
    color: {FOCUS};
}}

/* Onboarding */

QLabel#onboardingHeading {{
    font-size: 32px;
    font-weight: 700;
    color: {TEXT};
}}

QLabel#onboardingStep {{
    font-size: 12px;
    font-weight: 600;
    color: {TEXT_MUTED};
}}

QLabel#onboardingEyebrow {{
    font-size: 12px;
    font-weight: 700;
    color: {PRIMARY};
}}

QLabel#onboardingProgress {{
    font-size: 20px;
    font-weight: 600;
    color: {FOCUS};
}}

QFrame#stepActive {{
    background-color: {PRIMARY};
    border: none;
}}

QFrame#stepInactive {{
    background-color: {BORDER};
    border: none;
}}

QCheckBox#genreTile {{
    background-color: {SURFACE};
    color: {TEXT};
    border: 2px solid {BORDER};
    border-radius: {CONTROL_RADIUS}px;
    padding: 14px;
    spacing: 10px;
    font-size: 15px;
    font-weight: 500;
}}

QCheckBox#genreTile:hover {{
    background-color: {SURFACE_ALT};
    border-color: {TEXT_MUTED};
}}

QCheckBox#genreTile:focus {{
    border: 2px solid {FOCUS};
    background-color: {SURFACE_ALT};
}}

QCheckBox#genreTile:checked:focus {{
    border: 2px solid {FOCUS};
    background-color: #38251B;
}}

QCheckBox#genreTile::indicator {{
    width: 18px;
    height: 18px;
}}

QFrame#onboardingRatingPanel {{
    background-color: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: {PANEL_RADIUS}px;
}}

/* Account and Watchlist */

QLabel#accountHeading {{
    font-size: 32px;
    font-weight: 700;
    color: {TEXT};
}}

QLabel#accountEyebrow {{
    font-size: 12px;
    font-weight: 700;
    color: {PRIMARY};
}}

QLabel#accountUsername {{
    font-size: 18px;
    font-weight: 600;
    color: {TEXT};
}}

QLabel#accountDangerHeading {{
    font-size: 18px;
    font-weight: 600;
    color: {DANGER_TEXT};
}}

QFrame#accountPanel {{
    background-color: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: {PANEL_RADIUS}px;
}}

QFrame#accountDangerPanel {{
    background-color: {SURFACE};
    border: 1px solid {BORDER};
    border-left: 3px solid {DANGER};
    border-radius: {PANEL_RADIUS}px;
}}


/* Poster-oriented movie cards */

QLabel#posterCardTitle {{
    font-size: 15px;
    font-weight: 600;
    color: {TEXT};
}}

QLabel#posterCardMetadata {{
    font-size: 12px;
    color: {TEXT_MUTED};
}}

QLabel#posterCardRating {{
    font-size: 14px;
    font-weight: 600;
    color: {FOCUS};
}}

/* Personal dashboard */

QLabel#dashboardWelcome {{
    font-size: 16px;
    color: {TEXT_MUTED};
}}

QLabel#dashboardStat {{
    font-size: 30px;
    font-weight: 700;
    color: {TEXT};
}}

QLabel#dashboardAvatar {{
    background-color: {SURFACE_ALT};
    color: {PRIMARY};
    font-size: 30px;
    font-weight: 700;
    border: 1px solid {BORDER};
    border-radius: {PANEL_RADIUS}px;
}}

QFrame#dashboardStatPanel {{
    background-color: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: {PANEL_RADIUS}px;
}}

"""

# ==================================================
# THEME INITIALIZATION
# ==================================================

def apply_theme(app: QApplication) -> None:
    """Apply the MovieMatch visual identity globally."""

    app.setStyle("Fusion")
    app.setFont(QFont(FONT_FAMILY, 10))

    palette = QPalette()
    role = QPalette.ColorRole

    # Backgrounds
    palette.setColor(role.Window, QColor(BACKGROUND))
    palette.setColor(role.Base, QColor(SURFACE_ALT))
    palette.setColor(role.AlternateBase, QColor(SURFACE))

    # Typography
    palette.setColor(role.WindowText, QColor(TEXT))
    palette.setColor(role.Text, QColor(TEXT))
    palette.setColor(role.PlaceholderText, QColor(TEXT_MUTED))

    # Buttons
    palette.setColor(role.Button, QColor(SURFACE_ALT))
    palette.setColor(role.ButtonText, QColor(TEXT))

    # Selection
    palette.setColor(role.Highlight, QColor(PRIMARY))
    palette.setColor(role.HighlightedText, QColor(BACKGROUND))

    # Tooltips
    palette.setColor(role.ToolTipBase, QColor(SURFACE))
    palette.setColor(role.ToolTipText, QColor(TEXT))

    # Links
    palette.setColor(role.Link, QColor(PRIMARY))
    palette.setColor(role.LinkVisited, QColor(PRIMARY_HOVER))

    # Disabled elements
    disabled = QPalette.ColorGroup.Disabled

    palette.setColor(
        disabled,
        role.Text,
        QColor(TEXT_DISABLED),
    )

    palette.setColor(
        disabled,
        role.ButtonText,
        QColor(TEXT_DISABLED),
    )

    palette.setColor(
        disabled,
        role.WindowText,
        QColor(TEXT_DISABLED),
    )

    app.setPalette(palette)
    app.setStyleSheet(STYLESHEET)
