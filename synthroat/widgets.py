"""自前で描画するウィジェット。"""
import numpy as np
from PySide6.QtCore import Qt, QRectF, QPointF, Signal
from PySide6.QtGui import QPainter, QColor, QLinearGradient, QRadialGradient, QPen, QFont, QFontMetrics
from PySide6.QtWidgets import (QAbstractButton, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
                               QButtonGroup, QFrame)

from . import theme as T


class WoodBody(QWidget):
    """筐体の土台（単色）。"""

    SIDE = 0

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(T.BODY))


def title_label(text):
    """コーラルの四角を頭に付けた見出し。"""
    return QLabel(f'<span style="color:{T.CORAL}">■</span>&nbsp;&nbsp;{text}', objectName="panelTitle")


class Panel(QFrame):
    """見出し付きのパネル。"""

    def __init__(self, title=None, parent=None):
        super().__init__(parent)
        self.setObjectName("panel")
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(20, 16, 20, 18)
        self.lay.setSpacing(10)
        if title:
            self.lay.addWidget(title_label(title))


class Lcd(QWidget):
    """アンバー色の表示窓。いまの音程と入力レベルを出す。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(150)
        self.note = "—"
        self.sub = ""
        self.level = 0.0

    def set_state(self, note, sub, level):
        self.note, self.sub = note, sub
        self.level = max(float(level), self.level * 0.8)
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(T.CORAL))
        p.drawRoundedRect(r, 12, 12)
        ink = QColor(T.INK)
        dim = QColor("#3a2018")
        x = 16
        small = QFont(self.font())
        small.setPointSizeF(8.5)
        small.setBold(True)
        p.setFont(small)
        p.setPen(dim)
        p.drawText(QPointF(x, 26), "いまの音程")
        big = QFont(self.font())
        big.setPointSizeF(40)
        big.setWeight(QFont.Black)
        p.setFont(big)
        fm = QFontMetrics(big)
        y = 26 + fm.ascent() - 4
        p.setPen(ink)
        p.drawText(QPointF(x - 2, y), self.note)
        p.setFont(small)
        p.setPen(dim)
        p.drawText(QPointF(x, y + 20), self.sub)
        my = self.height() - 22
        track = QRectF(x, my, self.width() - 2 * x, 6)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(32, 29, 27, 60))
        p.drawRoundedRect(track, 3, 3)
        if self.level > 0.01:
            p.setBrush(ink)
            p.drawRoundedRect(QRectF(track.x(), track.y(), track.width() * self.level, 6), 3, 3)


class PowerSwitch(QAbstractButton):
    """ON/OFF ボタン。オンの間は赤いランプが点く。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(60)
        self.setToolTip("クリックで開始／停止")

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        on = self.isChecked()
        if on:
            bg = QColor(T.TEAL).lighter(108) if self.underMouse() else QColor(T.TEAL)
            p.setPen(Qt.NoPen)
        else:
            bg = QColor("#38332f" if self.underMouse() else "#2f2b28")
            p.setPen(QPen(QColor("#6a625b" if self.underMouse() else T.BTN_BORDER), 1))
        if self.isDown():
            bg = bg.darker(115)
        p.setBrush(bg)
        p.drawRoundedRect(r, 14, 14)
        f = QFont(self.font())
        f.setPointSizeF(11)
        f.setWeight(QFont.Black)
        p.setFont(f)
        text = "ON / OFF"
        fm = QFontMetrics(f)
        tw = fm.horizontalAdvance(text)
        cx = r.center().x() - (tw + 26) / 2
        cy = r.center().y()
        fg = QColor(T.INK) if on else QColor(T.TEXT)
        lamp = QPointF(cx + 7, cy)
        if on:  # 赤く点灯するランプ
            p.setPen(QPen(QColor(T.INK), 2))
            p.setBrush(QColor("#ff3b30"))
            p.drawEllipse(lamp, 7, 7)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 170))
            p.drawEllipse(lamp + QPointF(-2, -2), 2, 2)
        else:  # 消灯
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#4a2a26"))
            p.drawEllipse(lamp, 6, 6)
        p.setPen(fg)
        p.drawText(QPointF(cx + 26, cy + fm.ascent() / 2 - 2), text)


