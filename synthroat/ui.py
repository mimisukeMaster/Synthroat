"""メインウィンドウと接続設定ダイアログ。"""
import json
import os

import numpy as np
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QFont
from PySide6.QtWidgets import (QMainWindow, QHBoxLayout, QVBoxLayout, QGridLayout, QLabel, QComboBox,
                               QPushButton, QButtonGroup, QMessageBox, QSizePolicy, QDialog, QScrollArea,
                               QWidget, QMenu, QInputDialog, QFrame)

from . import theme as T
from .dsp import MODES, WAVES, SCALES, CHORDS, NOTE_NAMES, note_name, normalize_mode
from .engine import Engine, list_devices, default_input, default_output, split_name, same_device, LATENCY_MODES
from .presets import (DEFAULTS, PRESETS, PRESET_KEYS, BUILTIN_NAMES, user_presets_path, save_builtin_preset,
                      load_user_presets, save_user_presets)
from .widgets import WoodBody, Panel, Lcd, PowerSwitch, FaderRow, Segmented, title_label

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _settings_path():
    """設定ファイルの場所。Windows は %APPDATA%\\Synthroat、それ以外は ~/.config/synthroat。"""
    if os.name == "nt":
        base = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "Synthroat")
    else:
        base = os.path.join(os.path.expanduser("~"), ".config", "synthroat")
    path = os.path.join(base, "settings.json")
    legacy = os.path.join(APP_DIR, "settings.json")  # 以前の保存場所から引き継ぐ
    if not os.path.exists(path) and os.path.exists(legacy):
        try:
            os.makedirs(base, exist_ok=True)
            with open(legacy, "rb") as src, open(path, "wb") as dst:
                dst.write(src.read())
        except OSError:
            pass
    return path


SETTINGS_PATH = _settings_path()
PRESETS_PATH = user_presets_path(os.path.dirname(SETTINGS_PATH))
NONE_LABEL = "聞かない"
FIXED_NOTES = list(range(36, 85))  # C2〜C6


def semitones(v):
    return f"{int(round(v)):+d} 半音"


def two(v):
    return f"{v:.2f}"


def integer(v):
    return f"{int(round(v))}"


def percent(v):
    return f"{v:.0%}"


def decibel(v):
    return f"{int(round(v))} dB"


def is_cable(name):
    return "CABLE" in name.upper()


# 同じデバイスが複数の方式で並ぶときに優先する順（WASAPI のほうが遅延が小さい）
API_ORDER = ("Windows WASAPI", "MME", "Windows DirectSound")


def api_rank(display):
    api = split_name(display)[1]
    return API_ORDER.index(api) if api in API_ORDER else len(API_ORDER)


def find_equivalent(cb, display, api=None):
    """コンボ内から同じデバイスを探す。api を指定すればその方式、なければ WASAPI 優先。"""
    base = split_name(display)[0]
    hits = [i for i in range(cb.count())
            if cb.itemData(i) is not None and same_device(split_name(cb.itemText(i))[0], base)]
    if api is not None:
        hits = [i for i in hits if split_name(cb.itemText(i))[1] == api]
    hits.sort(key=lambda i: api_rank(cb.itemText(i)))
    return hits[0] if hits else None


