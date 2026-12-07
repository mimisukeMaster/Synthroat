# Synthroat

[<img src="https://img.shields.io/badge/issues-welcome-green">](https://github.com/mimisukeMaster/Synthroat/issues)
[<img src="https://img.shields.io/badge/PRs-welcome-salmon?logo=git">](https://github.com/mimisukeMaster/Synthroat/pulls)
[![License: MIT](https://img.shields.io/badge/License-MIT-bb0000.svg)](https://opensource.org/licenses/MIT)
<img src="https://img.shields.io/badge/platform-Windows-0078D6?logo=windows&logoColor=white">
<img src="https://img.shields.io/github/repo-size/mimisukeMaster/Synthroat?logo=gitlfs&color=ff69b4">

<img src="docs/screenshot.png">

Synthroatは、マイクで拾った声をリアルタイムでシンセサイザーの音色に変換するボイスチェンジャーです。

変換した音声は仮想オーディオケーブルへ出力されるため、DiscordなどのボイスチャットでそのままVCの相手に届けることができます。

## Features

- **声のタイプ**: オートチューン / トークボックス / ロボット / 低音ロボット / 高音シンセ / パワーコード の6種類をワンクリックで切り替え。
- **細かい調整**: ピッチ移動・声の太さ・子音の明瞭さ・エフェクト量など、すべてのパラメーターを1画面で数値を見ながら調整できます。
- **ボイスチャットで使える**: 変換した声を仮想オーディオケーブル（VB-CABLE）に送り、Discordなどのマイクとして使えます。
- **自分の声を確認**: 変換後の声を、PCのスピーカーやヘッドホンで同時に聞けます。

## How it works

```
[マイク] ─→ [Synthroat] ─────────────→ [CABLE Input] ═(仮想ケーブル)═ [CABLE Output] ─→ [Discord]
              │ ① 声の音程を読み取る
              │ ② その音程でシンセの音を鳴らす
              │ ③ 母音・子音の響きをシンセの音に移す
              └─→ [ヘッドホン]（モニター・任意）
```

技術的には、FFTによるボコーダー（ケプストラムで声の響きを取り出し、シンセ波形に乗せる）と、YIN法による音程検出で動いています。処理単位は256サンプル（48kHzで約5ms）です。

## Tech Stack

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Qt](https://img.shields.io/badge/PySide6_(Qt)-41CD52?logo=qt&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?logo=numpy&logoColor=white)
![PortAudio](https://img.shields.io/badge/sounddevice_(PortAudio)-555555)
![uv](https://img.shields.io/badge/uv-DE5FE9?logo=uv&logoColor=white)
![VB-CABLE](https://img.shields.io/badge/VB--CABLE-2B2B2B)

## Getting Started

Windowsでのセットアップ手順です。

### Requirements
- Windows 10 / 11
- Python (3.10+、セットアップの足がかりとしてのみ使用)
- [VB-CABLE Virtual Audio Device](https://vb-audio.com/Cable/)（無料）

### 1. Clone the repository
```bash
git clone https://github.com/mimisukeMaster/Synthroat.git
cd Synthroat
```

### 2. Install VB-CABLE

[VB-AUDIOの公式サイト](https://vb-audio.com/Cable/)からVB-CABLEをダウンロードし、zipを展開して`VBCABLE_Setup_x64.exe`を**管理者として実行**→「Install Driver」を押します。インストール後、PCを再起動してください。

### 3. Setup

`setup.bat`をダブルクリックします。PCに入っているPython（python.org版・Anaconda版のどちらでも可）を足がかりに[uv](https://github.com/astral-sh/uv)を用意し、スタンドアロンのPython 3.12と依存関係をすべてリポジトリ内にインストールします。

```
Synthroat
├─ .tools      uv 本体
├─ .python     スタンドアロンの Python 3.12
└─ .venv       アプリ用の仮想環境
```

PC本体のPython環境には何も追加されません。Anacondaに同梱されているPythonは古いMSVCランタイムを読み込むため、新しいPySide6が起動できないことがあります。そのため、アプリ用の環境には専用のPythonを使います。

手動で行う場合は以下の通りです。

```cmd
python -m venv .tools
.tools\Scripts\pip install uv
set UV_PYTHON_INSTALL_DIR=%CD%\.python
.tools\Scripts\uv venv .venv --python 3.12 --python-preference only-managed
.tools\Scripts\uv pip install --python .venv\Scripts\python.exe -r requirements.txt
```

### 4. Run

`run.bat`をダブルクリックするか、以下を実行します。

```cmd
.venv\Scripts\python main.py
```

起動したら、右上の「⚙ 音声の設定」で次のように選びます（初回のみ）。

| 項目 | 設定 |
| --- | --- |
| マイク | 普段使っているマイク |
| 送信先 | `CABLE Input (VB-Audio Virtual Cable)`（自動で選ばれます） |
| 自分の声を聞く | 最初はPCの既定のスピーカーが選ばれます。ノートPCのマイクと組み合わせると音がループするので、その場合はヘッドホンか「聞かない」を選んでください |

あとは「ON / OFF」を押して、声のタイプを選ぶだけです。

### 5. Discord Settings

ユーザー設定 → 音声・ビデオ で以下のように設定します。

- 入力デバイス：`CABLE Output (VB-Audio Virtual Cable)`
- ノイズ抑制：なし
- エコー除去・自動ゲイン調整：オフ

Discordの音声処理が有効だとシンセ音がノイズとして削られてしまうため、オフにすることを推奨します。

## Controls

| 項目 | 内容 |
| --- | --- |
| 音程の決め方 | 「声に合わせる」は話す音程にシンセが付いてきます。「一定の高さ」は抑揚のないロボット声になります |
| キー / スケール | 「声に合わせる」のとき、音程をこの音階の音にそろえます |
| 固定ピッチ | 「一定の高さ」のときに鳴らす音です |
| 波形・和音 | シンセの音色と、重ねる和音です |
| ピッチ移動 | シンセの音程を半音単位で上下します（±12で1オクターブ） |
| 音程の切り替わり | 音程が変わるときの速さ。「すぐ」にするとケロケロした感じが強くなります |
| 声の太さ | 左にすると太く、右にすると細い声になります |
| 子音の明瞭さ | 上げるとサ行・タ行などが聞き取りやすくなります |
| 元の声の残り具合 | 上げると元の声の特徴が残り、下げるとよりシンセらしくなります |
| エフェクト量 | 0%で原音、100%で完全にシンセの声になります |
| ノイズゲート | この音量より小さい音を消します。話していないときに周りの音を拾う場合に上げます |
| 出力音量 | 相手に送る音量です |

スライダーはドラッグのほか、マウスホイール（Shift で大きく）や矢印キーでも動かせます。ダブルクリックで初期値に戻ります。設定は終了時に`settings.json`へ保存され、次回起動時に復元されます。

## Directory
```
Synthroat
│  main.py            エントリーポイント
│  requirements.txt
│  setup.bat / run.bat
└─ synthroat
   │  dsp.py          ボコーダー・ピッチ検出・オシレーター
   │  engine.py       オーディオ入出力（sounddevice）
   │  ui.py           メインウィンドウと設定画面
   │  widgets.py      電源ボタン・スライダー等の部品
   │  theme.py        配色とスタイルシート
   │  presets.py      プリセットと初期値
   └─ assets
```

## Troubleshooting

- **開始時にエラーが出る**：「音声の設定」で、3つのデバイスを名前の後ろが同じもの（例：すべて`MME`）にそろえてください。
- **相手に聞こえない**：Discordの入力デバイスが`CABLE Output`になっているか、話したときに表示窓のメーターが動くかを確認してください。
- **遅延が気になる**：`Windows WASAPI`のデバイス同士にすると短くなる場合があります。
- **言葉が聞き取りにくい**：「子音の明瞭さ」「元の声の残り具合」を上げるか、「エフェクト量」を少し下げてください。

## Roadmap

  - [x] リアルタイム処理
      - [x] FFTボコーダー（ケプストラムによる包絡抽出）
      - [x] YIN法によるピッチ検出とスケール吸着
      - [x] 帯域制限オシレーター（PolyBLEP）・和音・スーパーソウ
  - [x] ボイスチャット連携
      - [x] VB-CABLEへの出力とモニター出力
  - [x] UI
      - [x] PySide6によるデスクトップUI・プリセット
  - [ ] ブラッシュアップ
      - [ ] グローバルホットキーでのON/OFF切り替え
      - [ ] ユーザープリセットの保存
      - [ ] macOS対応
      - etc...

## Author

みみすけ名人 mimisukeMaster

![portfolio](https://img.shields.io/badge/PORTFOLIO-0066b4)
[![X](https://img.shields.io/badge/X-000?logo=x)](https://x.com/mimisukeMaster)
[![ArtStation](https://img.shields.io/badge/ArtStation-333?logo=artstation&logoColor=13aff0)](https://www.artstation.com/mimisukemaster)

## License

This project is licensed under the MIT License - see the [LICENSE](/LICENSE) file for details.
