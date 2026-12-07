"""自前で描画するウィジェット（電源ボタン・メーター・スペクトラム表示など）。"""
import math

import numpy as np
from PySide6.QtCore import Qt, QRectF, QPointF, Signal, QPropertyAnimation, Property, QEasingCurve
from PySide6.QtGui import QPainter, QColor, QLinearGradient, QRadialGradient, QPen, QPainterPath, QBrush, QFont
from PySide6.QtWidgets import (QAbstractButton, QWidget, QHBoxLayout, QLabel, QSlider, QPushButton,
                               QButtonGroup, QVBoxLayout)

from . import theme as T


class PowerButton(QAbstractButton):
    """光る丸い電源ボタン。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(176, 176)
        self._glow = 0.0
        self._anim = QPropertyAnimation(self, b"glow", self)
        self._anim.setDuration(380)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self.toggled.connect(self._animate)

    def _animate(self, on):
        self._anim.stop()
        self._anim.setStartValue(self._glow)
        self._anim.setEndValue(1.0 if on else 0.0)
        self._anim.start()

    def get_glow(self):
        return self._glow

    def set_glow(self, v):
        self._glow = v
        self.update()

    glow = Property(float, get_glow, set_glow)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = QPointF(self.width() / 2, self.height() / 2)
        g = self._glow
        # 外側の発光
        if g > 0.01:
            rg = QRadialGradient(c, 88)
            rg.setColorAt(0.55, QColor(34, 211, 238, int(110 * g)))
            rg.setColorAt(0.8, QColor(224, 64, 251, int(50 * g)))
            rg.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(rg)
            p.drawEllipse(c, 88, 88)
        # 本体
        body = QRadialGradient(c - QPointF(0, 20), 80)
        body.setColorAt(0, QColor("#232a40"))
        body.setColorAt(1, QColor("#121624"))
        p.setBrush(body)
        hover = 30 if self.underMouse() else 0
        p.setPen(QPen(QColor(42 + hover, 49 + hover, 72 + hover), 1.5))
        p.drawEllipse(c, 62, 62)
        # グラデーションのリング
        ring = QLinearGradient(c - QPointF(60, 60), c + QPointF(60, 60))
        off = QColor(70, 78, 104)
        ring.setColorAt(0, T.mix(off, QColor(T.CYAN), g))
        ring.setColorAt(1, T.mix(off, QColor(T.MAGENTA), g))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QBrush(ring), 4))
        p.drawEllipse(c, 70, 70)
        # 電源マーク
        icon = QPen(QBrush(ring), 6, Qt.SolidLine, Qt.RoundCap)
        p.setPen(icon)
        r = 24
        p.drawArc(QRectF(c.x() - r, c.y() - r + 4, 2 * r, 2 * r), 120 * 16, 300 * 16)
        p.drawLine(QPointF(c.x(), c.y() - 26), QPointF(c.x(), c.y() - 2))


class LevelMeter(QWidget):
    """角丸のグラデーションメーター（ピークホールド付き）。"""

    def __init__(self, label, parent=None):
        super().__init__(parent)
        self.label = label
        self.level = 0.0
        self.peak = 0.0
        self.setFixedHeight(26)

    def set_db(self, db):
        v = float(np.clip((db + 60) / 60, 0, 1))
        self.level = max(v, self.level * 0.85)
        self.peak = max(v, self.peak - 0.01)
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QColor(T.MUTED))
        f = QFont(self.font())
        f.setPointSizeF(8.5)
        f.setBold(True)
        p.setFont(f)
        p.drawText(QRectF(0, 0, 34, self.height()), Qt.AlignVCenter | Qt.AlignLeft, self.label)
        track = QRectF(38, self.height() / 2 - 4, self.width() - 40, 8)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#1c2132"))
        p.drawRoundedRect(track, 4, 4)
        if self.level > 0.002:
            fill = QRectF(track.x(), track.y(), track.width() * self.level, track.height())
            gr = QLinearGradient(track.topLeft(), track.topRight())
            gr.setColorAt(0, QColor(T.CYAN))
            gr.setColorAt(0.75, QColor(T.MAGENTA))
            gr.setColorAt(1, QColor("#ff5d73"))
            p.setBrush(gr)
            p.drawRoundedRect(fill, 4, 4)
        x = track.x() + track.width() * self.peak
        p.setBrush(QColor(255, 255, 255, 200))
        p.drawRoundedRect(QRectF(x - 1.5, track.y() - 2, 3, track.height() + 4), 1.5, 1.5)


class Spectrum(QWidget):
    """出力音のスペクトラムを滑らかな曲線で描く。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.data = np.zeros(48)
        self.ref = -20.0
        self.setMinimumHeight(150)

    def set_data(self, bands):
        db = 20 * np.log10(np.asarray(bands) + 1e-6)
        self.ref = max(self.ref - 0.05, float(db.max()), -20.0)  # 表示の上端を自動調整
        v = np.clip((db - (self.ref - 54)) / 60, 0, 1)
        self.data = np.maximum(v, self.data * 0.88)
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        # グリッド
        p.setPen(QPen(QColor(255, 255, 255, 14), 1))
        for i in range(1, 4):
            y = h * i / 4
            p.drawLine(QPointF(0, y), QPointF(w, y))
        n = len(self.data)
        pts = [QPointF(w * i / (n - 1), h - 6 - (h - 16) * self.data[i]) for i in range(n)]
        path = QPainterPath(QPointF(0, h))
        path.lineTo(pts[0])
        for a, b in zip(pts[:-1], pts[1:]):
            mx = (a.x() + b.x()) / 2
            path.cubicTo(QPointF(mx, a.y()), QPointF(mx, b.y()), b)
        line = QPainterPath(path)
        path.lineTo(QPointF(w, h))
        path.closeSubpath()
        fill = QLinearGradient(0, 0, w, 0)
        fill.setColorAt(0, QColor(34, 211, 238, 90))
        fill.setColorAt(1, QColor(224, 64, 251, 90))
        p.setPen(Qt.NoPen)
        p.setBrush(fill)
        p.drawPath(path)
        stroke = QLinearGradient(0, 0, w, 0)
        stroke.setColorAt(0, QColor(T.CYAN))
        stroke.setColorAt(1, QColor(T.MAGENTA))
        for width, alpha in ((7, 40), (2.2, 255)):  # 発光→本線
            pen = QPen(QBrush(stroke), width)
            pen.setCapStyle(Qt.RoundCap)
            p.setOpacity(alpha / 255)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawPath(line)
        p.setOpacity(1)
        p.setPen(QColor(T.FAINT))
        f = QFont(self.font())
        f.setPointSizeF(7.5)
        p.setFont(f)
        for frac, txt in ((0.0, "80"), (0.33, "500"), (0.66, "2k"), (0.92, "12k")):
            p.drawText(QPointF(w * frac + 4, h - 6), txt)


