"""配色とスタイルシート（暗いグレーの筐体＋コーラルとティールの2色）。"""
import os
import sys

from PySide6.QtGui import QColor, QFont

BODY = "#201d1b"
PANEL = "#2a2624"
PANEL_BORDER = "#3a3532"
BTN_BORDER = "#4a4440"
TEXT = "#ede6da"
LABEL = "#ede6da"
MUTED = "#8f877d"
FAINT = "#4a4440"
CORAL = "#ef7a5f"
TEAL = "#4fa8a0"
INK = "#201d1b"
TRACK = "#3a3532"
# 旧名との互換
AMBER = CORAL
AMBER_DIM = MUTED
LED_RED = TEAL

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets").replace("\\", "/")
if sys.platform == "win32":
    FONT = '"Yu Gothic UI", "Meiryo UI", "Segoe UI", sans-serif'
    MONO_FAMILY = "Consolas"
elif sys.platform == "darwin":
    FONT = '"Hiragino Sans", sans-serif'
    MONO_FAMILY = "Menlo"
else:
    FONT = '"Noto Sans CJK JP", sans-serif'
    MONO_FAMILY = "DejaVu Sans Mono"
MONO = f'"{MONO_FAMILY}", monospace'


def mono_font(pt, bold=True):
    f = QFont(MONO_FAMILY)
    f.setStyleHint(QFont.Monospace)
    f.setPointSizeF(pt)
    f.setBold(bold)
    return f


QSS = f"""
* {{ font-family: {FONT}; color: {TEXT}; font-size: 10pt; }}
QDialog {{ background: {BODY}; }}
QToolTip {{ background: {PANEL}; color: {TEXT}; border: 1px solid {BTN_BORDER}; padding: 5px; }}

#panel {{ background: {PANEL}; border: 1px solid {PANEL_BORDER}; border-radius: 16px; }}
#panelTitle {{ color: {TEXT}; font-size: 9.5pt; font-weight: 800; }}
#fieldLabel {{ color: {MUTED}; font-size: 8.5pt; }}
#help {{ color: {MUTED}; font-size: 8.5pt; }}
#status {{ color: {TEAL}; font-weight: 800; }}
#warn {{ color: {CORAL}; font-size: 9pt; }}

QPushButton {{ background: #2f2b28; border: 1px solid {BTN_BORDER}; border-radius: 12px;
               color: {TEXT}; font-weight: 800; padding: 8px 12px; }}
QPushButton:hover {{ background: #38332f; border-color: #6a625b; }}
QPushButton:pressed {{ background: #24211f; }}
QPushButton:checked {{ background: {TEAL}; border-color: {TEAL}; color: {INK}; }}
QPushButton:focus {{ outline: none; }}
#preset {{ padding: 0 4px; font-size: 9.5pt; }}
#accent {{ background: {CORAL}; border-color: {CORAL}; color: {INK}; }}
#accent:hover {{ background: #f48d75; }}

QComboBox {{ background: {BODY}; border: 1px solid {BTN_BORDER}; border-radius: 10px;
             padding: 6px 28px 6px 10px; color: {TEXT}; font-weight: 800; min-height: 18px; }}
QComboBox:hover {{ border-color: #6a625b; }}
QComboBox:disabled {{ color: {FAINT}; border-color: {PANEL_BORDER}; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox::down-arrow {{ image: url({ASSETS}/chevron.svg); width: 12px; height: 12px; }}
QComboBox QAbstractItemView {{ background: {BODY}; border: 1px solid {BTN_BORDER}; color: {TEXT};
    selection-background-color: {TEAL}; selection-color: {INK}; outline: 0; }}
#deviceCombo {{ font-weight: 400; }}
QLabel:disabled {{ color: {FAINT}; }}
QPushButton:disabled {{ color: {FAINT}; border-color: {PANEL_BORDER}; background: {PANEL}; }}
#more {{ padding: 0; font-size: 13pt; font-weight: 900; border-radius: 8px; }}
#addPreset {{ background: transparent; border: 1px dashed {BTN_BORDER}; color: {MUTED}; font-size: 14pt; }}
#addPreset:hover {{ color: {TEXT}; border-color: #6a625b; }}
QScrollArea, #presetHolder {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {BTN_BORDER}; border-radius: 4px; min-height: 24px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
QMenu {{ background: {PANEL}; border: 1px solid {BTN_BORDER}; padding: 4px; }}
QMenu::item {{ padding: 6px 18px; border-radius: 6px; }}
QMenu::item:selected {{ background: {TEAL}; color: {INK}; }}
QLineEdit {{ background: {BODY}; border: 1px solid {BTN_BORDER}; border-radius: 8px; padding: 6px 8px; color: {TEXT}; }}
QMessageBox, QInputDialog {{ background: {BODY}; }}
"""
