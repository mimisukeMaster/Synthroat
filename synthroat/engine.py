"""オーディオ入出力。マイク → DSP → 送信先（仮想ケーブル）＋モニター。"""
import threading

import numpy as np
import sounddevice as sd

from .dsp import SynthVoice

HOP = 256


class Fifo:
    """入力コールバックから出力コールバックへ音を受け渡すバッファ。"""

    def __init__(self, max_len):
        self.buf = np.zeros(0, dtype=np.float32)
        self.max_len = max_len
        self.lock = threading.Lock()

    def push(self, x):
        with self.lock:
            self.buf = np.concatenate((self.buf, x))
            if len(self.buf) > self.max_len:  # 遅延が溜まったら古い分を捨てる
                self.buf = self.buf[-self.max_len // 2:]

    def pop(self, n):
        with self.lock:
            out = self.buf[:n]
            self.buf = self.buf[n:]
        if len(out) < n:
            out = np.concatenate((out, np.zeros(n - len(out), dtype=np.float32)))
        return out


def list_devices():
    """(入力デバイス一覧, 出力デバイス一覧) を [(index, 表示名)] で返す。"""
    devs = sd.query_devices()
    apis = sd.query_hostapis()
    ins, outs = [], []
    for i, d in enumerate(devs):
        name = f"{d['name']}  · {apis[d['hostapi']]['name']}"
        if d["max_input_channels"] > 0:
            ins.append((i, name))
        if d["max_output_channels"] > 0:
            outs.append((i, name))
    return ins, outs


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

    def start(self, in_dev, out_dev, mon_dev, params):
        self.stop()
        sr = int(sd.query_devices(in_dev)["default_samplerate"])
        self.dsp = SynthVoice(sr=sr, n_fft=1024 if sr <= 48000 else 2048, hop=HOP)
        self.dsp.params.update(params)
        outs = [d for d in (out_dev, mon_dev) if d is not None]
        self.fifos = [Fifo(HOP * 16) for _ in outs]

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
                    device=dev, samplerate=sr, blocksize=HOP, channels=ch,
                    dtype="float32", latency="low", callback=make_out_cb(fifo)))
            self.streams.append(sd.InputStream(
                device=in_dev, samplerate=sr, blocksize=HOP, channels=1,
                dtype="float32", latency="low", callback=in_cb))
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
