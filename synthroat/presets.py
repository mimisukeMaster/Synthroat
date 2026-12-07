"""プリセットと初期値。"""
from .dsp import MODES

DEFAULTS = dict(
    mode=MODES[0], wave="ノコギリ波", chord="なし（単音）", key=0,
    scale="クロマチック（全12音）", shift=0, fixed_note=50, glide=0.15,
    formant=1.0, noise=0.15, lifter=40, wet=1.0, gate_db=-50, volume=1.0, monitor=0.8,
)

# (表示名, パラメーター)
PRESETS = [
    ("オートチューン", dict(mode=MODES[0], wave="ノコギリ波", chord="なし（単音）", shift=0, glide=0.15,
                          formant=1.0, noise=0.15, wet=1.0, scale="クロマチック（全12音）")),
    ("トークボックス", dict(mode=MODES[0], wave="スーパーソウ", chord="メジャー", shift=0, glide=0.3,
                          formant=1.0, noise=0.12, wet=1.0, scale="メジャー")),
    ("ロボット", dict(mode=MODES[1], wave="矩形波", chord="なし（単音）", shift=0, fixed_note=50,
                     glide=0.0, formant=1.0, noise=0.1, wet=1.0)),
    ("低音ロボット", dict(mode=MODES[1], wave="ノコギリ波", chord="オクターブ", shift=0, fixed_note=40,
                        glide=0.0, formant=0.85, noise=0.1, wet=1.0)),
    ("高音シンセ", dict(mode=MODES[0], wave="スーパーソウ", chord="オクターブ", shift=12, glide=0.2,
                       formant=1.2, noise=0.15, wet=1.0, scale="ペンタトニック")),
    ("パワーコード", dict(mode=MODES[0], wave="ノコギリ波", chord="パワーコード", shift=-12, glide=0.1,
                        formant=0.9, noise=0.12, wet=1.0, volume=1.4, scale="マイナー")),
]
