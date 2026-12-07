"""メインウィンドウ。"""
import json
import os

import numpy as np
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon, QLinearGradient, QColor, QPalette, QBrush
from PySide6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QGridLayout, QLabel,
                               QComboBox, QPushButton, QButtonGroup, QMessageBox, QSizePolicy)

from . import theme as T
from .dsp import MODES, WAVES, SCALES, CHORDS, NOTE_NAMES
from .engine import Engine, list_devices, default_input
from .presets import DEFAULTS, PRESETS
from .widgets import PowerButton, LevelMeter, Spectrum, SliderRow, Segmented, Card

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETTINGS_PATH = os.path.join(APP_DIR, "settings.json")
NONE_LABEL = "なし"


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


class PresetCard(QPushButton):
    def __init__(self, title, desc):
        super().__init__()
        self.setObjectName("preset")
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(60)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 8, 12, 8)
        lay.setSpacing(2)
        t = QLabel(title)
        t.setStyleSheet("font-weight:700; font-size:10pt; background:transparent;")
        d = QLabel(desc)
        d.setWordWrap(True)
        d.setStyleSheet(f"color:{T.MUTED}; font-size:8pt; background:transparent;")
        for w in (t, d):
            w.setAttribute(Qt.WA_TransparentForMouseEvents)
            lay.addWidget(w)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Synthroat")
        self.setWindowIcon(QIcon(os.path.join(T.ASSETS, "icon.svg")))
        self.setStyleSheet(T.QSS)
        self.engine = Engine()
        self.controls = {}
        self._loading = False

        root = QWidget(objectName="root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(22, 18, 22, 20)
        outer.setSpacing(16)
        outer.addLayout(self._header())

        cols = QHBoxLayout()
        cols.setSpacing(16)
        outer.addLayout(cols, 1)
        left, center, right = QVBoxLayout(), QVBoxLayout(), QVBoxLayout()
        for c in (left, center, right):
            c.setSpacing(16)
        cols.addLayout(left, 10)
        cols.addLayout(center, 11)
        cols.addLayout(right, 10)

        left.addWidget(self._routing_card())
        left.addWidget(self._osc_card(), 1)
        center.addWidget(self._stage_card(), 1)
        right.addWidget(self._preset_card())
        right.addWidget(self._tone_card(), 1)

        self._refresh_devices()
        self._load_settings()
        self.timer = QTimer(self, interval=33, timeout=self._tick)
        self.timer.start()
        scr = self.screen().availableGeometry()
        self.resize(min(1240, scr.width() - 40), min(760, scr.height() - 60))

    # ---------- レイアウト ----------
    def _header(self):
        h = QHBoxLayout()
        logo = GradientLabel("Synthroat", objectName="logo")
        tag = QLabel("あなたの喉を、シンセサイザーに。", objectName="tagline")
        h.addWidget(logo)
        h.addSpacing(12)
        h.addWidget(tag, 0, Qt.AlignBottom)
        h.addStretch(1)
        self.sr_label = QLabel("", objectName="subtle")
        h.addWidget(self.sr_label)
        h.addSpacing(10)
        self.pill = QLabel("OFFLINE", objectName="pill")
        h.addWidget(self.pill)
        return h

    def _field(self, card, label, widget):
        l = QLabel(label, objectName="fieldLabel")
        card.lay.addWidget(l)
        card.lay.addWidget(widget)

    def _routing_card(self):
        c = Card("ROUTING")
        self.cb_in, self.cb_out, self.cb_mon = QComboBox(), QComboBox(), QComboBox()
        for cb in (self.cb_in, self.cb_out, self.cb_mon):
            cb.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            cb.currentIndexChanged.connect(self._on_device_changed)
        self._field(c, "マイク", self.cb_in)
        self._field(c, "送信先（CABLE Input）", self.cb_out)
        self._field(c, "モニター（ヘッドホン推奨）", self.cb_mon)
        row = QHBoxLayout()
        hint = QLabel("Discord の入力デバイスを\n「CABLE Output」にすると相手に届きます", objectName="hint")
        hint.setWordWrap(True)
        refresh = QPushButton("↻ 再検出", objectName="ghost")
        refresh.setCursor(Qt.PointingHandCursor)
        refresh.clicked.connect(self._refresh_devices)
        row.addWidget(hint, 1)
        row.addWidget(refresh, 0, Qt.AlignTop)
        c.lay.addSpacing(4)
        c.lay.addLayout(row)
        return c

    def _osc_card(self):
        c = Card("OSCILLATOR")
        mode = Segmented(MODES, ["ピッチ追従", "固定ピッチ"])
        wave = Segmented(WAVES, ["Saw", "Square", "Supersaw"])
        self._bind("mode", mode, mode.changed)
        self._bind("wave", wave, wave.changed)
        c.lay.addWidget(mode)
        c.lay.addWidget(wave)
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(4)
        layout = (("chord", "和音", list(CHORDS), 0, 0, 2), ("key", "キー", NOTE_NAMES, 2, 0, 1),
                  ("scale", "スケール", list(SCALES), 2, 1, 1))
        for key, label, items, row, col, span in layout:
            cb = QComboBox()
            cb.addItems(items)
            cb.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            self._bind(key, cb, cb.currentTextChanged)
            grid.addWidget(QLabel(label, objectName="fieldLabel"), row, col, 1, span)
            grid.addWidget(cb, row + 1, col, 1, span)
        grid.setColumnStretch(0, 2)
        grid.setColumnStretch(1, 5)
        c.lay.addLayout(grid)
        c.lay.addSpacing(4)
        self._slider(c, "shift", "ピッチ移動", -24, 24, 1, "{:+.0f} st")
        self._slider(c, "fixed_note", "固定ピッチ", 28, 84, 1, "{:.0f}")
        self._slider(c, "glide", "グライド", 0, 1, 0.01)
        c.lay.addStretch(1)
        return c

    def _stage_card(self):
        c = Card("LIVE")
        c.lay.addSpacing(6)
        self.power = PowerButton()
        self.power.toggled.connect(self._toggle)
        c.lay.addWidget(self.power, 0, Qt.AlignHCenter)
        c.lay.addSpacing(6)
        notes = QHBoxLayout()
        for attr, cap in (("note_in", "YOUR VOICE"), ("note_out", "SYNTH")):
            box = QVBoxLayout()
            box.setSpacing(0)
            lab = QLabel("—", objectName="note")
            lab.setAlignment(Qt.AlignCenter)
            if attr == "note_out":
                lab = GradientLabel("—", objectName="note")
                lab.setAlignment(Qt.AlignCenter)
            capl = QLabel(cap, objectName="noteCaption")
            capl.setAlignment(Qt.AlignCenter)
            box.addWidget(lab)
            box.addWidget(capl)
            setattr(self, attr, lab)
            notes.addLayout(box)
        arrow = QLabel("→")
        arrow.setStyleSheet(f"color:{T.FAINT}; font-size:20pt;")
        notes.insertWidget(1, arrow)
        c.lay.addLayout(notes)
        c.lay.addSpacing(8)
        self.spectrum = Spectrum()
        c.lay.addWidget(self.spectrum, 1)
        self.m_in = LevelMeter("IN")
        self.m_out = LevelMeter("OUT")
        c.lay.addWidget(self.m_in)
        c.lay.addWidget(self.m_out)
        return c

    def _preset_card(self):
        c = Card("PRESETS")
        grid = QGridLayout()
        grid.setSpacing(8)
        self.preset_group = QButtonGroup(self)
        self.preset_group.setExclusive(True)
        self.preset_buttons = []
        for i, (name, desc, params) in enumerate(PRESETS):
            b = PresetCard(name, desc)
            b.clicked.connect(lambda _=False, p=params: self._apply_preset(p))
            self.preset_group.addButton(b)
            self.preset_buttons.append(b)
            grid.addWidget(b, i // 2, i % 2)
        c.lay.addLayout(grid)
        return c

    def _tone_card(self):
        c = Card("TONE & OUTPUT")
        self._slider(c, "formant", "声の太さ", 0.6, 1.6, 0.01)
        self._slider(c, "noise", "子音の明瞭さ", 0, 0.6, 0.01)
        self._slider(c, "lifter", "包絡の解像度", 15, 80, 1, "{:.0f}")
        self._slider(c, "wet", "エフェクト量", 0, 1, 0.01, "{:.0%}")
        self._slider(c, "gate_db", "ノイズゲート", -80, -20, 1, "{:.0f} dB")
        self._slider(c, "volume", "出力音量", 0, 3, 0.01)
        self._slider(c, "monitor", "モニター音量", 0, 1.5, 0.01)
        c.lay.addStretch(1)
        tip = QLabel("聞き取りにくいときは「子音の明瞭さ」と「包絡の解像度」を上げ、"
                     "環境音を拾うときは「ノイズゲート」を上げてください。", objectName="hint")
        tip.setWordWrap(True)
        c.lay.addWidget(tip)
        return c

    def _slider(self, card, key, label, lo, hi, step, fmt="{:.2f}"):
        s = SliderRow(label, lo, hi, step, fmt)
        self._bind(key, s, s.valueChanged)
        card.lay.addWidget(s)

    def _bind(self, key, widget, signal):
        self.controls[key] = widget
        signal.connect(lambda *_: self._push_params())

    # ---------- 値の読み書き ----------
    def _get(self, key):
        w = self.controls[key]
        if isinstance(w, QComboBox):
            t = w.currentText()
            return NOTE_NAMES.index(t) if key == "key" else t
        v = w.value()
        if key in ("shift", "fixed_note", "lifter"):
            v = int(round(v))
        return v

    def _set(self, key, v):
        w = self.controls[key]
        if isinstance(w, QComboBox):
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

    def _apply_preset(self, params):
        self._loading = True
        for k, v in params.items():
            if k in self.controls:
                self._set(k, v)
        self._loading = False
        self._push_params()

    # ---------- デバイス ----------
    def _refresh_devices(self):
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
            names = [self.cb_out.itemText(i) for i in range(self.cb_out.count())]
            cable = [i for i, n in enumerate(names) if "CABLE Input" in n]
            mme = [i for i in cable if "MME" in names[i]]
            if cable:
                self.cb_out.setCurrentIndex((mme or cable)[0])

    @staticmethod
    def _fill(cb, items, with_none=False):
        cb.blockSignals(True)
        cb.clear()
        if with_none:
            cb.addItem(NONE_LABEL, None)
        for idx, name in items:
            cb.addItem(name, idx)
        cb.blockSignals(False)

    def _on_device_changed(self):
        if self.engine.running:  # 動作中に変えたら繋ぎ直す
            self._restart()

    # ---------- 開始/停止 ----------
    def _toggle(self, on):
        if on:
            self._restart()
        else:
            self.engine.stop()
            self._set_live(False)

    def _restart(self):
        in_dev, out_dev, mon_dev = (self.cb_in.currentData(), self.cb_out.currentData(),
                                    self.cb_mon.currentData())
        if in_dev is None or out_dev is None:
            QMessageBox.warning(self, "Synthroat", "マイクと送信先を選んでください。")
            self.power.setChecked(False)
            return
        p = self._params()
        self.engine.monitor_vol = p.pop("monitor")
        try:
            sr = self.engine.start(in_dev, out_dev, mon_dev, p)
        except Exception as e:
            QMessageBox.critical(self, "開始できませんでした",
                                 f"{e}\n\nマイク・送信先・モニターを同じ種類（例：すべて MME）にそろえると動くことが多いです。")
            self.power.blockSignals(True)
            self.power.setChecked(False)
            self.power.blockSignals(False)
            self.power._animate(False)
            self._set_live(False)
            return
        self._set_live(True, sr)
        self._save_settings()

    def _set_live(self, live, sr=None):
        self.pill.setText("LIVE" if live else "OFFLINE")
        self.pill.setProperty("live", "true" if live else "false")
        self.pill.style().unpolish(self.pill)
        self.pill.style().polish(self.pill)
        self.sr_label.setText(f"{sr / 1000:.1f} kHz · {self.engine.dsp.hop} smp" if live else "")
        if not live:
            self.note_in.setText("—")
            self.note_out.setText("—")

    def _tick(self):
        d = self.engine.dsp
        if d is None or not self.engine.running:
            self.m_in.set_db(-90)
            self.m_out.set_db(-90)
            self.spectrum.set_data(np.zeros(48))
            return
        self.m_in.set_db(20 * np.log10(d.level_in + 1e-9))
        self.m_out.set_db(20 * np.log10(d.level_out + 1e-9))
        self.spectrum.set_data(d.spectrum)
        self.note_in.setText(d.detected_note if d.detected_note != "-" else "—")
        self.note_out.setText(d.carrier_note if d.gate_env > 0.3 else "—")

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
            for cb, key in ((self.cb_in, "in"), (self.cb_out, "out"), (self.cb_mon, "mon")):
                if s.get(key):
                    cb.setCurrentText(s[key])
        except Exception:
            pass
        self._loading = False
        self._push_params()

    def _save_settings(self):
        data = dict(params=self._params(), **{"in": self.cb_in.currentText(), "out": self.cb_out.currentText(),
                                              "mon": self.cb_mon.currentText()})
        try:
            with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def closeEvent(self, e):
        self._save_settings()
        self.engine.stop()
        super().closeEvent(e)
