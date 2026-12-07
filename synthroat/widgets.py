"""自前で描画するウィジェット。"""
from PySide6.QtCore import Qt, QRectF, QPointF, Signal, QPropertyAnimation, Property, QEasingCurve
from PySide6.QtGui import QPainter, QColor, QLinearGradient, QRadialGradient, QPen, QBrush
from PySide6.QtWidgets import (QAbstractButton, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QSlider,
                               QPushButton, QButtonGroup)

from . import theme as T


class PowerButton(QAbstractButton):
    """丸い電源ボタン。オンの間は声の大きさに合わせてリングが光る。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(200, 200)
        self._glow = 0.0
        self.level = 0.0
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

    def set_level(self, v):
        """0〜1 の音量。"""
        self.level = max(float(v), self.level * 0.82)
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = QPointF(self.width() / 2, self.height() / 2)
        g = self._glow
        lv = self.level * g
        # 外側の光（声が大きいほど広がる）
        if g > 0.01:
            r = 78 + 20 * lv
            rg = QRadialGradient(c, r)
            rg.setColorAt(0.6, QColor(34, 211, 238, int((70 + 120 * lv) * g)))
            rg.setColorAt(0.85, QColor(224, 64, 251, int((30 + 80 * lv) * g)))
            rg.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(rg)
            p.drawEllipse(c, r, r)
        body = QRadialGradient(c - QPointF(0, 22), 90)
        body.setColorAt(0, QColor("#232a40"))
        body.setColorAt(1, QColor("#121624"))
        p.setBrush(body)
        hover = 30 if self.underMouse() else 0
        p.setPen(QPen(QColor(42 + hover, 49 + hover, 72 + hover), 1.5))
        p.drawEllipse(c, 66, 66)
        ring = QLinearGradient(c - QPointF(66, 66), c + QPointF(66, 66))
        off = QColor(70, 78, 104)
        ring.setColorAt(0, T.mix(off, QColor(T.CYAN), g))
        ring.setColorAt(1, T.mix(off, QColor(T.MAGENTA), g))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QBrush(ring), 4 + 3 * lv))
        p.drawEllipse(c, 74, 74)
        icon = QPen(QBrush(ring), 6, Qt.SolidLine, Qt.RoundCap)
        p.setPen(icon)
        r = 25
        p.drawArc(QRectF(c.x() - r, c.y() - r + 4, 2 * r, 2 * r), 120 * 16, 300 * 16)
        p.drawLine(QPointF(c.x(), c.y() - 27), QPointF(c.x(), c.y() - 2))


class LabeledSlider(QWidget):
    """見出し・スライダー・両端のことばを並べたもの。値は float で扱う。"""

    valueChanged = Signal(float)

    def __init__(self, title, lo, hi, step, left="", right="", fmt=None, parent=None):
        super().__init__(parent)
        self.lo, self.step, self.fmt = lo, step, fmt
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(2)
        top = QHBoxLayout()
        self.title = QLabel(title, objectName="sliderTitle")
        self.val = QLabel(objectName="sliderValue")
        self.val.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        top.addWidget(self.title)
        top.addStretch(1)
        top.addWidget(self.val)
        lay.addLayout(top)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, int(round((hi - lo) / step)))
        self.slider.setCursor(Qt.PointingHandCursor)
        lay.addWidget(self.slider)
        if left or right:
            ends = QHBoxLayout()
            ends.addWidget(QLabel(left, objectName="endLabel"))
            ends.addStretch(1)
            ends.addWidget(QLabel(right, objectName="endLabel"))
            lay.addLayout(ends)
        self.slider.valueChanged.connect(self._changed)
        self._changed(self.slider.value())

    def _changed(self, _):
        v = self.value()
        self.val.setText(self.fmt(v) if self.fmt else "")
        self.valueChanged.emit(v)

    def value(self):
        return self.lo + self.slider.value() * self.step

    def setValue(self, v):
        self.slider.setValue(int(round((float(v) - self.lo) / self.step)))


class Segmented(QWidget):
    """切り替えボタン（どれか1つを選ぶ）。"""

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
    """角丸のパネル。"""

    def __init__(self, title=None, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(20, 16, 20, 18)
        self.lay.setSpacing(12)
        if title:
            self.lay.addWidget(QLabel(title, objectName="cardTitle"))
