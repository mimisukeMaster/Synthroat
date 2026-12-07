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

- **Real-time Vocoder**: 声のスペクトル包絡（母音・子音の特徴）をFFTで抽出し、シンセ波形に移し替えることで「シンセがしゃべる」声を生成。
- **Pitch Tracking**: 声の高さをYIN法で検出し、指定したキー・スケールに吸着させるオートチューン風モードと、一定ピッチで鳴らすロボットモードを搭載。
- **Synth Engine**: ノコギリ波・矩形波・スーパーソウの3波形と、オクターブ・パワーコード・メジャー等の和音に対応。
- **Formant Control**: フォルマント移動による声の太さの調整、ノイズ成分による子音の明瞭さの調整、ノイズゲートを搭載。
- **Voice Chat Ready**: VB-CABLEへの出力とヘッドホンへのモニター出力を同時に行い、Discord等の入力デバイスとして利用可能。
- **Presets**: Auto Synth / Talkbox / Robot / Deep Bot / Neon High / Power の6種類をワンクリックで切り替え。

## How it works

```
[マイク] ─→ [Synthroat] ─────────────→ [CABLE Input] ═(仮想ケーブル)═ [CABLE Output] ─→ [Discord]
              │ ① 声のピッチを検出してスケールに吸着
              │ ② シンセ波形（キャリア）を生成
              │ ③ 声のスペクトル包絡をキャリアに乗せる
              └─→ [ヘッドホン]（モニター・任意）
```

処理はブロック長256サンプル（48kHzで約5ms）、FFT長1024のオーバーラップ加算で行っています。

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

起動したら、デバイスを次のように設定して中央の電源ボタンを押します。

| 項目 | 設定 |
| --- | --- |
| マイク | 普段使っているマイク |
| 送信先 | `CABLE Input (VB-Audio Virtual Cable)`（自動選択されます） |
| モニター | 自分の声を確認したいときのみ**ヘッドホン**を選択（スピーカーだとハウリングします） |

### 5. Discord Settings

ユーザー設定 → 音声・ビデオ で以下のように設定します。

- 入力デバイス：`CABLE Output (VB-Audio Virtual Cable)`
- ノイズ抑制：なし
- エコー除去・自動ゲイン調整：オフ

Discordの音声処理が有効だとシンセ音がノイズとして削られてしまうため、オフにすることを推奨します。

## Parameters

| パラメーター | 内容 |
| --- | --- |
| ピッチ追従 / 固定ピッチ | 声の音程に合わせて動く（オートチューン風）か、一定の高さで鳴らす（ロボット）か |
| Saw / Square / Supersaw | キャリアの波形。Supersawはデチューンした3本のノコギリ波で厚みが出る |
| 和音 | キャリアに重ねる和音。トークボックス風にするならメジャー |
| キー / スケール | ピッチ追従時に音程を吸着させる音階 |
| ピッチ移動 | 半音単位で上下（+12で1オクターブ上） |
| グライド | 音程変化のなめらかさ。0にすると段階的に切り替わる |
| 声の太さ | フォルマント移動。1より小さいと太く、大きいと細くなる |
| 子音の明瞭さ | キャリアに混ぜるノイズの量。上げるとサ行などが聞き取りやすくなる |
| 包絡の解像度 | ケプストラムのリフタ次数。上げると元の声の特徴が残る |
| ノイズゲート | この音量以下を無音にするしきい値 |

設定は終了時に`settings.json`へ保存され、次回起動時に復元されます。

## Directory
```
Synthroat
│  main.py            エントリーポイント
│  requirements.txt
│  setup.bat / run.bat
└─ synthroat
   │  dsp.py          ボコーダー・ピッチ検出・オシレーター
   │  engine.py       オーディオ入出力（sounddevice）
   │  ui.py           メインウィンドウ
   │  widgets.py      電源ボタン・メーター・スペクトラム等の自前描画ウィジェット
   │  theme.py        配色とスタイルシート
   │  presets.py      プリセットと初期値
   └─ assets
```

## Troubleshooting

- **開始時にエラーが出る**：マイク・送信先・モニターを同じ種類のデバイス（例：すべて`MME`）にそろえてください。
- **相手に聞こえない**：Discordの入力デバイスが`CABLE Output`になっているか、OUTメーターが振れているかを確認してください。
- **遅延が気になる**：`Windows WASAPI`のデバイス同士にすると短くなる場合があります。
- **声が聞き取りにくい**：「子音の明瞭さ」「包絡の解像度」を上げるか、「エフェクト量」を少し下げてください。

## Roadmap

  - [x] リアルタイム処理
      - [x] FFTボコーダー（ケプストラムによる包絡抽出）
      - [x] YIN法によるピッチ検出とスケール吸着
      - [x] 帯域制限オシレーター（PolyBLEP）・和音・スーパーソウ
  - [x] ボイスチャット連携
      - [x] VB-CABLEへの出力とモニター出力
  - [x] UI
      - [x] PySide6によるデスクトップUI・プリセット・スペクトラム表示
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
