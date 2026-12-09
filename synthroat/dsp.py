"""Synthroat の音声処理部（FFTボコーダー + ピッチ追従キャリア）。

マイクの声のスペクトル包絡（＝口の形・母音・子音の情報）を取り出し、
シンセ波形（ノコギリ波など）にその包絡を貼り付けることで「シンセがしゃべる」音を作る。
"""
import numpy as np

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
SCALES = {
    "クロマチック（全12音）": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
    "メジャー": [0, 2, 4, 5, 7, 9, 11],
    "マイナー": [0, 2, 3, 5, 7, 8, 10],
    "ペンタトニック": [0, 2, 4, 7, 9],
}
CHORDS = {
    "なし（単音）": [0],
    "オクターブ": [0, 12],
    "パワーコード": [0, 7, 12],
    "メジャー": [0, 4, 7],
    "マイナー": [0, 3, 7],
    "sus4": [0, 5, 7],
}
MODES = ["ソース", "シンセ", "一定"]
# 以前の設定ファイルとの互換
LEGACY_MODES = {"ピッチ追従（オートチューン風）": "シンセ", "固定ピッチ（ロボット）": "一定"}


def normalize_mode(m):
    return LEGACY_MODES.get(m, m) if m in MODES or m in LEGACY_MODES else MODES[1]
WAVES = ["ノコギリ波", "矩形波", "スーパーソウ"]


def midi_to_hz(m):
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


def hz_to_midi(f):
    return 69 + 12 * np.log2(f / 440.0)


def note_name(midi):
    m = int(round(midi))
    return f"{NOTE_NAMES[m % 12]}{m // 12 - 1}"


def _polyblep(t, dt):
    out = np.zeros_like(t)
    m = t < dt
    x = t[m] / dt
    out[m] = x + x - x * x - 1.0
    m = t > 1.0 - dt
    x = (t[m] - 1.0) / dt
    out[m] = x * x + x + x + 1.0
    return out


class Oscillator:
    """帯域制限（PolyBLEP）付きの簡易オシレーター。"""

    def __init__(self):
        self.phase = np.random.rand()

    def render(self, freq, n, sr, wave):
        dt = min(freq / sr, 0.45)
        t = (self.phase + dt * np.arange(1, n + 1)) % 1.0
        self.phase = t[-1]
        saw = 2.0 * t - 1.0 - _polyblep(t, dt)
        if wave == "矩形波":
            t2 = (t + 0.5) % 1.0
            saw2 = 2.0 * t2 - 1.0 - _polyblep(t2, dt)
            return 0.5 * (saw - saw2)
        return saw


