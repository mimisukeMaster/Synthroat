# Synthroat

[<img src="https://img.shields.io/badge/issues-welcome-green">](https://github.com/mimisukeMaster/Synthroat/issues)
[<img src="https://img.shields.io/badge/PRs-welcome-salmon?logo=git">](https://github.com/mimisukeMaster/Synthroat/pulls)
[![License: MIT](https://img.shields.io/badge/License-MIT-bb0000.svg)](https://opensource.org/licenses/MIT)
<img src="https://img.shields.io/badge/platform-Windows-0078D6?logo=windows&logoColor=white">
<img src="https://img.shields.io/github/repo-size/mimisukeMaster/Synthroat?logo=gitlfs&color=ff69b4">
[![Release](https://img.shields.io/github/v/release/mimisukeMaster/Synthroat?color=ef7a5f)](https://github.com/mimisukeMaster/Synthroat/releases/latest)

<img src="docs/screenshot.png">

Synthroatは、マイクで拾った声をリアルタイムでシンセサイザーの音色に変換するボイスチェンジャーです。

変換した声は仮想オーディオケーブルへ出力されるので、マイク入力を選べるアプリ（通話・配信・録音ソフトなど）でそのまま使えます。

### [⬇ Windows版をダウンロード（最新リリース）](https://github.com/mimisukeMaster/Synthroat/releases/latest)

## Features

- **プリセット**: オートチューン / トークボックス / ロボット / 8ビット / 合唱 / 宇宙人 / 匿名インタビュー / ヘリウム / 巨人 の9種類をワンクリックで切り替え。今の設定を自分のプリセットとして保存することもできます。
- **3つの方式**: 声そのものの音程や太さを変える「ソース」、声の音程に合わせてシンセが鳴る「シンセ」、決まった音程でシンセが鳴る「一定」を切り替えられます。
- **細かい調整**: ピッチ移動・声の太さ・子音の明瞭さ・エフェクト量など、すべてのパラメーターを1画面で数値を見ながら調整できます。
- **ほかのアプリで使える**: 変換した声を仮想オーディオケーブル（VB-CABLE）に送り、通話・配信・録音ソフトなどのマイクとして使えます。
- **自分の声を確認**: 変換後の声を、PCのスピーカーやヘッドホンで同時に聞けます。

## How it works

```
[マイク] ─→ [Synthroat] ─────────────→ [CABLE Input] ═(仮想ケーブル)═ [CABLE Output] ─→ [通話・配信アプリ]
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

### Requirements
- Windows 10 / 11（64bit）
- [VB-CABLE Virtual Audio Device](https://vb-audio.com/Cable/)（無料）

### 1. Install VB-CABLE

[VB-AUDIOの公式サイト](https://vb-audio.com/Cable/)からVB-CABLEをダウンロードし、zipを展開して`VBCABLE_Setup_x64.exe`を**管理者として実行**→「Install Driver」を押します。インストール後、PCを再起動してください。

### 2. Install Synthroat

[Releases](https://github.com/mimisukeMaster/Synthroat/releases/latest)から`Synthroat-Setup-x.y.z.exe`をダウンロードして実行します。インストールが終わるとスタートメニューに「Synthroat」が追加されます。アンインストールは Windows の「設定」→「アプリ」から行えます。

インストールせずに使いたい場合は、`Synthroat-x.y.z-windows-portable.zip`を展開して`Synthroat.exe`を起動してください。

> [!NOTE]
> コード署名をしていないため、初回起動時に「Windows によって PC が保護されました」という画面が出ることがあります。その場合は「詳細情報」→「実行」で起動できます。

### 3. First launch

起動したら、右上の「接続設定」で次のように選びます（初回のみ）。

| 項目 | 設定 |
| --- | --- |
| マイク | 普段使っているマイク |
| 送信先 | `CABLE Input (VB-Audio Virtual Cable)`（自動で選ばれます） |
| 自分の声を聞く | 最初はPCの既定のスピーカーが選ばれます。ノートPCのマイクと組み合わせると音がループするので、その場合はヘッドホンか「聞かない」を選んでください |

あとは「ON / OFF」ボタンを押して（赤いランプが点灯）、プリセットを選ぶだけです。

### 4. Example: Discord のボイスチャットで使う

マイク入力を選べるアプリであれば、入力デバイスを`CABLE Output (VB-Audio Virtual Cable)`にするだけで使えます。ここでは例として Discord での設定を紹介します。

ユーザー設定 → 音声・ビデオ で以下のように設定します。

- 入力デバイス：`CABLE Output (VB-Audio Virtual Cable)`
- ノイズ抑制：なし
- エコー除去・自動ゲイン調整：オフ

Discordの音声処理が有効だとシンセ音がノイズとして削られてしまうため、オフにすることを推奨します。

## Controls

| 項目 | 内容 |
| --- | --- |
| 方式 | 「ソース」は声そのものの音程と太さを変えます。「シンセ」は話す音程にシンセが付いてきます。「一定」は決まった音程でシンセが鳴る、抑揚のないロボット声になります |
| キー / スケール | 「シンセ」のとき、音程をこの音階の音にそろえます |
| 固定ピッチ | 「一定」のときに鳴らす音です |
| 波形・和音 | シンセの音色と、重ねる和音です。「厚いノコギリ波」は少しずつ音程をずらしたノコギリ波を3本重ねた、厚みのある音です。和音は「ソース」でも使え、高さの違う声を重ねられます |
| ピッチ移動 | 音程を半音単位で上下します（±12で1オクターブ）。「ソース」では声そのものの音程が変わります |
| 音程の切り替わり | 音程が変わるときの速さ。「すぐ」にするとケロケロした感じが強くなります |
| 声の太さ | 左にすると太く、右にすると細い声になります |
| 子音の明瞭さ | 上げるとサ行・タ行などが聞き取りやすくなります |
| 元の声の残り具合 | 上げると元の声の特徴が残り、下げるとよりシンセらしくなります |
| エフェクト量 | 0%で原音、100%で完全にシンセの声になります |
| こもり具合 | 上げると電話越しのような、こもった声になります |
| 雑音カット | この音量より小さい音を消します。話していないときに周りの音を拾う場合に上げます |
| 出力音量 | 相手に送る音量です |

方式によって使わない設定は、グレーになって操作できなくなります。

### Presets

プリセットを押すと、方式を含めたすべての音の設定がそのプリセットの値に切り替わります。そこから先は自由に調整できます。

- 並びの最後にある「＋」を押すと、今の設定に名前を付けて自分のプリセットとして保存できます。
- 自分のプリセットの横にある「⋮」から、今の設定での上書き保存と削除ができます。
- 出力音量・聞く音量・デバイスの選択はプリセットに含まれません。
- 自分のプリセットは`%APPDATA%\Synthroat\presets.json`に保存されます。

スライダーはドラッグのほか、マウスホイール（Shift で大きく）や矢印キーでも動かせます。ダブルクリックで初期値に戻ります。設定は終了時に`%APPDATA%\Synthroat\settings.json`へ保存され、次回起動時に復元されます。

## Directory
```
Synthroat
│  main.py            エントリーポイント
│  requirements.txt
├─ synthroat
│  │  dsp.py          ボコーダー・ピッチ検出・オシレーター
│  │  engine.py       オーディオ入出力（sounddevice）
│  │  ui.py           メインウィンドウと接続設定
│  │  widgets.py      ON/OFFボタン・フェーダー・表示窓などの部品
│  │  theme.py        配色とスタイルシート
│  │  presets.py      プリセットと初期値
│  └─ assets
├─ packaging          インストーラー（Inno Setup）とリリースノート
├─ scripts            開発用のセットアップ・起動スクリプト
└─ .github/workflows  リリース用のビルド（GitHub Actions）
```

## Troubleshooting

- **開始時にエラーが出る**：通常は`Windows WASAPI`で開けなかった場合に自動で`MME`に切り替えます。それでも出るときは、「接続設定」で3つのデバイスを名前の後ろが同じもの（例：すべて`MME`）にそろえてください。
- **相手に聞こえない**：使っているアプリの入力デバイスが`CABLE Output`になっているか、話したときに表示窓のメーターが動くかを確認してください。
- **遅延が気になる**：「接続設定」の「遅延」を「低遅延」にし、デバイスを`Windows WASAPI`のものにしてください（どちらも初期設定）。
- **音が途切れる・プチプチ鳴る**：「接続設定」の「遅延」を「標準」にしてください。
- **言葉が聞き取りにくい**：「子音の明瞭さ」「元の声の残り具合」を上げるか、「エフェクト量」を少し下げてください。

## Development

ソースから動かす場合の手順です。

```cmd
git clone https://github.com/mimisukeMaster/Synthroat.git
cd Synthroat
scripts\setup-dev.bat
scripts\run-dev.bat
```

`setup-dev.bat`は、PCに入っているPythonを足がかりに[uv](https://github.com/astral-sh/uv)を用意し、スタンドアロンのPython 3.12と依存関係をリポジトリ内（`.tools`・`.python`・`.venv`）にインストールします。PC本体のPython環境には何も追加されません。

初回は`run-dev.bat`だけを実行しても、自動でセットアップしてから起動します。`setup-dev.bat`をもう一度実行しても、既存の`.venv`はそのまま使い、パッケージの更新だけを行います（作り直す場合は`scripts\setup-dev.bat --clean`）。

`run-dev.bat`で起動すると開発者モード（タイトルに「開発者モード」と表示）になり、標準プリセットにも ⋮ が付きます。⋮ の「上書き保存（presets.py）」で、いまの設定がそのプリセットの値として`synthroat/presets.py`に書き込まれます。配布版の`Synthroat.exe`では開発者モードになりません。

### Release

1. `synthroat/__init__.py`の`__version__`を更新してコミットします。
2. GitHubの「Releases」→「Draft a new release」で、同じ番号のタグ（例：`v1.0.0`）を作ってリリースを公開します。
3. GitHub Actionsが`Synthroat.exe`とインストーラーをビルドし、そのリリースに添付します（数分かかります）。

## Roadmap

  - [x] リアルタイム処理
      - [x] FFTボコーダー（ケプストラムによる包絡抽出）
      - [x] YIN法によるピッチ検出とスケール吸着
      - [x] 帯域制限オシレーター（PolyBLEP）・和音・厚いノコギリ波（スーパーソウ）
  - [x] ボイスチャット連携
      - [x] VB-CABLEへの出力とモニター出力
  - [x] UI
      - [x] PySide6によるデスクトップUI・プリセット（自作プリセットの保存）
      - [x] 声そのものの音程を変える「ソース」方式（位相ボコーダー）
  - [x] 配布
      - [x] Windows用インストーラーとポータブル版（GitHub Releases）
  - [ ] ブラッシュアップ
      - [ ] グローバルホットキーでのON/OFF切り替え
      - [ ] macOS対応
      - etc...

## Author

みみすけ名人 mimisukeMaster

![portfolio](https://img.shields.io/badge/PORTFOLIO-0066b4)
[![X](https://img.shields.io/badge/X-000?logo=x)](https://x.com/mimisukeMaster)
[![ArtStation](https://img.shields.io/badge/ArtStation-333?logo=artstation&logoColor=13aff0)](https://www.artstation.com/mimisukemaster)

## License

This project is licensed under the MIT License - see the [LICENSE](/LICENSE) file for details.