class SliderRow(QWidget):
    """ラベル・スライダー・値表示を1行にまとめたもの。値は float で扱う。"""

    valueChanged = Signal(float)

    def __init__(self, label, lo, hi, step, fmt="{:.2f}", parent=None):
        super().__init__(parent)
        self.lo, self.step, self.fmt = lo, step, fmt
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 2, 0, 2)
        lay.setSpacing(10)
        self.name = QLabel(label)
        self.name.setObjectName("rowLabel")
        self.name.setFixedWidth(118)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, int(round((hi - lo) / step)))
        self.slider.setCursor(Qt.PointingHandCursor)
        self.val = QLabel()
        self.val.setObjectName("rowValue")
        self.val.setFixedWidth(46)
        self.val.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lay.addWidget(self.name)
        lay.addWidget(self.slider, 1)
        lay.addWidget(self.val)
        self.slider.valueChanged.connect(self._changed)
        self._changed(self.slider.value())

    def _changed(self, i):
        v = self.value()
        self.val.setText(self.fmt.format(v))
        self.valueChanged.emit(v)

    def value(self):
        return self.lo + self.slider.value() * self.step

    def setValue(self, v):
        self.slider.setValue(int(round((float(v) - self.lo) / self.step)))


class Segmented(QWidget):
    """iOS 風のセグメントボタン。"""

    changed = Signal(str)

    def __init__(self, items, labels=None, parent=None):
        super().__init__(parent)
        self.setObjectName("segment")
        self.setAttribute(Qt.WA_StyledBackground, True)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(3, 3, 3, 3)
        lay.setSpacing(2)
        self.group = QButtonGroup(self)
        self.buttons = {}
        for i, it in enumerate(items):
            b = QPushButton(labels[i] if labels else it)
            b.setCheckable(True)
            b.setObjectName("segBtn")
            b.setCursor(Qt.PointingHandCursor)
            self.group.addButton(b)
            lay.addWidget(b)
            self.buttons[it] = b
            b.clicked.connect(lambda _=False, v=it: self.changed.emit(v))
        self.buttons[items[0]].setChecked(True)

    def value(self):
        for k, b in self.buttons.items():
            if b.isChecked():
                return k

    def setValue(self, v):
        if v in self.buttons:
            self.buttons[v].setChecked(True)


class Card(QWidget):
    """角丸のパネル。見出し付き。"""

    def __init__(self, title, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(18, 14, 18, 16)
        self.lay.setSpacing(8)
        t = QLabel(title)
        t.setObjectName("cardTitle")
        self.lay.addWidget(t)