class SynthVoice:
    def __init__(self, sr=48000, n_fft=1024, hop=256):
        self.sr, self.n_fft, self.hop = sr, n_fft, hop
        self.win = np.hanning(n_fft + 1)[:-1].astype(np.float64)
        self.ola_norm = 1.0 / (np.sum(self.win ** 2) / hop)
        self.in_buf = np.zeros(n_fft)
        # 音程の検出には、FFT が短いとき（低遅延）でも低い声が拾えるよう長めの履歴を使う
        self.pitch_buf = np.zeros(max(n_fft, int(1024 * sr / 48000)))
        # 処理の細かさが変わっても、ゲートや自動ゲインの効き方（時間）を揃える
        self._k = hop / 256.0
        self.car_buf = np.zeros(n_fft)
        self.ola = np.zeros(n_fft)
        self.oscs = {}
        self.cur_midi = 57.0  # グライド用の現在ピッチ
        self.last_pitch = None
        self.agc = 1.0
        self.gate_env = 0.0
        self.bins = np.arange(n_fft // 2 + 1)
        # 設定（GUIから書き換える）
        self.params = dict(
            mode=MODES[1], wave=WAVES[0], key=0, scale="クロマチック（全12音）",
            chord="なし（単音）", shift=0, fixed_note=57, glide=0.3,
            formant=1.0, noise=0.15, wet=1.0, gate_db=-50.0, volume=1.0,
            lifter=40, muffle=0.0,
        )
        # ソース方式（位相ボコーダーによるピッチシフト）の状態
        self.prev_phase = np.zeros(n_fft // 2 + 1)
        self.syn_phases = {}  # 重ねる声（和音）ごとの合成位相
        self.expected = 2 * np.pi * self.bins * hop / n_fft
        self.freqs = self.bins * sr / n_fft
        self.level_in = 0.0
        self.level_out = 0.0
        self.detected_note = "-"
        self.detected_hz = 0.0
        self.carrier_note = "-"
        # 可視化用（対数間隔のバンド）
        edges = np.geomspace(80, min(12000, sr / 2 - 1), 49) / (sr / n_fft)
        self._band_edges = np.clip(edges.astype(int), 1, n_fft // 2)
        self.spectrum = np.zeros(48)

    # ---------- 解析系 ----------
    def _envelope(self, mag, lifter):
        """ケプストラム平滑化でスペクトル包絡を求める。"""
        logm = np.log(mag + 1e-9)
        cep = np.fft.irfft(logm)
        cep[lifter:-lifter] = 0.0
        return np.exp(np.fft.rfft(cep).real)

    def _detect_pitch(self, frame):
        """正規化自己相関（YIN風）による基本周波数推定。無声なら None。"""
        x = frame - frame.mean()
        n = len(x)
        fx = np.fft.rfft(x, 2 * n)
        ac = np.fft.irfft(fx * np.conj(fx))[:n]
        energy = ac[0]
        if energy < 1e-7:
            return None
        cum = np.cumsum(x ** 2)
        taus = np.arange(n)
        e_tail = cum[-1] - np.concatenate(([0.0], cum[:-1]))  # x[tau:] のエネルギー
        e_head = cum[n - 1 - taus]                             # x[:n-tau] のエネルギー
        d = e_head + e_tail - 2 * ac  # 差分関数
        lo = int(self.sr / 900)
        hi = min(int(self.sr / 70), n - 1)
        dd = d[1:hi + 1]
        cmnd = dd * np.arange(1, hi + 1) / np.maximum(np.cumsum(dd), 1e-12)
        idx = np.where(cmnd[lo - 1:] < 0.2)[0]
        if len(idx) == 0:
            return None
        tau = idx[0] + lo
        # 局所最小まで進める
        while tau + 1 < hi and cmnd[tau] < cmnd[tau - 1]:
            tau += 1
        # 放物線補間
        if 1 < tau < hi - 1:
            a, b, c = cmnd[tau - 2], cmnd[tau - 1], cmnd[tau]
            den = a - 2 * b + c
            off = 0.5 * (a - c) / den if abs(den) > 1e-12 else 0.0
        else:
            off = 0.0
        return self.sr / (tau + off)

    def _quantize(self, midi):
        p = self.params
        scale = SCALES[p["scale"]]
        base = int(np.floor(midi)) - 12
        best, bd = midi, 1e9
        for m in range(base, base + 25):
            if (m - p["key"]) % 12 in scale and abs(m - midi) < bd:
                best, bd = m, abs(m - midi)
        return float(best)

    def _source_shift(self, X, p):
        """声そのものの音程を変える（位相ボコーダー）。声の太さは包絡の伸縮で別に調整する。

        和音が選ばれていれば、高さの違う声を同時に作って重ねる。
        """
        mag = np.abs(X)
        phase = np.angle(X)
        dphi = phase - self.prev_phase - self.expected
        dphi = (dphi + np.pi) % (2 * np.pi) - np.pi
        true_adv = self.expected + dphi
        self.prev_phase = phase
        env = self._envelope(mag, 40)
        white = mag / (env + 1e-9)
        env_w = env
        if abs(p["formant"] - 1.0) > 1e-3:
            env_w = np.interp(self.bins / p["formant"], self.bins, env, right=0.0)
        n = len(mag)
        ivs = CHORDS[p["chord"]]
        Y = np.zeros(n, dtype=np.complex128)
        for iv in ivs:
            ratio = 2.0 ** ((p["shift"] + iv) / 12.0)
            j = np.round(self.bins * ratio).astype(int)
            ok = j < n
            new_white = np.zeros(n)
            np.add.at(new_white, j[ok], white[ok])
            adv = self.expected.copy()
            adv[j[ok]] = true_adv[ok] * ratio
            ph = self.syn_phases.get(iv)
            if ph is None:
                ph = np.zeros(n)
            ph = (ph + adv) % (2 * np.pi)
            self.syn_phases[iv] = ph
            Y += new_white * np.exp(1j * ph)
        for iv in list(self.syn_phases):
            if iv not in ivs:
                del self.syn_phases[iv]
        return Y * env_w / len(ivs) ** 0.5

    # ---------- 処理本体 ----------
    def process(self, x):
        """hop サンプルの入力を受け取り hop サンプルの出力を返す。"""
        p = self.params
        hop, n = self.hop, self.n_fft
        x = np.asarray(x, dtype=np.float64)
        self.in_buf = np.concatenate((self.in_buf[hop:], x))
        self.pitch_buf = np.concatenate((self.pitch_buf[hop:], x))
        rms = np.sqrt(np.mean(self.in_buf[-hop * 2:] ** 2) + 1e-12)
        self.level_in = rms

        # ゲート（無音時のノイズを出さない）
        open_ = 20 * np.log10(rms + 1e-12) > p["gate_db"]
        c = 1.0 - (1.0 - (0.5 if open_ else 0.08)) ** self._k
        self.gate_env += ((1.0 if open_ else 0.0) - self.gate_env) * c

        # ピッチ決定
        f0 = self._detect_pitch(self.pitch_buf) if open_ else None
        if f0 is not None:
            self.last_pitch = f0
            m = hz_to_midi(f0)
            self.detected_note = note_name(m)
            self.detected_hz = f0
        else:
            self.detected_note = "-"

        mode = normalize_mode(p["mode"])
        if mode == "ソース":
            self.carrier_note = note_name(hz_to_midi(f0) + p["shift"] + CHORDS[p["chord"]][0]) if f0 else "-"
        if mode == "シンセ":
            src = self.last_pitch if self.last_pitch else midi_to_hz(p["fixed_note"])
            target = self._quantize(hz_to_midi(src)) + p["shift"]
        else:
            target = float(p["fixed_note"] + p["shift"])
        if mode != "ソース":
            g = 1.0 - (p["glide"] * 0.95) ** self._k
            self.cur_midi += (target - self.cur_midi) * g
            self.carrier_note = note_name(self.cur_midi)

        X = np.fft.rfft(self.in_buf * self.win)
        if mode == "ソース":
            Y = self._source_shift(X, p)
        else:
            # キャリア生成
            car = np.zeros(hop)
            voices = []
            for iv in CHORDS[p["chord"]]:
                if p["wave"] == "スーパーソウ":
                    for k, det in enumerate((-0.12, 0.0, 0.12)):
                        voices.append((f"{iv}_{k}", self.cur_midi + iv + det, "ノコギリ波"))
                else:
                    voices.append((f"{iv}", self.cur_midi + iv, p["wave"]))
            for key, m, w in voices:
                osc = self.oscs.setdefault(key, Oscillator())
                car += osc.render(midi_to_hz(m), hop, self.sr, w)
            car /= max(1, len(voices)) ** 0.5
            unvoiced = f0 is None
            noise_amt = p["noise"] * (3.0 if unvoiced else 1.0)
            car += np.random.randn(hop) * noise_amt * 0.5
            self.car_buf = np.concatenate((self.car_buf[hop:], car))

            # スペクトル処理
            C = np.fft.rfft(self.car_buf * self.win)
            lif = int(p["lifter"])
            env_x = self._envelope(np.abs(X), lif)
            if abs(p["formant"] - 1.0) > 1e-3:  # フォルマント移動（声の太さ/細さ）
                env_x = np.interp(self.bins / p["formant"], self.bins, env_x, right=env_x[-1] * 0.0)
            env_c = self._envelope(np.abs(C), lif)
            Y = C / (env_c + 1e-9) * env_x

        if p.get("muffle", 0) > 0.01:  # こもり具合（ローパス）
            fc = 12000.0 * (500.0 / 12000.0) ** p["muffle"]
            Y = Y / (1.0 + (self.freqs / fc) ** 4)
        mag = np.abs(Y) * self.agc * self.gate_env
        e = self._band_edges
        cs = np.concatenate(([0.0], np.cumsum(mag)))
        bands = (cs[np.maximum(e[1:], e[:-1] + 1)] - cs[e[:-1]]) / np.maximum(e[1:] - e[:-1], 1)
        self.spectrum = 0.6 * self.spectrum + 0.4 * bands
        y = np.fft.irfft(Y) * self.win * self.ola_norm
        self.ola += y
        out = self.ola[:hop].copy()
        self.ola = np.concatenate((self.ola[hop:], np.zeros(hop)))

        # 自動ゲイン（入力と同程度の音量に揃える）
        orms = np.sqrt(np.mean(out ** 2) + 1e-12)
        if open_ and orms > 1e-6:
            target_g = np.clip(rms / orms, 0.1, 20.0)
            self.agc += (target_g - self.agc) * (1.0 - 0.95 ** self._k)
        wet = out * self.agc * self.gate_env

        dry = self.in_buf[:hop]  # OLA の遅延に合わせた原音
        y = (p["wet"] * wet + (1.0 - p["wet"]) * dry) * p["volume"]
        y = np.tanh(y * 1.2) / 1.2  # ソフトクリップ
        self.level_out = np.sqrt(np.mean(y ** 2) + 1e-12)
        return y.astype(np.float32)
