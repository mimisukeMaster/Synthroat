"""プリセットと初期値。"""
from .dsp import MODES

DEFAULTS = dict(
    mode=MODES[0], wave="ノコギリ波", chord="なし（単音）", key=0,
    scale="クロマチック（全12音）", shift=0, fixed_note=50, glide=0.15,
    formant=1.0, noise=0.15, lifter=40, wet=1.0, gate_db=-50, volume=1.0, monitor=0.8,
)

# (表示名, 説明, パラメーター)
PRESETS = [
    ("Auto Synth", "声の音程に追従する",
     dict(mode=MODES[0], wave="ノコギリ波", chord="なし（単音）", shift=0, glide=0.15,
          formant=1.0, noise=0.15, wet=1.0, scale="クロマチック（全12音）")),
    ("Talkbox", "和音で歌うトークボックス",
     dict(mode=MODES[0], wave="スーパーソウ", chord="メジャー", shift=0, glide=0.3,
          formant=1.0, noise=0.12, wet=1.0, scale="メジャー")),
    ("Robot", "抑揚のないロボ声",
     dict(mode=MODES[1], wave="矩形波", chord="なし（単音）", shift=0, fixed_note=50,
          glide=0.0, formant=1.0, noise=0.1, wet=1.0)),
    ("Deep Bot", "重低音のロボ声",
     dict(mode=MODES[1], wave="ノコギリ波", chord="オクターブ", shift=0, fixed_note=40,
          glide=0.0, formant=0.85, noise=0.1, wet=1.0)),
    ("Neon High", "明るく細い高音",
     dict(mode=MODES[0], wave="スーパーソウ", chord="オクターブ", shift=12, glide=0.2,
          formant=1.2, noise=0.15, wet=1.0, scale="ペンタトニック")),
    ("Power", "パワーコードで太く",
     dict(mode=MODES[0], wave="ノコギリ波", chord="パワーコード", shift=-12, glide=0.1,
          formant=0.9, noise=0.12, wet=1.0, volume=1.4, scale="マイナー")),
]
