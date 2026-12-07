"""自前で描画するウィジェット。"""
import numpy as np
from PySide6.QtCore import Qt, QRectF, QPointF, Signal
from PySide6.QtGui import QPainter, QColor, QLinearGradient, QRadialGradient, QPen, QFont, QFontMetrics
from PySide6.QtWidgets import (QAbstractButton, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
                               QButtonGroup, QFrame)

from . import theme as T


class WoodBody(QWidget):
    """黒い筐体の左右に木目のサイドパネルを描く土台。"""

    SIDE = 22

    def paintEvent(self, e):
        p = QPainter(self)
        w, h, s = self.width(), self.height(), self.SIDE
        p.fillRect(self.rect(), QColor(T.BODY))
        for x0, flip in ((0, False), (w - s, True)):
            g = QLinearGradient(x0, 0, x0 + s, 0)
            a, b, c = (QColor(x) for x in T.WOOD)
            stops = (a, b, c) if not flip else (c, b, a)
            g.setColorAt(0, stops[0])
            g.setColorAt(0.6, stops[1])
            g.setColorAt(1, stops[2])
            p.fillRect(QRectF(x0, 0, s, h), g)
            # 木目
            rng = np.random.default_rng(7 if flip else 3)
            for i in range(9):
                xx = x0 + 2 + i * (s - 4) / 9 + rng.uniform(-1, 1)
                p.setPen(QPen(QColor(30, 18, 8, int(rng.uniform(40, 90))), 1))
                p.drawLine(QPointF(xx, 0), QPointF(xx + rng.uniform(-2, 2), h))
            p.setPen(QPen(QColor(0, 0, 0, 160), 1))
            edge = x0 + s if not flip else x0
            p.drawLine(QPointF(edge, 0), QPointF(edge, h))


class Panel(QFrame):
    """見出し付きのパネル。"""

    def __init__(self, title=None, parent=None):
        super().__init__(parent)
        self.setObjectName("panel")
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(20, 16, 20, 18)
        self.lay.setSpacing(10)
        if title:
            self.lay.addWidget(QLabel(title, objectName="panelTitle"))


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
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QPen(QColor(T.PANEL_BORDER), 1))
        p.setBrush(QColor("#0a0806"))
        p.drawRect(r)
        inner = QRadialGradient(r.center(), r.width() * 0.7)
        inner.setColorAt(0, QColor(40, 28, 8, 60))
        inner.setColorAt(1, QColor(0, 0, 0, 0))
        p.fillRect(r, inner)
        x = 16
        small = QFont(self.font())
        small.setPointSizeF(8.5)
        p.setFont(small)
        p.setPen(QColor(T.AMBER_DIM))
        p.drawText(QPointF(x, 24), "いまの音程")
        big = T.mono_font(42)
        p.setFont(big)
        fm = QFontMetrics(big)
        y = 24 + fm.ascent() + 2
        amber = QColor(T.AMBER)
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (0, 0)):  # にじみ
            c = QColor(amber)
            c.setAlpha(255 if (dx, dy) == (0, 0) else 45)
            p.setPen(c)
            p.drawText(QPointF(x + dx, y + dy), self.note)
        p.setFont(small)
        p.setPen(QColor(T.AMBER_DIM))
        p.drawText(QPointF(x, y + 22), self.sub)
        # レベルメーター（区切り付き）
        my = self.height() - 22
        n = 32
        cw = (self.width() - 2 * x) / n
        lit = int(round(self.level * n))
        for i in range(n):
            c = QColor(T.AMBER) if i < lit else QColor("#2a2010")
            p.fillRect(QRectF(x + i * cw, my, cw - 2, 7), c)


class PowerSwitch(QAbstractButton):
    """ON/OFF ボタン。オンの間は赤いランプが点く。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(60)
        self.setToolTip("クリックでオン／オフ")

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -2.5)
        down = self.isDown()
        g = QLinearGradient(r.topLeft(), r.bottomLeft())
        top, bot = ("#2a2622", "#221f1b") if down else (("#48423b", "#322d28") if self.underMouse() else ("#3b3631", "#2a2622"))
        g.setColorAt(0, QColor(top))
        g.setColorAt(1, QColor(bot))
        if not down:
            p.fillRect(r.translated(0, 2), QColor("#000"))
        p.setPen(QPen(QColor("#0e0c0a"), 1))
        p.setBrush(g)
        p.drawRect(r.translated(0, 1 if down else 0))
        on = self.isChecked()
        f = QFont(self.font())
        f.setPointSizeF(11)
        f.setBold(True)
        p.setFont(f)
        text = "ON / OFF"
        tw = QFontMetrics(f).horizontalAdvance(text)
        cx = r.center().x() - (tw + 22) / 2
        cy = r.center().y() + (1 if down else 0)
        led = QColor(T.LED_RED) if on else QColor("#4a1810")
        if on:
            glow = QRadialGradient(QPointF(cx + 6, cy), 14)
            glow.setColorAt(0, QColor(255, 59, 31, 150))
            glow.setColorAt(1, QColor(255, 59, 31, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(glow)
            p.drawEllipse(QPointF(cx + 6, cy), 14, 14)
        p.setPen(Qt.NoPen)
        p.setBrush(led)
        p.drawEllipse(QPointF(cx + 6, cy), 6, 6)
        p.setPen(QColor(T.AMBER) if on else QColor(T.TEXT))
        p.drawText(QPointF(cx + 22, cy + QFontMetrics(f).ascent() / 2 - 2), text)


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
        a, b = self._track()
        x = a + (b - a) * self._frac()
        # 目盛り
        p.setPen(QPen(QColor(T.FAINT), 1))
        for i in range(11):
            tx = a + (b - a) * i / 10
            p.drawLine(QPointF(tx, 1), QPointF(tx, 6 if i % 5 else 8))
        # 溝
        groove = QRectF(a, 14, b - a, 4)
        p.fillRect(groove, QColor("#000"))
        fill = QRectF(a, 14, x - a, 4)
        p.fillRect(fill, QColor(T.AMBER))
        glow = QColor(T.AMBER)
        glow.setAlpha(50)
        p.fillRect(fill.adjusted(0, -2, 0, 2), glow)
        # つまみ（銀色のフェーダーキャップ）
        cap = QRectF(x - 6, 5, 12, 22)
        p.fillRect(cap.translated(0, 2), QColor(0, 0, 0, 160))
        g = QLinearGradient(cap.topLeft(), cap.topRight())
        g.setColorAt(0, QColor("#8f8f8f"))
        g.setColorAt(0.5, QColor("#ececec"))
        g.setColorAt(1, QColor("#8f8f8f"))
        p.setPen(QPen(QColor("#222"), 1))
        p.setBrush(g)
        p.drawRect(cap)
        p.setPen(QPen(QColor("#333"), 1.5))
        p.drawLine(QPointF(cap.left() + 2, cap.center().y()), QPointF(cap.right() - 2, cap.center().y()))
        if self.hasFocus():
            p.setPen(QPen(QColor(T.AMBER), 1))
            p.setBrush(Qt.NoBrush)
            p.drawRect(cap.adjusted(-2, -2, 2, 2))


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
        self.val = QLabel()
        self.val.setFont(T.mono_font(10))
        self.val.setStyleSheet(f"color:{T.AMBER};")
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
