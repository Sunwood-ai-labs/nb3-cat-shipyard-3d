<p align="center">
  <img src="assets/readme/header.png" alt="猫が働く造船工房と、赤い船の3D進水デモ">
</p>

<h1 align="center">🐈 猫の造船工房を3Dに</h1>

<p align="center">Nano Banana 3 の1枚絵から、少し回せる Three.js の工房と15秒の進水シーンを作る実験です。</p>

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

読み込み量は約40MBです。1枚の工房イラストを浅い立体にし、ドラッグで少し回せます。進水のアニメーションは自動で流れます。

**15秒の流れ:** 木くずが集まって工房が組み上がり、カメラが寄ります。赤い船がレールを滑って扉の向こうの港へ進水し、夕暮れになるとランタンが灯ります。最後は猫たちが船を見送ります。

### 🖥️ デスクトップ

![猫の造船工房デモのデスクトップ画面](assets/readme/demo-desktop.png)

### 📱 モバイル

<p align="center">
  <img src="assets/readme/demo-mobile.png" width="300" alt="猫の造船工房デモのモバイル画面">
</p>

[15秒の動画を見る](media/launch.mp4)

## 🧩 画像から3Dへ

[prompts/](prompts/) にある4本のプロンプトで、色の画像、深度マップ、法線マップ、背景画像を生成します。背景画像用の深度にも同じ深度プロンプトを使います。ビルド時に虹色の深度を形状へ戻し、色の画像と背景を Three.js で組み合わせます。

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
uv run --with numpy --with pillow python tools/build.py
```

`assets/source/` の画像を読み、生成データを `docs/data/` に出力します。デモはローカルのWebサーバーまたは GitHub Pages から開いてください。公開先は <https://sunwood-ai-labs.github.io/nb3-cat-shipyard-3d/> です。

15秒の進水動画を録る場合は、Playwright を使えるようにし、Chrome と FFmpeg を `PATH` に通してから実行します。

```bash
uv run --with playwright python tools/record.py
```

動画は `media/launch.mp4` に出力されます。CI では README の構成と Python の構文を確認します。メッシュ生成とブラウザー起動は行いません。

ローカルでも `python scripts/check.py` を実行すると、README と Python の軽量チェックをまとめて実行できます。

## 🧭 ファイル構成

```text
assets/source/   生成した色・深度・法線・背景画像
prompts/         4本の生成プロンプトとメモ
tools/           デモ用データのビルドと録画
docs/            Three.js のデモと生成データ
media/           進水動画とポスター
skills/          Nano Banana 3 のジオラマ制作手順
```

Claude Code と Codex で手順を再現するための[スキル](skills/nano-banana-3d-diorama/SKILL.md)も用意しています。

## ⚠️ できること・できないこと

これは1方向から撮った画像をもとにした2.5D表現で、完全な3Dモデルではありません。元画像に写っていない裏側は作れず、大きく回すと形が崩れます。近寄ると輪郭にギザギザが残り、浅い形状へ画像を貼っているため甲板の一部が流れて見えます。

## 📜 クレジットとライセンス

- 深度の復号方法は [xikhar/playbanana3](https://github.com/xikhar/playbanana3)（MIT）を参考にしています。ライセンスは [`tools/PLAYBANANA3-LICENSE.txt`](tools/PLAYBANANA3-LICENSE.txt) にあります。
- 表示には [Three.js](https://threejs.org/)（MIT）を使っています。ライセンスは [`docs/vendor/THREE-LICENSE.txt`](docs/vendor/THREE-LICENSE.txt) にあります。
- このプロジェクト独自のコードと文書は [MIT License](LICENSE) で公開しています。第三者ライセンスの注記は [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) をご覧ください。

