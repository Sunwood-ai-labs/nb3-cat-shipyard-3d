<p align="center">
  <img src="assets/readme/header.png" alt="猫が働く造船工房と、赤い船の3D進水デモ">
</p>

<h1 align="center">🐈 猫の造船工房を3Dに</h1>

<p align="center">Nano Banana 3 の1枚絵から、少し回せる Three.js のジオラマを作る実験です。猫の造船工房と折り紙の箱庭を収録しています。</p>

<p align="center">
  <a href="https://github.com/Sunwood-ai-labs/nb3-cat-shipyard-3d/actions/workflows/ci.yml"><img src="https://github.com/Sunwood-ai-labs/nb3-cat-shipyard-3d/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI の状態"></a>
  <a href="https://github.com/Sunwood-ai-labs/nb3-cat-shipyard-3d/blob/main/LICENSE"><img src="https://img.shields.io/github/license/Sunwood-ai-labs/nb3-cat-shipyard-3d" alt="MIT License"></a>
</p>

<p align="center">
  <a href="https://sunwood-ai-labs.github.io/nb3-cat-shipyard-3d/"><img src="https://img.shields.io/badge/デモ-開く-496b55?logo=three.js&logoColor=white" alt="公開デモを開く"></a>
  <a href="README.ja.md"><img src="https://img.shields.io/badge/日本語-日本語版-6b4637" alt="日本語版 README"></a>
  <a href="README.md"><img src="https://img.shields.io/badge/English-English-6b4637" alt="English README"></a>
</p>

## 🎬 デモ