class Fader(QWidget):
    """目盛り付きのフェーダー。ドラッグ・ホイール・矢印キーで動かせ、ダブルクリックで初期値に戻る。"""

    valueChanged = Signal(float)

    def __init__(self, lo, hi, step, default, parent=None):
        super().__init__(parent)
        self.lo, self.hi, self.step, self.default = lo, hi, step, default
        self._v = default
        self.setMinimumHeight(30)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setToolTip("ドラッグ・ホイールで調整／ダブルクリックで初期値")

    def value(self):
        return self._v

    def setValue(self, v):
        v = float(np.clip(round((float(v) - self.lo) / self.step) * self.step + self.lo, self.lo, self.hi))
        if abs(v - self._v) > 1e-9:
            self._v = v
            self.update()
            self.valueChanged.emit(v)

    def _frac(self):
        return (self._v - self.lo) / (self.hi - self.lo)

    def _track(self):
        return 8, self.width() - 8

    def _set_from_x(self, x):
        a, b = self._track()
        self.setValue(self.lo + np.clip((x - a) / (b - a), 0, 1) * (self.hi - self.lo))

    def mousePressEvent(self, e):
        self._set_from_x(e.position().x())

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.LeftButton:
            self._set_from_x(e.position().x())

    def mouseDoubleClickEvent(self, e):
        self.setValue(self.default)

    def wheelEvent(self, e):
        n = 1 if e.angleDelta().y() > 0 else -1
        mult = 10 if e.modifiers() & Qt.ShiftModifier else 1
        self.setValue(self._v + n * self.step * mult)

    def keyPressEvent(self, e):
        k = e.key()
        if k in (Qt.Key_Right, Qt.Key_Up):
            self.setValue(self._v + self.step)
        elif k in (Qt.Key_Left, Qt.Key_Down):
            self.setValue(self._v - self.step)
        else:
            super().keyPressEvent(e)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self.isEnabled():
            p.setOpacity(0.3)
        a, b = self._track()
        x = a + (b - a) * self._frac()
        # 目盛り
        p.setPen(QPen(QColor(T.FAINT), 1))
        for k in range(11):
            tx = a + (b - a) * k / 10
            p.drawLine(QPointF(tx, 1), QPointF(tx, 6))
        # 溝と塗り
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(T.TRACK))
        p.drawRoundedRect(QRectF(a, 13, b - a, 6), 3, 3)
        if x - a > 1:
            p.setBrush(QColor(T.CORAL))
            p.drawRoundedRect(QRectF(a, 13, x - a, 6), 3, 3)
        # つまみ（縦長の丸いキャップ）
        cap = QRectF(x - 8, 4, 16, 24)
        p.setPen(QPen(QColor(T.INK), 3))
        p.setBrush(QColor(T.TEXT))
        p.drawRoundedRect(cap, 8, 8)
        if self.hasFocus():
            p.setPen(QPen(QColor(T.TEAL), 2))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(cap.adjusted(-3, -3, 3, 3), 10, 10)


class FaderRow(QWidget):
    """名前・数値・フェーダー・両端のことばをまとめたもの。"""

    valueChanged = Signal(float)

    def __init__(self, title, lo, hi, step, default, fmt, left="", right="", parent=None):
        super().__init__(parent)
        self.fmt = fmt
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(3)
        top = QHBoxLayout()
        name = QLabel(title)
        name.setStyleSheet("font-weight:800;")
        self.val = QLabel()
        self.val.setFont(T.mono_font(10))
        self.val.setStyleSheet(f"color:{T.TEXT};")
        top.addWidget(name)
        top.addStretch(1)
        top.addWidget(self.val)
        lay.addLayout(top)
        self.fader = Fader(lo, hi, step, default)
        lay.addWidget(self.fader)
        if left or right:
            ends = QHBoxLayout()
            for t in (left, None, right):
                if t is None:
                    ends.addStretch(1)
                else:
                    l = QLabel(t, objectName="fieldLabel")
                    ends.addWidget(l)
            lay.addLayout(ends)
        self.fader.valueChanged.connect(self._changed)
        self._changed(self.fader.value())

    def _changed(self, v):
        self.val.setText(self.fmt(v))
        self.valueChanged.emit(v)

    def value(self):
        return self.fader.value()

    def setValue(self, v):
        self.fader.setValue(v)
        self.val.setText(self.fmt(self.fader.value()))


class Segmented(QWidget):
    """どれか1つを選ぶボタン列。"""

    changed = Signal(str)

    def __init__(self, items, labels=None, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self.group = QButtonGroup(self)
        self.buttons = {}
        for i, it in enumerate(items):
            b = QPushButton(labels[i] if labels else it)
            b.setCheckable(True)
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
