"""プリセット（標準と自作）と初期値。"""
import json
import os

DEFAULTS = dict(
    mode="シンセ", wave="ノコギリ波", chord="なし（単音）", key=0,
    scale="クロマチック（全12音）", shift=0, fixed_note=50, glide=0.15,
    formant=1.0, noise=0.15, lifter=40, wet=1.0, gate_db=-50, muffle=0.0,
    volume=1.0, monitor=0.8,
)

# プリセットに保存する項目（出力音量・聞く音量・デバイスは含めない）
PRESET_KEYS = ["mode", "wave", "chord", "key", "scale", "shift", "fixed_note", "glide",
               "formant", "noise", "lifter", "wet", "gate_db", "muffle"]


def _p(**kw):
    """初期値を土台に、指定した項目だけ変えたプリセットを作る。"""
    d = {k: DEFAULTS[k] for k in PRESET_KEYS}
    d.update(kw)
    return d


# (表示名, パラメーター)
PRESETS = [
    ("オートチューン", _p(mode="シンセ", glide=0.15)),
    ("トークボックス", _p(mode="シンセ", wave="スーパーソウ", chord="メジャー", scale="メジャー",
                       glide=0.3, noise=0.12, muffle=0.15)),
    ("ロボット", _p(mode="一定", wave="矩形波", fixed_note=50, glide=0.0, noise=0.1, lifter=30)),
    ("8ビット", _p(mode="シンセ", wave="矩形波", scale="ペンタトニック", shift=12, glide=0.0,
                 formant=1.15, noise=0.08, lifter=25)),
    ("合唱", _p(mode="シンセ", wave="スーパーソウ", chord="パワーコード", scale="マイナー", shift=-12,
              glide=0.25, formant=0.9, noise=0.12, lifter=45)),
    ("宇宙人", _p(mode="シンセ", chord="sus4", shift=7, glide=0.7, formant=1.4, noise=0.2, lifter=30)),
    ("匿名インタビュー", _p(mode="ソース", shift=-6, chord="オクターブ", formant=1.25, muffle=0.3)),
    ("ヘリウム", _p(mode="ソース", shift=12, formant=1.5)),
    ("巨人", _p(mode="ソース", shift=-12, formant=0.75, muffle=0.2)),
]
BUILTIN_NAMES = {n for n, _ in PRESETS}


def user_presets_path(settings_dir):
    return os.path.join(settings_dir, "presets.json")


def load_user_presets(path):
    """[(名前, パラメーター)] を返す。壊れていたら空にする。"""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return [(d["name"], {k: d["params"][k] for k in PRESET_KEYS if k in d["params"]})
                for d in data if d.get("name")]
    except Exception:
        return []


def save_user_presets(path, presets):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump([{"name": n, "params": p} for n, p in presets], f, ensure_ascii=False, indent=2)
