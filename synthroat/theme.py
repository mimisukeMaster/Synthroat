"""配色とスタイルシート。"""
import os
import sys

from PySide6.QtGui import QColor

BG = "#0a0c13"
CARD = "#121522"
CARD_BORDER = "#1e2335"
FIELD = "#191d2d"
FIELD_BORDER = "#272d44"
TEXT = "#e7eaf3"
MUTED = "#8b93a9"
FAINT = "#4f5670"
CYAN = "#22d3ee"
MAGENTA = "#e040fb"

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets").replace("\\", "/")
FONT = '"Segoe UI Variable Display", "Segoe UI", "Yu Gothic UI", "Meiryo UI", "Noto Sans CJK JP", sans-serif'
if sys.platform == "darwin":
    FONT = '"SF Pro Text", "Hiragino Sans", sans-serif'


def mix(a, b, t):
    return QColor(int(a.red() + (b.red() - a.red()) * t),
                  int(a.green() + (b.green() - a.green()) * t),
                  int(a.blue() + (b.blue() - a.blue()) * t))


QSS = f"""
* {{ font-family: {FONT}; color: {TEXT}; font-size: 10pt; }}
QMainWindow, #root {{ background: {BG}; }}
QToolTip {{ background: {FIELD}; color: {TEXT}; border: 1px solid {FIELD_BORDER}; padding: 6px; border-radius: 6px; }}

#card {{ background: {CARD}; border: 1px solid {CARD_BORDER}; border-radius: 18px; }}
#cardTitle {{ color: {MUTED}; font-size: 8pt; font-weight: 700; letter-spacing: 2px; }}

#logo {{ font-size: 20pt; font-weight: 800; letter-spacing: 1px; }}
#tagline {{ color: {MUTED}; font-size: 9pt; }}
#pill {{ border-radius: 11px; padding: 3px 12px; font-size: 8pt; font-weight: 700; letter-spacing: 1.5px;
         background: #1a1f30; color: {MUTED}; border: 1px solid {FIELD_BORDER}; }}
#pill[live="true"] {{ background: rgba(34,211,238,0.12); color: {CYAN}; border: 1px solid rgba(34,211,238,0.5); }}
#subtle {{ color: {MUTED}; font-size: 8.5pt; }}
#hint {{ color: {MUTED}; font-size: 8.5pt; background: #0f1220; border: 1px dashed {FIELD_BORDER};
         border-radius: 10px; padding: 8px 10px; }}
#note {{ font-size: 34pt; font-weight: 800; }}
#noteCaption {{ color: {MUTED}; font-size: 8pt; font-weight: 700; letter-spacing: 2px; }}
#rowLabel {{ color: #c3c9d9; font-size: 9pt; }}
#rowValue {{ color: {CYAN}; font-size: 9pt; font-weight: 600; }}
#fieldLabel {{ color: {MUTED}; font-size: 8.5pt; }}

QComboBox {{ background: {FIELD}; border: 1px solid {FIELD_BORDER}; border-radius: 10px; padding: 6px 30px 6px 12px; min-height: 18px; }}
QComboBox:hover {{ border-color: #3a4263; }}
QComboBox:focus {{ border-color: {CYAN}; }}
QComboBox::drop-down {{ border: none; width: 26px; }}
QComboBox::down-arrow {{ image: url({ASSETS}/chevron.svg); width: 12px; height: 12px; }}
QComboBox QAbstractItemView {{ background: {FIELD}; border: 1px solid {FIELD_BORDER}; border-radius: 10px; padding: 4px;
    selection-background-color: rgba(34,211,238,0.18); selection-color: {TEXT}; outline: 0; }}

QSlider::groove:horizontal {{ height: 4px; background: #252b40; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {CYAN}, stop:1 {MAGENTA}); border-radius: 2px; }}
QSlider::handle:horizontal {{ background: #ffffff; width: 14px; height: 14px; margin: -5px 0; border-radius: 7px; border: 2px solid {BG}; }}
QSlider::handle:horizontal:hover {{ background: {CYAN}; }}

#segment {{ background: {FIELD}; border: 1px solid {FIELD_BORDER}; border-radius: 11px; }}
#segBtn {{ background: transparent; border: none; border-radius: 8px; padding: 6px 8px; color: {MUTED}; font-weight: 600; }}
#segBtn:hover {{ color: {TEXT}; }}
#segBtn:checked {{ color: #0a0c13; background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {CYAN}, stop:1 #7dd3fc); }}

#preset {{ background: {FIELD}; border: 1px solid {FIELD_BORDER}; border-radius: 14px; padding: 10px 12px; text-align: left; }}
#preset:hover {{ border-color: #3a4263; background: #1c2133; }}
#preset:checked {{ border: 1px solid {MAGENTA}; background: rgba(224,64,251,0.10); }}

#ghost {{ background: transparent; border: 1px solid {FIELD_BORDER}; border-radius: 10px; padding: 6px 12px; color: {MUTED}; }}
#ghost:hover {{ color: {TEXT}; border-color: #3a4263; }}
"""
