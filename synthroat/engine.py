"""オーディオ入出力。マイク → DSP → 送信先（仮想ケーブル）＋モニター。"""
import threading

import numpy as np
import sounddevice as sd

from .dsp import SynthVoice

SEP = "  · "  # 以前の表示名（「デバイス名  · 方式名」）の区切り。古い設定の読み込みに使う

# 遅延の設定ごとの（FFT長, 1回の処理長）。48kHz 以下での値で、それより高い周波数では倍にする
LATENCY_MODES = {"低遅延": (512, 128), "標準": (1024, 256)}


class Fifo:
    """入力コールバックから出力コールバックへ音を受け渡すバッファ。

    WASAPI などは 10ms 前後の周期でまとめて受け渡しをし、その周期も数ms 揺れる。
    実際に来た長さを覚えておき、それに見合う分と揺れに備えた余裕（margin）を溜めておく。
    溜める量は「標準」と同じ（48kHz で 768 サンプル）から始め、それでも途切れたら少しずつ増やす。
    デバイス間のクロックのずれで溜まりすぎたときだけ古い音を捨て、遅延が伸び続けないようにする。
    """

    def __init__(self, hop, sr=48000):
        self.buf = np.zeros(0, dtype=np.float32)
        self.hop = hop
        self.max_push = hop
        self.max_pop = hop
        self.margin = max(0, int(768 * sr / 48000) - 3 * hop)
        self.margin_step = int(sr * 0.003)
        self.margin_max = int(sr * 0.05)
        self.primed = False
        self.lock = threading.Lock()

    def _target(self):
        return self.max_push + self.max_pop + self.hop + self.margin

    def push(self, x):
        with self.lock:
            self.max_push = max(self.max_push, len(x))
            self.buf = np.concatenate((self.buf, x))
            t = self._target()
            if len(self.buf) > t * 2:
                self.buf = self.buf[-t:]

    def pop(self, n):
        with self.lock:
            self.max_pop = max(self.max_pop, n)
            if not self.primed:  # 開始直後と途切れた直後は、少し溜まるまで待つ
                if len(self.buf) < self._target():
                    return np.zeros(n, dtype=np.float32)
                self.primed = True
            if len(self.buf) < n:  # 途切れた：次から余裕を増やす
                self.primed = False
                self.margin = min(self.margin + self.margin_step, self.margin_max)
                out = np.concatenate((self.buf, np.zeros(n - len(self.buf), dtype=np.float32)))
                self.buf = self.buf[:0]
                return out
            out = self.buf[:n]
            self.buf = self.buf[n:]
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


# 同じデバイスが複数の方式で並ぶときに使う順（WASAPI のほうが遅延が小さい）。
# WDM-KS は不安定で名前も読みにくいので使わない。
API_ORDER = ("Windows WASAPI", "MME", "Windows DirectSound")
# 実体のない「既定のデバイスへの振り分け」用の項目
HIDDEN_NAMES = ("サウンド マッパー", "Sound Mapper", "プライマリ サウンド", "Primary Sound")


def list_devices():
    """(入力デバイス一覧, 出力デバイス一覧) を返す。

    Windows では同じデバイスが方式（MME・DirectSound・WASAPI など）ごとに並ぶので、1つにまとめる。
    各要素は (使うデバイス番号, 表示名, {方式名: デバイス番号})。使う番号は WASAPI を優先する。
    """
    devs = sd.query_devices()
    apis = sd.query_hostapis()

    def api_of(i):
        return apis[devs[i]["hostapi"]]["name"]

    order = sorted((i for i in range(len(devs)) if api_of(i) in API_ORDER),
                   key=lambda i: (API_ORDER.index(api_of(i)), i))
    groups = {"in": [], "out": []}
    for i in order:
        d, api = devs[i], api_of(i)
        raw = d["name"]  # 比較には切り詰められたままの名前を使う
        name = raw.strip()
        if not name or any(h in name for h in HIDDEN_NAMES):
            continue
        for kind, ch in (("in", "max_input_channels"), ("out", "max_output_channels")):
            if d[ch] <= 0:
                continue
            for g in groups[kind]:
                if api not in g[2] and same_device(g[1], raw):
                    g[2][api] = i
                    break
            else:
                groups[kind].append([i, name, {api: i}])
    return ([tuple(g) for g in groups["in"]], [tuple(g) for g in groups["out"]])


def split_name(display):
    """表示名を（デバイス名, 方式名）に分ける。"""
    base, _, api = display.rpartition(SEP)
    return (base, api) if base else (display, "")


def same_device(a, b):
    """方式違いの同じデバイスか。MME は名前を31文字で切る（末尾が空白のことも）ので、前方一致で比べる。"""
    if not a.strip() or not b.strip():
        return False
    if a.strip() == b.strip():
        return True
    short, long_ = sorted((a, b), key=len)
    return len(short) >= 31 and long_.strip().startswith(short.strip())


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
        self.fifos = [Fifo(hop, sr) for _ in outs]
        pending = [np.zeros(0, dtype=np.float32)]

        def in_cb(indata, frames, t, status):
            # 届く長さはデバイス次第なので、hop ずつに切って処理する
            x = np.concatenate((pending[0], indata[:, 0]))
            k = len(x) // hop
            pending[0] = x[k * hop:]
            if k == 0:
                return
            y = np.concatenate([self.dsp.process(x[i * hop:(i + 1) * hop]) for i in range(k)])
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
