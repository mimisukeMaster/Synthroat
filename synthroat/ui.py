"""メインウィンドウと設定ダイアログ。"""
import json
import os

import numpy as np
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QLinearGradient, QColor, QPalette, QBrush
from PySide6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QGridLayout, QLabel,
                               QComboBox, QPushButton, QButtonGroup, QMessageBox, QSizePolicy, QDialog)

from . import theme as T
from .dsp import MODES, WAVES, SCALES, CHORDS, NOTE_NAMES, note_name
from .engine import Engine, list_devices, default_input
from .presets import DEFAULTS, PRESETS
from .widgets import PowerButton, LabeledSlider, Segmented, Card

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETTINGS_PATH = os.path.join(APP_DIR, "settings.json")
NONE_LABEL = "聞かない"
FIXED_NOTES = list(range(36, 85))  # C2〜C6


def shift_text(v):
    n = int(round(v))
    if n == 0:
        return "そのまま"
    if n % 12 == 0:
        return f"{n // 12:+d} オクターブ"
    return f"{n:+d} 半音"


def percent(v):
    return f"{v:.0%}"


class GradientLabel(QLabel):
    """文字をシアン→マゼンタのグラデーションで塗るラベル。"""

    def resizeEvent(self, e):
        super().resizeEvent(e)
        g = QLinearGradient(0, 0, self.width(), 0)
        g.setColorAt(0, QColor(T.CYAN))
        g.setColorAt(1, QColor(T.MAGENTA))
        pal = self.palette()
        pal.setBrush(QPalette.WindowText, QBrush(g))
        self.setPalette(pal)