class DeviceDialog(QDialog):
    """マイク・送信先・自分の声を聞くデバイスを選ぶダイアログ。"""

    devicesChanged = Signal()

    def __init__(self, parent, monitor_row):
        super().__init__(parent)
        self.setWindowTitle("接続設定")
        self.setStyleSheet(T.QSS)
        self.setMinimumWidth(480)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(6)
        self.cb_in, self.cb_out, self.cb_mon = (QComboBox(objectName="deviceCombo") for _ in range(3))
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
              "通常は「CABLE Input」を選びます。声を受け取るアプリ（通話・配信ソフトなど）では、入力デバイスを「CABLE Output」にしてください。")
        field("自分の声を聞く", self.cb_mon,
              "ノートPCのマイクとスピーカーの組み合わせだと音がループします。その場合はヘッドホンを選ぶか「聞かない」にしてください。")
        lay.addWidget(monitor_row)
        lay.addSpacing(14)
        self.latency = Segmented(list(LATENCY_MODES))
        self.latency.setValue("低遅延")
        self.latency.changed.connect(lambda *_: self.devicesChanged.emit())
        field("遅延", self.latency,
              "「低遅延」は声が届くまでの時間が短くなります。音が途切れたりプチプチ鳴ったりするときは「標準」にしてください。")
        row = QHBoxLayout()
        refresh = QPushButton("デバイスを再検出")
        refresh.clicked.connect(self.refresh)
        close = QPushButton("閉じる")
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
        self._fill(self.cb_mon, [(i, n) for i, n in outs if not is_cable(n)], with_none=True)
        for cb, t in keep.items():
            if t:
                cb.setCurrentText(t)
        if not keep[self.cb_in]:
            self.select_default_input()
        if not keep[self.cb_out]:
            i = self.cable_index()
            if i is not None:
                self.cb_out.setCurrentIndex(i)
        if not keep[self.cb_mon]:
            self.select_default_monitor()
        self.devicesChanged.emit()

    def select_default_input(self):
        self._select_by_index(self.cb_in, default_input())

    @staticmethod
    def _select_by_index(cb, dev):
        """デバイス番号で選ぶ。同じデバイスが WASAPI にもあればそちらにする。"""
        for i in range(cb.count()):
            if cb.itemData(i) is not None and cb.itemData(i) == dev:
                j = find_equivalent(cb, cb.itemText(i))
                cb.setCurrentIndex(i if j is None else j)
                return True
        return False

    def select_default_monitor(self):
        """Windows の既定の出力（CABLE 以外）を選ぶ。既定が CABLE ならスピーカーかヘッドホンを探す。"""
        cb = self.cb_mon
        if self._select_by_index(cb, default_output()):
            return
        best = None
        for i in range(cb.count()):
            n = cb.itemText(i)
            if cb.itemData(i) is None:
                continue
            score = (10 if any(k in n for k in ("Speaker", "スピーカー", "Headphone", "ヘッドホン")) else 0) - \
                    api_rank(n)
            if best is None or score > best[0]:
                best = (score, i)
        if best:
            cb.setCurrentIndex(best[1])

    def cable_index(self):
        names = [self.cb_out.itemText(i) for i in range(self.cb_out.count())]
        cable = [i for i, n in enumerate(names) if "CABLE Input" in n]
        cable.sort(key=lambda i: api_rank(names[i]))
        return (cable or [None])[0]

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
    def __init__(self, dev=False):
        super().__init__()
        # 開発者モード：標準プリセットも上書きでき、presets.py に書き戻す
        self.dev = dev
        self.setWindowTitle("Synthroat（開発者モード）" if dev else "Synthroat")
        self.setWindowIcon(QIcon(os.path.join(T.ASSETS, "icon.ico")))
        self.setStyleSheet(T.QSS)
        self.engine = Engine()
        self.controls = {}
        self._loading = True  # 構築中は値の反映をしない

        root = WoodBody()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        side = 26
        outer.setContentsMargins(side, 20, side, 22)
        outer.setSpacing(16)
        outer.addLayout(self._header())
        cols = QHBoxLayout()
        cols.setSpacing(16)
        cols.addWidget(self._col_power(), 9)
        cols.addWidget(self._col_voice(), 13)
        cols.addWidget(self._col_tone(), 11)
        outer.addLayout(cols, 1)

        self.monitor_row = FaderRow("聞く音量", 0, 1.5, 0.01, DEFAULTS["monitor"], two, "小", "大")
        self._bind("monitor", self.monitor_row, self.monitor_row.valueChanged)
        self.dialog = DeviceDialog(self, self.monitor_row)
        self.dialog.devicesChanged.connect(self._on_device_changed)

        self._load_settings()
        self._update_status()
        self.timer = QTimer(self, interval=33, timeout=self._tick)
        self.timer.start()
        scr = self.screen().availableGeometry()
        self.resize(min(1200, scr.width() - 40), min(760, scr.height() - 60))

    # ---------- レイアウト ----------
    def _header(self):
        h = QHBoxLayout()
        logo = QLabel("SYNTHROAT")
        f = QFont(logo.font())
        f.setPointSizeF(19)
        f.setWeight(QFont.Black)
        logo.setFont(f)
        logo.setStyleSheet(f"color:{T.CORAL}; font-size:22pt; font-weight:900;")
        h.addWidget(logo)
        h.addStretch(1)
        gear = QPushButton("接続設定", objectName="accent")
        gear.setCursor(Qt.PointingHandCursor)
        gear.clicked.connect(lambda: self.dialog.exec())
        h.addWidget(gear)
        return h

    def _label(self, t):
        return QLabel(t, objectName="fieldLabel")

    def _col_power(self):
        c = Panel("電源")
        self.lcd = Lcd()
        c.lay.addWidget(self.lcd)
        self.power = PowerSwitch()
        self.power.toggled.connect(self._toggle)
        c.lay.addWidget(self.power)
        self.warn = QLabel("", objectName="warn")
        self.warn.setWordWrap(True)
        c.lay.addWidget(self.warn)
        c.lay.addSpacing(6)
        c.lay.addWidget(title_label("方式"))
        mode = Segmented(MODES)
        mode.setToolTip("ソース：声そのものを加工／シンセ：声の音程に合わせてシンセが鳴る／一定：決まった音程でシンセが鳴る")
        self._bind("mode", mode, mode.changed)
        c.lay.addWidget(mode)
        row = QHBoxLayout()
        self.key_cb, self.scale_cb = QComboBox(), QComboBox()
        self.key_cb.addItems(NOTE_NAMES)
        self.scale_cb.addItems(list(SCALES))
        self._bind("key", self.key_cb, self.key_cb.currentTextChanged)
        self._bind("scale", self.scale_cb, self.scale_cb.currentTextChanged)
        for w, label, stretch in ((self.key_cb, "キー", 2), (self.scale_cb, "スケール", 5)):
            box = QVBoxLayout()
            box.setSpacing(4)
            box.addWidget(self._label(label))
            box.addWidget(w)
            row.addLayout(box, stretch)
        c.lay.addLayout(row)
        self.fixed_cb = QComboBox()
        for m in FIXED_NOTES:
            self.fixed_cb.addItem(note_name(m), m)
        self._bind("fixed_note", self.fixed_cb, self.fixed_cb.currentIndexChanged)
        c.lay.addWidget(self._label("固定ピッチ（一定のとき）"))
        c.lay.addWidget(self.fixed_cb)
        c.lay.addStretch(1)
        return c

    def _col_voice(self):
        c = Panel("プリセット")
        self.preset_group = QButtonGroup(self)
        self.preset_group.setExclusive(True)
        self.preset_buttons = []
        self.user_presets = load_user_presets(PRESETS_PATH)
        self.preset_area = QScrollArea()
        self.preset_area.setObjectName("presetArea")
        self.preset_area.setWidgetResizable(True)
        self.preset_area.setFrameShape(QFrame.NoFrame)
        self.preset_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.preset_area.setFixedHeight(4 * 42 + 3 * 8 + 2)
        c.lay.addWidget(self.preset_area)
        self._rebuild_presets()
        c.lay.addSpacing(6)
        c.lay.addWidget(title_label("音色"))
        self.wave_seg = wave = Segmented(WAVES, ["ノコギリ波", "矩形波", "厚いノコギリ波"])
        self._bind("wave", wave, wave.changed)
        c.lay.addWidget(wave)
        self.chord_cb = chord = QComboBox()
        chord.addItems(list(CHORDS))
        self._bind("chord", chord, chord.currentTextChanged)
        c.lay.addWidget(self._label("和音"))
        c.lay.addWidget(chord)
        c.lay.addSpacing(4)
        self._fader(c, "shift", "ピッチ移動", -24, 24, 1, semitones, "-24", "+24")
        self._fader(c, "glide", "音程の切り替わり", 0, 1, 0.01, two, "すぐ", "ゆっくり")
        c.lay.addStretch(1)
        return c

    def _col_tone(self):
        c = Panel("音色の調整")
        self._fader(c, "formant", "声の太さ", 0.6, 1.6, 0.01, two, "太く", "細く")
        self._fader(c, "noise", "子音の明瞭さ", 0, 0.6, 0.01, two)
        self._fader(c, "lifter", "元の声の残り具合", 15, 80, 1, integer, "少ない", "多い")
        self._fader(c, "wet", "エフェクト量", 0, 1, 0.01, percent, "原音", "シンセ")
        self._fader(c, "gate_db", "雑音カット", -80, -20, 1, decibel)
        self._fader(c, "muffle", "こもり具合", 0, 1, 0.01, two, "はっきり", "こもる")
        self._fader(c, "volume", "出力音量", 0, 3, 0.01, two)
        c.lay.addStretch(1)
        return c

    def _fader(self, panel, key, title, lo, hi, step, fmt, left="", right=""):
        w = FaderRow(title, lo, hi, step, DEFAULTS[key], fmt, left, right)
        self._bind(key, w, w.valueChanged)
        panel.lay.addWidget(w)
        return w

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
        if key == "mode":
            w.setValue(normalize_mode(v))
        elif key == "fixed_note":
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
        mode = self.controls["mode"].value()
        synth = mode != "ソース"
        self.key_cb.setEnabled(mode == "シンセ")
        self.scale_cb.setEnabled(mode == "シンセ")
        self.fixed_cb.setEnabled(mode == "一定")
        for w in (self.wave_seg, self.controls["glide"], self.controls["noise"],
                  self.controls["lifter"]):
            w.setEnabled(synth)

    # ---------- プリセット ----------
    def _rebuild_presets(self, select=None):
        holder = QWidget()
        holder.setObjectName("presetHolder")
        grid = QGridLayout(holder)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(8)
        for b in self.preset_group.buttons():
            self.preset_group.removeButton(b)
        self.preset_buttons = []
        items = [(n, p, False) for n, p in PRESETS] + [(n, p, True) for n, p in self.user_presets]
        for i, (name, params, user) in enumerate(items):
            b = QPushButton(name, objectName="preset")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedHeight(42)
            b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            b.clicked.connect(lambda _=False, p=params: self._apply_preset(p))
            self.preset_group.addButton(b)
            self.preset_buttons.append(b)
            if select == name:
                b.setChecked(True)
            if user or self.dev:
                cell = QWidget()
                row = QHBoxLayout(cell)
                row.setContentsMargins(0, 0, 0, 0)
                row.setSpacing(2)
                more = QPushButton("⋮", objectName="more")
                more.setCursor(Qt.PointingHandCursor)
                more.setFixedSize(22, 42)
                more.setToolTip("上書き保存・削除" if user else "上書き保存（presets.py に書き込みます）")
                more.clicked.connect(lambda _=False, n=name, w=more, u=user: self._preset_menu(n, w, u))
                row.addWidget(b, 1)
                row.addWidget(more)
                grid.addWidget(cell, i // 3, i % 3)
            else:
                grid.addWidget(b, i // 3, i % 3)
        add = QPushButton("＋", objectName="addPreset")
        add.setCursor(Qt.PointingHandCursor)
        add.setFixedHeight(42)
        add.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        add.setToolTip("いまの設定を新しいプリセットとして保存")
        add.clicked.connect(self._add_preset)
        n = len(items)
        grid.addWidget(add, n // 3, n % 3)
        for col in range(3):
            grid.setColumnStretch(col, 1)
        grid.setRowStretch(n // 3 + 1, 1)
        self.preset_area.setWidget(holder)

    def _current_preset_params(self):
        p = self._params()
        return {k: p[k] for k in PRESET_KEYS}

    def _save_user_presets(self):
        try:
            save_user_presets(PRESETS_PATH, self.user_presets)
        except OSError as e:
            QMessageBox.critical(self, "Synthroat", f"プリセットを保存できませんでした。\n{e}")

    def _add_preset(self):
        name, ok = QInputDialog.getText(self, "プリセットを保存", "名前")
        name = name.strip()
        if not ok or not name:
            return
        if name in BUILTIN_NAMES:
            QMessageBox.warning(self, "Synthroat", "標準のプリセットと同じ名前は使えません。")
            return
        names = [n for n, _ in self.user_presets]
        params = self._current_preset_params()
        if name in names:
            r = QMessageBox.question(self, "上書きの確認", f"「{name}」はすでにあります。上書きしますか？")
            if r != QMessageBox.Yes:
                return
            self.user_presets[names.index(name)] = (name, params)
        else:
            self.user_presets.append((name, params))
        self._save_user_presets()
        self._rebuild_presets(select=name)

    def _preset_menu(self, name, anchor, user=True):
        menu = QMenu(self)
        if not user:  # 開発者モードの標準プリセット
            overwrite = menu.addAction("上書き保存（presets.py）")
            if menu.exec(anchor.mapToGlobal(anchor.rect().bottomLeft())) == overwrite:
                try:
                    save_builtin_preset(name, self._current_preset_params())
                except OSError as e:
                    QMessageBox.critical(self, "Synthroat", f"presets.py に書き込めませんでした。\n{e}")
                    return
                self._rebuild_presets(select=name)
            return
        overwrite = menu.addAction("上書き保存")
        delete = menu.addAction("削除")
        chosen = menu.exec(anchor.mapToGlobal(anchor.rect().bottomLeft()))
        names = [n for n, _ in self.user_presets]
        if name not in names:
            return
        i = names.index(name)
        if chosen == overwrite:
            self.user_presets[i] = (name, self._current_preset_params())
            self._save_user_presets()
            self._rebuild_presets(select=name)
        elif chosen == delete:
            r = QMessageBox.question(self, "削除の確認", f"プリセット「{name}」を削除しますか？")
            if r == QMessageBox.Yes:
                del self.user_presets[i]
                self._save_user_presets()
                self._rebuild_presets()

    def _apply_preset(self, params):
        self._loading = True
        merged = {k: DEFAULTS[k] for k in PRESET_KEYS}
        merged.update(params)
        for k, v in merged.items():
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
            self.warn.setText("VB-CABLE が見つかりません。インストール後に PC を再起動してください。")
        elif "CABLE Input" not in self.dialog.cb_out.currentText():
            self.warn.setText("送信先が CABLE Input になっていません。「接続設定」で変更できます。")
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
            QMessageBox.warning(self, "Synthroat", "マイクと送信先を「接続設定」で選んでください。")
            self._force_off()
            return
        p = self._params()
        self.engine.monitor_vol = p.pop("monitor")
        latency = d.latency.value()
        try:
            self.engine.start(in_dev, out_dev, mon_dev, p, latency)
        except Exception as e:
            if not self._fallback_to_mme(p, latency):
                QMessageBox.critical(self, "開始できませんでした",
                                     f"{e}\n\n「接続設定」で、3つのデバイスを名前の後ろが同じもの"
                                     "（例：すべて MME）にそろえると動くことが多いです。")
                self._force_off()
                return
        self._set_live(True)
        self._save_settings()

    def _fallback_to_mme(self, p, latency):
        """WASAPI で開けなかったとき、同じデバイスの MME 版で開き直す。"""
        d = self.dialog
        combos = (d.cb_in, d.cb_out, d.cb_mon)
        if not any(split_name(cb.currentText())[1] == "Windows WASAPI" for cb in combos):
            return False
        picks = []
        for cb in combos:
            if cb.currentData() is None or split_name(cb.currentText())[1] != "Windows WASAPI":
                picks.append(cb.currentIndex())
                continue
            j = find_equivalent(cb, cb.currentText(), api="MME")
            if j is None:
                return False
            picks.append(j)
        devs = [cb.itemData(j) for cb, j in zip(combos, picks)]
        try:
            self.engine.start(*devs, p, latency)
        except Exception:
            return False
        self._loading = True
        for cb, j in zip(combos, picks):
            cb.setCurrentIndex(j)
        self._loading = False
        self._update_status()
        return True

    def _force_off(self):
        self.power.blockSignals(True)
        self.power.setChecked(False)
        self.power.blockSignals(False)
        self.power.update()
        self._set_live(False)

    def _set_live(self, live):
        if not live:
            self.lcd.set_state("—", "", 0)

    def _tick(self):
        d = self.engine.dsp
        if d is None or not self.engine.running:
            return
        db = 20 * np.log10(d.level_in + 1e-9)
        level = float(np.clip((db + 60) / 50, 0, 1))
        voiced = d.gate_env > 0.3
        note = d.carrier_note if voiced else "—"
        sub = f"声 {d.detected_note if d.detected_note != '-' else '—'} → シンセ {note}"
        self.lcd.set_state(note, sub, level)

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
            migrate = "latency" not in s  # v1.1.0 以前の設定は MME 指定なので WASAPI 版に移す
            for cb, key in ((d.cb_in, "in"), (d.cb_out, "out"), (d.cb_mon, "monitor_device")):
                t = s.get(key)
                if not t:
                    continue
                if migrate and t != NONE_LABEL:
                    j = find_equivalent(cb, t)
                    if j is not None:
                        cb.setCurrentIndex(j)
                        continue
                if cb.findText(t) >= 0:
                    cb.setCurrentText(t)
            if s.get("latency") in LATENCY_MODES:
                d.latency.setValue(s["latency"])
        except Exception:
            pass
        self._loading = False
        self._push_params()

    def _save_settings(self):
        d = self.dialog
        data = dict(params=self._params(), **{"in": d.cb_in.currentText(), "out": d.cb_out.currentText(),
                                              "monitor_device": d.cb_mon.currentText(),
                                              "latency": d.latency.value()})
        try:
            os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
            with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def closeEvent(self, e):
        self._save_settings()
        self.engine.stop()
        super().closeEvent(e)