[デモ](https://sunwood-ai-labs.github.io/nb3-cat-shipyard-3d/)を開き、画面上部で「猫の造船工房」と「折り庭の朝」を切り替えられます。各シーンの15秒のアニメーションは自動で流れます。ドラッグで少し視点を回したり、タイムラインで好きな場面に戻ったりできます。

初回の読み込みは猫の造船工房が **約40 MB**、折り庭の朝が **約44 MB** です。選んだシーンだけを読み込みます。通信が遅い場合や通信量が気になる場合は、Wi-Fi で開き、進捗バーが埋まるまでお待ちください。

### 🐈 猫の造船工房

1枚の工房イラストを浅い立体にしました。

**15秒の流れ:** 木くずが集まって工房が組み上がり、カメラが寄ります。赤い船がレールを滑って扉の向こうの港へ進水し、夕暮れになるとランタンが灯ります。最後は猫たちが船を見送ります。

#### 🖥️ デスクトップ

![猫の造船工房デモのデスクトップ画面](assets/readme/demo-desktop.png)

#### 📱 モバイル

<p align="center">
  <img src="assets/readme/demo-mobile.png" width="300" alt="猫の造船工房デモのモバイル画面">
</p>

[造船工房の15秒動画を見る](media/launch.mp4)

### 🕊️ 折り庭の朝

紙の断片が集まり、折った草や石の段丘、遠くの山がある箱庭になります。赤い折り鶴が飛び立ち、庭は朝から夕暮れ、夜へと移ります。[折り庭のデモ](https://sunwood-ai-labs.github.io/nb3-cat-shipyard-3d/?scene=origami)では「朝」「夕」「夜」で時間帯を固定でき、「自動」でアニメーションに沿って切り替わります。

夜は同じ構図で描き替えた2枚の画像を使います。元の深度と法線を流用し、紙の面の向きに合わせてシェーダーで月光と提灯の光を当てます。[折り紙の制作メモ](prompts/origami/README.md)に元の素材と鶴の切り出し方を、[夜素材のプロンプト](prompts/origami/5-night.md)に追加画像の作り方をまとめています。夜素材の生成費は2枚で約 $0.10（概算）です。

夕暮れからは54匹の蛍が庭を漂い、一匹ずつ違う間隔で明滅します。位置と明滅は固定シードとタイムライン上の時刻で決まるので、同じ時間帯の設定で同じ場面に戻ると、同じ動きが再現されます。

#### 🖥️ デスクトップ

![折り庭の朝のデスクトップ画面](assets/readme/origami/demo-desktop.png)

#### 📱 モバイル

<p align="center">
  <img src="assets/readme/origami/demo-mobile.png" width="300" alt="折り庭の朝のモバイル画面">
</p>

[![朝・夕・夜の動画ポスター](media/origami-night-v4-poster.jpg)](media/origami-night-v4.mp4)

[朝 → 夕 → 夜の動画を見る（v4）](media/origami-night-v4.mp4)

[![夜だけ版の動画ポスター](media/origami-night-only-v3-13s.png)](media/origami-night-only-v3.mp4)

[夜だけ版の動画を見る（v3）](media/origami-night-only-v3.mp4)

## 🧩 画像から3Dへ

造船工房では、[prompts/](prompts/) にある4本のプロンプトで、色の画像、深度マップ、法線マップ、背景画像を生成します。背景画像用の深度にも同じ深度プロンプトを使います。ビルド時に虹色の深度を形状へ戻し、色の画像と背景を Three.js で組み合わせます。

```text
Nano Banana 3: 色の画像 + 深度 + 法線 + 背景
                         ↓
             Python ビルド → docs/data/
                         ↓
          Three.js のデモ → GitHub Pages
```

法線マップはランタンの光の表現に使います。画像と深度から3Dにする遊びのきっかけは[かぶまるさんの投稿](https://x.com/kabumaru555/status/2131043980486004759)です。題材と演出はこのリポジトリ用に作りました。

## 🛠️ ビルドと録画

リポジトリのルートで、Python 3.10 以上と [uv](https://docs.astral.sh/uv/) を使ってデモ用データを作ります。

```bash
uv run --with numpy --with pillow python tools/build.py --scene cat
uv run --with numpy --with pillow python tools/build.py --scene origami
```

造船工房は `assets/source/` から `docs/data/` に、折り庭は `assets/origami/source/` から `docs/data/origami/` に出力します。デモはローカルのWebサーバーまたは GitHub Pages から開いてください。公開先は <https://sunwood-ai-labs.github.io/nb3-cat-shipyard-3d/> です。

15秒の進水動画を録る場合は、Playwright を使えるようにし、Chrome と FFmpeg を `PATH` に通してから実行します。

```bash
uv run --with playwright python tools/record.py --scene cat
uv run --with playwright python tools/record.py --scene origami --shots
```

造船工房の動画は `media/launch.mp4` に出力されます。折り庭の撮影コマンドは、デスクトップとモバイルの画面写真を `assets/readme/origami/` に出力します。CI では README の構成、Python の構文、折り庭の素材とプロンプトの有無を確認し、生成済みメッシュのサイズをマニフェストと照合します。メッシュの再生成とブラウザーでの再生は手動で確認します。

ローカルでも `python scripts/check.py` を実行すると、README と Python の軽量チェックをまとめて実行できます。

## 🧭 ファイル構成

```text
assets/source/          猫の造船工房の素材
assets/origami/source/  折り庭の朝の素材
prompts/                造船工房のプロンプト
prompts/origami/        折り庭のプロンプトと制作メモ
tools/           デモ用データのビルドと録画
docs/            Three.js のデモと生成データ
media/           デモ動画とポスター
skills/          Nano Banana 3 のジオラマ制作手順
```

Claude Code と Codex で手順を再現するための[スキル](skills/nano-banana-3d-diorama/SKILL.md)も用意しています。

## ⚠️ できること・できないこと

どちらも1方向の画像から浅い立体を作る2.5D表現です。元の絵に写っていない裏側は再現できず、近寄ると輪郭にギザギザが見えます。視点を大きく回したり、切り出した物を元の位置から大きく動かしたりすると、隙間や形の崩れが目立ちます。造船工房では甲板の一部が流れて見え、折り庭では紙の縁や折り鶴の輪郭に粗さが残ります。スマホ実機でのタッチ操作は未確認です。

## 📜 クレジットとライセンス

- 深度の復号方法は [xikhar/playbanana3](https://github.com/xikhar/playbanana3)（MIT）を参考にしています。ライセンスは [`tools/PLAYBANANA3-LICENSE.txt`](tools/PLAYBANANA3-LICENSE.txt) にあります。
- 表示には [Three.js](https://threejs.org/)（MIT）を使っています。ライセンスは [`docs/vendor/THREE-LICENSE.txt`](docs/vendor/THREE-LICENSE.txt) にあります。
- このプロジェクト独自のコードと文書は [MIT License](LICENSE) で公開しています。第三者ライセンスの注記は [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) をご覧ください。