class DeviceDialog(QDialog):
    """マイク・送信先・モニターを選ぶダイアログ。"""

    devicesChanged = Signal()

    def __init__(self, parent, monitor_slider):
        super().__init__(parent)
        self.setWindowTitle("音声の設定")
        self.setStyleSheet(T.QSS)
        self.setMinimumWidth(460)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(6)
        self.cb_in, self.cb_out, self.cb_mon = QComboBox(), QComboBox(), QComboBox()
        for cb in (self.cb_in, self.cb_out, self.cb_mon):
            cb.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            cb.currentIndexChanged.connect(lambda *_: self.devicesChanged.emit())

        def field(label, w, help_text=None):
            lay.addWidget(QLabel(label, objectName="fieldLabel"))
            lay.addWidget(w)
            if help_text:
                h = QLabel(help_text, objectName="help")
                h.setWordWrap(True)
                lay.addWidget(h)
            lay.addSpacing(8)

        field("マイク", self.cb_in)
        field("送信先", self.cb_out,
              "通常は「CABLE Input」を選びます。Discord 側の入力デバイスは「CABLE Output」にしてください。")
        field("自分の声を聞く", self.cb_mon, "ヘッドホンを選んでください。スピーカーだと音がループします。")
        lay.addWidget(monitor_slider)
        lay.addSpacing(10)
        row = QHBoxLayout()
        refresh = QPushButton("デバイスを再検出", objectName="ghost")
        refresh.clicked.connect(self.refresh)
        close = QPushButton("閉じる", objectName="ghost")
        close.clicked.connect(self.accept)
        for b in (refresh, close):
            b.setCursor(Qt.PointingHandCursor)
        row.addWidget(refresh)
        row.addStretch(1)
        row.addWidget(close)
        lay.addLayout(row)
        self.refresh()

    def refresh(self):
        try:
            ins, outs = list_devices()
        except Exception as e:
            QMessageBox.critical(self, "Synthroat", f"オーディオデバイスを取得できませんでした。\n{e}")
            return
        keep = {cb: cb.currentText() for cb in (self.cb_in, self.cb_out, self.cb_mon)}
        self._fill(self.cb_in, ins)
        self._fill(self.cb_out, outs)
        self._fill(self.cb_mon, outs, with_none=True)
        for cb, t in keep.items():
            if t:
                cb.setCurrentText(t)
        if not keep[self.cb_in]:
            di = default_input()
            for i in range(self.cb_in.count()):
                if self.cb_in.itemData(i) == di:
                    self.cb_in.setCurrentIndex(i)
        if not keep[self.cb_out]:
            i = self.cable_index()
            if i is not None:
                self.cb_out.setCurrentIndex(i)
        self.devicesChanged.emit()

    def cable_index(self):
        names = [self.cb_out.itemText(i) for i in range(self.cb_out.count())]
        cable = [i for i, n in enumerate(names) if "CABLE Input" in n]
        mme = [i for i in cable if "MME" in names[i]]
        return (mme or cable or [None])[0]

    @staticmethod
    def _fill(cb, items, with_none=False):
        cb.blockSignals(True)
        cb.clear()
        if with_none:
            cb.addItem(NONE_LABEL, None)
        for idx, name in items:
            cb.addItem(name, idx)
        cb.blockSignals(False)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Synthroat")
        self.setWindowIcon(QIcon(os.path.join(T.ASSETS, "icon.svg")))
        self.setStyleSheet(T.QSS)
        self.engine = Engine()
        self.controls = {}
        self._loading = True  # 構築中は値の反映をしない

        root = QWidget(objectName="root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(22, 16, 22, 20)
        outer.setSpacing(14)
        outer.addLayout(self._header())

        body = QHBoxLayout()
        body.setSpacing(14)
        body.addWidget(self._power_card(), 4)
        right = QVBoxLayout()
        right.setSpacing(14)
        right.addWidget(self._preset_card())
        right.addWidget(self._main_card(), 1)
        body.addLayout(right, 7)
        outer.addLayout(body, 1)

        self.adv_btn = QPushButton("詳しい設定 ▾", objectName="ghost")
        self.adv_btn.setCheckable(True)
        self.adv_btn.setCursor(Qt.PointingHandCursor)
        self.adv_btn.toggled.connect(self._toggle_advanced)
        outer.addWidget(self.adv_btn, 0, Qt.AlignLeft)
        self.adv = self._advanced_card()
        self.adv.setVisible(False)
        outer.addWidget(self.adv)

        # 設定ダイアログ（デバイスはここで選ぶ）
        self.monitor_slider = LabeledSlider("聞く音量", 0, 1.5, 0.01, "小", "大", percent)
        self._bind("monitor", self.monitor_slider, self.monitor_slider.valueChanged)
        self.dialog = DeviceDialog(self, self.monitor_slider)
        self.dialog.devicesChanged.connect(self._on_device_changed)

        self._load_settings()
        self._update_status()
        self.timer = QTimer(self, interval=33, timeout=self._tick)
        self.timer.start()
        self.resize(980, 560)

    # ---------- レイアウト ----------
    def _header(self):
        h = QHBoxLayout()
        h.addWidget(GradientLabel("Synthroat", objectName="logo"))
        h.addStretch(1)
        self.pill = QLabel("オフ", objectName="pill")
        h.addWidget(self.pill)
        h.addSpacing(8)
        gear = QPushButton("⚙ 音声の設定", objectName="ghost")
        gear.setCursor(Qt.PointingHandCursor)
        gear.clicked.connect(lambda: self.dialog.exec())
        h.addWidget(gear)
        return h

    def _power_card(self):
        c = Card()
        c.lay.addStretch(1)
        self.power = PowerButton()
        self.power.setToolTip("オン／オフ")
        self.power.toggled.connect(self._toggle)
        c.lay.addWidget(self.power, 0, Qt.AlignHCenter)
        self.note = GradientLabel("—", objectName="note")
        self.note.setAlignment(Qt.AlignCenter)
        c.lay.addWidget(self.note)
        self.caption = QLabel("押すと開始", objectName="caption")
        self.caption.setAlignment(Qt.AlignCenter)
        c.lay.addWidget(self.caption)
        self.warn = QLabel("", objectName="warn")
        self.warn.setAlignment(Qt.AlignCenter)
        self.warn.setWordWrap(True)
        c.lay.addWidget(self.warn)
        c.lay.addStretch(1)
        return c

    def _preset_card(self):
        c = Card("声のタイプ")
        grid = QGridLayout()
        grid.setSpacing(8)
        self.preset_group = QButtonGroup(self)
        self.preset_buttons = []
        for i, (name, params) in enumerate(PRESETS):
            b = QPushButton(name, objectName="preset")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, p=params: self._apply_preset(p))
            self.preset_group.addButton(b)
            self.preset_buttons.append(b)
            grid.addWidget(b, i // 3, i % 3)
        c.lay.addLayout(grid)
        return c

    def _main_card(self):
        c = Card("調整")
        grid = QGridLayout()
        grid.setHorizontalSpacing(28)
        grid.setVerticalSpacing(14)
        items = [
            ("shift", LabeledSlider("音程", -24, 24, 1, "低く", "高く", shift_text)),
            ("formant", LabeledSlider("声の太さ", 0.6, 1.6, 0.01, "太く", "細く")),
            ("wet", LabeledSlider("シンセの強さ", 0, 1, 0.01, "地声", "シンセ", percent)),
            ("volume", LabeledSlider("音量", 0, 2, 0.01, "小", "大", percent)),
        ]
        for i, (key, w) in enumerate(items):
            self._bind(key, w, w.valueChanged)
            grid.addWidget(w, i // 2, i % 2)
        c.lay.addLayout(grid)
        c.lay.addStretch(1)
        return c

    def _advanced_card(self):
        c = Card()
        grid = QGridLayout()
        grid.setHorizontalSpacing(28)
        grid.setVerticalSpacing(8)

        def label(t):
            return QLabel(t, objectName="fieldLabel")

        # 1列目：音程の決め方
        col = QVBoxLayout()
        col.setSpacing(6)
        mode = Segmented(MODES, ["声に合わせる", "一定の高さ"])
        self._bind("mode", mode, mode.changed)
        col.addWidget(label("音程の決め方"))
        col.addWidget(mode)
        self.fixed_cb = QComboBox()
        for m in FIXED_NOTES:
            self.fixed_cb.addItem(note_name(m), m)
        self._bind("fixed_note", self.fixed_cb, self.fixed_cb.currentIndexChanged)
        col.addWidget(label("一定の高さのときの音"))
        col.addWidget(self.fixed_cb)
        row = QHBoxLayout()
        self.key_cb, self.scale_cb = QComboBox(), QComboBox()
        self.key_cb.addItems(NOTE_NAMES)
        self.scale_cb.addItems(list(SCALES))
        self._bind("key", self.key_cb, self.key_cb.currentTextChanged)
        self._bind("scale", self.scale_cb, self.scale_cb.currentTextChanged)
        kbox, sbox = QVBoxLayout(), QVBoxLayout()
        kbox.addWidget(label("キー"))
        kbox.addWidget(self.key_cb)
        sbox.addWidget(label("スケール"))
        sbox.addWidget(self.scale_cb)
        row.addLayout(kbox, 2)
        row.addLayout(sbox, 5)
        col.addLayout(row)
        col.addStretch(1)
        grid.addLayout(col, 0, 0)

        # 2列目：音色
        col = QVBoxLayout()
        col.setSpacing(6)
        wave = Segmented(WAVES)
        self._bind("wave", wave, wave.changed)
        col.addWidget(label("波形"))
        col.addWidget(wave)
        chord = QComboBox()
        chord.addItems(list(CHORDS))
        self._bind("chord", chord, chord.currentTextChanged)
        col.addWidget(label("和音"))
        col.addWidget(chord)
        g = LabeledSlider("音程の切り替わり", 0, 1, 0.01, "すぐ", "ゆっくり")
        self._bind("glide", g, g.valueChanged)
        col.addSpacing(4)
        col.addWidget(g)
        col.addStretch(1)
        grid.addLayout(col, 0, 1)

        # 3列目：聞こえ方
        col = QVBoxLayout()
        col.setSpacing(10)
        for key, w in (
            ("noise", LabeledSlider("サ行・タ行の聞き取りやすさ", 0, 0.6, 0.01, "控えめ", "はっきり")),
            ("lifter", LabeledSlider("元の声の残り具合", 15, 80, 1, "少ない", "多い")),
            ("gate_db", LabeledSlider("周りの雑音カット", -80, -20, 1, "弱い", "強い")),
        ):
            self._bind(key, w, w.valueChanged)
            col.addWidget(w)
        col.addStretch(1)
        grid.addLayout(col, 0, 2)
        for i in range(3):
            grid.setColumnStretch(i, 1)
        c.lay.addLayout(grid)
        return c

    def _toggle_advanced(self, on):
        self.adv_btn.setText("詳しい設定 ▴" if on else "詳しい設定 ▾")
        self.adv.setVisible(on)
        QTimer.singleShot(0, lambda: self.resize(self.width(), self.sizeHint().height() if on else 560))

    def _bind(self, key, widget, signal):
        self.controls[key] = widget
        signal.connect(lambda *_: self._push_params())

    # ---------- 値の読み書き ----------
    def _get(self, key):
        w = self.controls[key]
        if key == "fixed_note":
            return int(w.currentData())
        if isinstance(w, QComboBox):
            t = w.currentText()
            return NOTE_NAMES.index(t) if key == "key" else t
        v = w.value()
        if key in ("shift", "lifter"):
            v = int(round(v))
        return v

    def _set(self, key, v):
        w = self.controls[key]
        if key == "fixed_note":
            i = w.findData(int(v))
            if i >= 0:
                w.setCurrentIndex(i)
        elif isinstance(w, QComboBox):
            w.setCurrentText(NOTE_NAMES[int(v)] if key == "key" else str(v))
        else:
            w.setValue(v)

    def _params(self):
        return {k: self._get(k) for k in self.controls}

    def _push_params(self):
        if self._loading:
            return
        p = self._params()
        self.engine.monitor_vol = p.pop("monitor")
        if self.engine.dsp is not None:
            self.engine.dsp.params.update(p)
        self._update_enabled()

    def _update_enabled(self):
        follow = self.controls["mode"].value() == MODES[0]
        self.fixed_cb.setEnabled(not follow)
        self.key_cb.setEnabled(follow)
        self.scale_cb.setEnabled(follow)

    def _apply_preset(self, params):
        self._loading = True
        for k, v in params.items():
            if k in self.controls:
                self._set(k, v)
        self._loading = False
        self._push_params()

    # ---------- デバイス ----------
    def _on_device_changed(self):
        if self._loading:
            return
        self._update_status()
        if self.engine.running:  # 動作中に変えたら繋ぎ直す
            self._restart()

    def _update_status(self):
        if self.dialog.cable_index() is None:
            self.warn.setText("VB-CABLE が見つかりません。\nインストール後に PC を再起動してください。")
        elif "CABLE Input" not in self.dialog.cb_out.currentText():
            self.warn.setText("送信先が CABLE Input になっていません。\n右上の「音声の設定」で変更できます。")
        else:
            self.warn.setText("")

    # ---------- 開始/停止 ----------
    def _toggle(self, on):
        if on:
            self._restart()
        else:
            self.engine.stop()
            self._set_live(False)

    def _restart(self):
        d = self.dialog
        in_dev, out_dev, mon_dev = d.cb_in.currentData(), d.cb_out.currentData(), d.cb_mon.currentData()
        if in_dev is None or out_dev is None:
            QMessageBox.warning(self, "Synthroat", "マイクと送信先を「音声の設定」で選んでください。")
            self._force_off()
            return
        p = self._params()
        self.engine.monitor_vol = p.pop("monitor")
        try:
            self.engine.start(in_dev, out_dev, mon_dev, p)
        except Exception as e:
            QMessageBox.critical(self, "開始できませんでした",
                                 f"{e}\n\n「音声の設定」で、マイク・送信先・自分の声を聞くの3つを、"
                                 "名前の後ろが同じもの（例：すべて MME）にそろえると動くことが多いです。")
            self._force_off()
            return
        self._set_live(True)
        self._save_settings()

    def _force_off(self):
        self.power.blockSignals(True)
        self.power.setChecked(False)
        self.power.blockSignals(False)
        self.power._animate(False)
        self._set_live(False)

    def _set_live(self, live):
        self.pill.setText("オン" if live else "オフ")
        self.pill.setProperty("live", "true" if live else "false")
        self.pill.style().unpolish(self.pill)
        self.pill.style().polish(self.pill)
        self.caption.setText("いまの音程" if live else "押すと開始")
        if not live:
            self.note.setText("—")

    def _tick(self):
        d = self.engine.dsp
        if d is None or not self.engine.running:
            self.power.set_level(0)
            return
        db = 20 * np.log10(d.level_in + 1e-9)
        self.power.set_level(np.clip((db + 55) / 40, 0, 1))
        self.note.setText(d.carrier_note if d.gate_env > 0.3 else "—")

    # ---------- 設定の保存 ----------
    def _load_settings(self):
        self._loading = True
        for k, v in DEFAULTS.items():
            self._set(k, v)
        try:
            with open(SETTINGS_PATH, encoding="utf-8") as f:
                s = json.load(f)
            for k, v in s.get("params", {}).items():
                if k in self.controls:
                    self._set(k, v)
            d = self.dialog
            for cb, key in ((d.cb_in, "in"), (d.cb_out, "out"), (d.cb_mon, "mon")):
                if s.get(key):
                    cb.setCurrentText(s[key])
        except Exception:
            pass
        self._loading = False
        self._push_params()

    def _save_settings(self):
        d = self.dialog
        data = dict(params=self._params(), **{"in": d.cb_in.currentText(), "out": d.cb_out.currentText(),
                                              "mon": d.cb_mon.currentText()})
        try:
            with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def closeEvent(self, e):
        self._save_settings()
        self.engine.stop()
        super().closeEvent(e)
