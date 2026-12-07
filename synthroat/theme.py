"""配色とスタイルシート（黒い筐体＋木目のサイドパネル＋アンバー表示）。"""
import os
import sys

from PySide6.QtGui import QColor, QFont

BODY = "#1a1714"
PANEL_TOP = "#24201c"
PANEL_BOTTOM = "#1c1916"
PANEL_BORDER = "#3a342d"
TEXT = "#e3dac8"
LABEL = "#a69a84"
MUTED = "#8c816e"
FAINT = "#6b6253"
AMBER = "#ffb000"
AMBER_DIM = "#c78a00"
LED_RED = "#ff3b1f"
WOOD = ("#5a3a22", "#7a4f2e", "#4b2f1a")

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
QToolTip {{ background: #0f0d0b; color: {TEXT}; border: 1px solid {PANEL_BORDER}; padding: 5px; }}

#panel {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {PANEL_TOP}, stop:1 {PANEL_BOTTOM});
          border: 1px solid {PANEL_BORDER}; border-radius: 3px; }}
#panelTitle {{ color: {LABEL}; font-size: 9pt; font-weight: 700; }}
#fieldLabel {{ color: {MUTED}; font-size: 8.5pt; }}
#help {{ color: {MUTED}; font-size: 8.5pt; }}
#status {{ color: {AMBER}; font-family: {MONO}; font-weight: 700; }}
#warn {{ color: {AMBER}; font-size: 9pt; }}

QPushButton {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3b3631, stop:1 #2a2622);
               border: 1px solid #0e0c0a; border-bottom: 2px solid #000; border-radius: 2px;
               color: #e3dac8; font-weight: 700; padding: 8px 12px; }}
QPushButton:hover {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #48423b, stop:1 #322d28); }}
QPushButton:pressed {{ background: #221f1b; border-bottom: 1px solid #000; padding-top: 9px; }}
QPushButton:checked {{ color: {AMBER}; background: #1a1714; border: 1px solid {AMBER}; }}
QPushButton:focus {{ outline: none; }}
#preset {{ min-height: 30px; }}

QComboBox {{ background: #0f0d0b; border: 1px solid {PANEL_BORDER}; border-radius: 2px;
             padding: 6px 28px 6px 10px; color: {AMBER}; font-family: {MONO}; font-weight: 700; min-height: 18px; }}
QComboBox:hover {{ border-color: #5a5045; }}
QComboBox:disabled {{ color: {FAINT}; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox::down-arrow {{ image: url({ASSETS}/chevron.svg); width: 12px; height: 12px; }}
QComboBox QAbstractItemView {{ background: #0f0d0b; border: 1px solid {PANEL_BORDER}; color: {TEXT};
    selection-background-color: #3a2c10; selection-color: {AMBER}; outline: 0; }}
#deviceCombo {{ color: {TEXT}; font-family: {FONT}; font-weight: 400; }}
"""
