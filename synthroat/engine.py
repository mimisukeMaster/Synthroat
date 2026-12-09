"""オーディオ入出力。マイク → DSP → 送信先（仮想ケーブル）＋モニター。"""
import threading

import numpy as np
import sounddevice as sd

from .dsp import SynthVoice

HOP = 256

# 遅延の設定ごとの（FFT長, 1回の処理長）。48kHz 以下での値で、それより高い周波数では倍にする
LATENCY_MODES = {"低遅延": (512, 128), "標準": (1024, 256)}


class Fifo:
    """入力コールバックから出力コールバックへ音を受け渡すバッファ。

    入出力のタイミングのずれで音が溜まると、そのぶん遅延が増え続けるので、
    keep を超えて溜まった古い音は捨てて、常に遅延を最小限に保つ。
    """

    def __init__(self, keep):
        self.buf = np.zeros(0, dtype=np.float32)
        self.keep = keep
        self.lock = threading.Lock()

    def push(self, x):
        with self.lock:
            self.buf = np.concatenate((self.buf, x))

    def pop(self, n):
        with self.lock:
            out = self.buf[:n]
            self.buf = self.buf[n:]
            if len(self.buf) > self.keep:
                self.buf = self.buf[-self.keep:]
        if len(out) < n:
            out = np.concatenate((out, np.zeros(n - len(out), dtype=np.float32)))
        return out


def is_wasapi(dev):
    try:
        return "WASAPI" in sd.query_hostapis()[sd.query_devices(dev)["hostapi"]]["name"]
    except Exception:
        return False


def _extra(dev):
    """WASAPI ではサンプリング周波数の違いを自動で変換させる（エラーを防ぐ）。"""
    if is_wasapi(dev) and hasattr(sd, "WasapiSettings"):
        try:
            return sd.WasapiSettings(auto_convert=True)
        except Exception:
            return None
    return None


def list_devices():
    """(入力デバイス一覧, 出力デバイス一覧) を [(index, 表示名)] で返す。"""
    devs = sd.query_devices()
    apis = sd.query_hostapis()
    ins, outs = [], []
    for i, d in enumerate(devs):
        name = f"{d['name']}{SEP}{apis[d['hostapi']]['name']}"
        if d["max_input_channels"] > 0:
            ins.append((i, name))
        if d["max_output_channels"] > 0:
            outs.append((i, name))
    return ins, outs


SEP = "  · "


def split_name(display):
    """表示名を（デバイス名, 方式名）に分ける。"""
    base, _, api = display.rpartition(SEP)
    return (base, api) if base else (display, "")


def same_device(a, b):
    """方式違いの同じデバイスか。MME は名前を31文字で切るので前方一致で比べる。"""
    a, b = a.strip(), b.strip()
    if not a or not b:
        return False
    return a == b or (min(len(a), len(b)) >= 31 and (a.startswith(b) or b.startswith(a)))


def default_input():
    try:
        return sd.default.device[0]
    except Exception:
        return None


def default_output():
    try:
        return sd.default.device[1]
    except Exception:
        return None


class Engine:
    def __init__(self):
        self.streams = []
        self.dsp = None
        self.fifos = []
        self.running = False
        self.monitor_vol = 0.8
        self.sr = 0

    def start(self, in_dev, out_dev, mon_dev, params, latency="低遅延"):
        self.stop()
        sr = int(sd.query_devices(in_dev)["default_samplerate"])
        n_fft, hop = LATENCY_MODES.get(latency, LATENCY_MODES["低遅延"])
        if sr > 48000:
            n_fft, hop = n_fft * 2, hop * 2
        self.dsp = SynthVoice(sr=sr, n_fft=n_fft, hop=hop)
        self.dsp.params.update(params)
        outs = [d for d in (out_dev, mon_dev) if d is not None]
        self.fifos = [Fifo(hop * 2) for _ in outs]

        def in_cb(indata, frames, t, status):
            y = self.dsp.process(indata[:, 0])
            for i, f in enumerate(self.fifos):
                f.push(y if i == 0 else y * self.monitor_vol)

        def make_out_cb(fifo):
            def out_cb(outdata, frames, t, status):
                outdata[:] = fifo.pop(frames)[:, None]
            return out_cb

        try:
            for dev, fifo in zip(outs, self.fifos):
                ch = min(2, sd.query_devices(dev)["max_output_channels"])
                self.streams.append(sd.OutputStream(
                    device=dev, samplerate=sr, blocksize=hop, channels=ch, dtype="float32",
                    latency="low", extra_settings=_extra(dev), callback=make_out_cb(fifo)))
            self.streams.append(sd.InputStream(
                device=in_dev, samplerate=sr, blocksize=hop, channels=1, dtype="float32",
                latency="low", extra_settings=_extra(in_dev), callback=in_cb))
            for s in self.streams:
                s.start()
        except Exception:
            self.stop()
            raise
        self.running = True
        self.sr = sr
        return sr

    def stop(self):
        for s in self.streams:
            try:
                s.stop()
                s.close()
            except Exception:
                pass
        self.streams = []
        self.running = False
