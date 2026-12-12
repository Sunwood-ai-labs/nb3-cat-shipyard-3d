---
name: nano-banana-3d-diorama
description: Turn an original single image into a small Three.js diorama using Nano Banana 3 color, depth, normal, and empty-background images. Use when preparing source maps and scene settings for tools/build.py.
---

# Nano Banana 3 から Three.js のジオラマを作る

題材は自分で考える。既存作品や参照画像をそのまま写さない。実験で送ったプロンプトは [`prompts/1-image.md`](../../prompts/1-image.md)、[`prompts/2-depth.md`](../../prompts/2-depth.md)、[`prompts/3-normals.md`](../../prompts/3-normals.md)、[`prompts/4-background.md`](../../prompts/4-background.md) にある。再現する場合は内容を読み、題材に合わせて必要な部分だけ置き換える。

## 生成順

`skills/nano-banana-3d-diorama/scripts/generate.py` は標準ライブラリだけで動き、`GEMINI_API_KEY` 環境変数からキーを読む。鍵をコマンド引数やファイルへ書かない。まず `--dry-run` でモデル、モード、サイズ、参照画像数を確認してから送る。API 呼び出しは課金される。スクリプトはAPIが返した画像形式を保ち、実際の形式に合う `.jpg` または `.png` で保存する。出力先はベース名として扱い、表示された保存先を次の `--ref` に使う。

実験で使ったプロンプトをリポジトリのルートから使う例:

```powershell
python skills/nano-banana-3d-diorama/scripts/generate.py --mode generate --prompt-file prompts/1-image.md --out assets/source/color.png --size 2K --aspect 16:9 --dry-run
python skills/nano-banana-3d-diorama/scripts/generate.py --mode generate --prompt-file prompts/1-image.md --out assets/source/color.png --size 2K --aspect 16:9
```

1. `prompts/1-image.md` のプロンプトで色画像を作る。横長の画角を保ち、以後のマップ生成ではこの画像を参照にする。
2. `prompts/2-depth.md` を `--mode depth` で色画像に適用し、`depth.png` を作る。虹色は黒が 0m、白が無限遠を表す。
3. `prompts/3-normals.md` を `--mode normals` で同じ色画像に適用し、`normals.jpg` を作る。
4. `prompts/4-background.md` を `--mode layers` で色画像に適用する。返されたレイヤーのうち、猫や船など手前の物を消して補完した layer 0 を `background.jpg` として使う。画素位置と寸法が元画像に合っていることを確認する。
5. もう一度 `prompts/2-depth.md` を `--mode depth` で `background.jpg` に適用し、`background-depth.png` を作る。

例: 色画像を参照する場合は `--ref assets/source/color.png`、背景を参照する場合は `--ref assets/source/background.jpg` を指定する。各生成の前に `--dry-run` を実行し、1K/2K などのサイズと出力先を確認する。`--mode layers` は画像ごとに `--out` のベース名へ `_layer_0`、`_layer_1` のような番号を付けて保存する。

## Three.js 用メッシュを作る

5つの画像を `assets/source/` に次の名前と形式で置く。必要なら Pillow などで形式を変換し、拡張子だけを書き換えて形式を偽らない:

```text
color.jpg
depth.png
normals.jpg
background.jpg
background-depth.png
```

`tools/build.py` が読み取る `assets/source/scene.json` のキーは次のとおり。画素座標は入力画像上の値に合わせる。

| キー | 用途 |
| --- | --- |
| `vertical_fov` | 透視投影の垂直視野角 |
| `far_m` | 白や非常に遠い深度を置く距離。実験値は 40m |
| `moving_object_outline_px` | 動かす物の輪郭を示す画素座標の多角形 |
| `moving_object_max_depth_m` | 動かす物として分離する深度の上限 |
| `doorway_crop_px` | 扉の外を補う背景画像の切り抜き範囲 `[left, top, right, bottom]` |
| `rail_points_px` | レールなどを延長する画像上の点 |

実際の `scene.json` と `tools/build.py` を読み、キーや単位を合わせる。入力画像5枚は寸法をそろえる。深度が画像の95%未満しか復号できない場合、ビルドは止まる。設定と画像を確認したらリポジトリルートで実行する:

```powershell
uv run --with numpy --with pillow python tools/build.py
```

生成先は `docs/data/`。ビルド後に Three.js のシーンを開いて正面と浅い左右の視点を確かめる。

## シーンを追加する

折り紙の実例は [制作メモとプロンプト](../../prompts/origami/README.md) を参照。同梱の素材から Three.js 用データを作り直す場合は、リポジトリのルートで次を実行する。

```powershell
uv run --with numpy --with pillow python tools/build.py --scene origami
uv run --with playwright python tools/record.py --scene origami --shots
```

出力先は `docs/data/origami/` と `assets/readme/origami/`。画像生成時の API と設定は制作メモに記録されている。配布の画像生成スクリプトで同じ条件を再現する際は、利用可能な設定を `--dry-run` で確認する。

1. シーンの ID を決め、画像5枚と `scene.json` を `assets/<scene>/source/`、使用した Markdown プロンプトを `prompts/<scene>/` に置く。動かす物の画素輪郭と深度上限を題材に合わせる。
2. `tools/build.py` の `SCENES` に ID と入力先、出力先 `docs/data/<scene>/` を登録する。 `--scene <scene>` で生成し、出力先にマニフェスト、テクスチャ、メッシュが揃うことを確認する。猫の既定パスは `assets/source/` と `docs/data/`。
3. `docs/app.js` のシーン選択、データの参照先、アニメーションを新しい ID に対応させ、`docs/index.html` のピッカーに `?scene=<scene>` の項目を加える。今の分岐は猫と折り紙の2題材を扱う。別の題材では題名、チャプターと動かす物の演出も実装する。
4. `tools/record.py` の `--scene` の選択肢に ID を加える。`--scene <scene> --shots` で両画面幅を撮影し、ピッカーで往復して、ロードから再生までを確認する。

## 朝・夕・夜の時間帯を作る

1. 昼の色画像と背景をそれぞれ参照にして、同じ構図・解像度で夜版に描き替える。[折り庭の夜素材プロンプト](../../prompts/origami/5-night.md)のようにカメラ、輪郭、画素位置を固定する。元画像と重ねて、折り鶴や地形の輪郭がずれていないか確かめる。
2. 夜版を `assets/origami/source/night_color.jpg` と `assets/origami/source/night_background.jpg` に置く。元の深度、背景深度、法線を流用し、上の `--scene origami` コマンドで再ビルドする。色と深度が合わない箇所は、回転させて凹凸が目立つか確認する。
3. 朝は元の絵の光を使う。夕は暖色の斜光を加え、夜は夜版のテクスチャに移りながら、法線に応じて月光と提灯の光を当てる。折り庭では [照明シェーダー](../../docs/origami-light.js) がこの切り替えを扱う。デモの「自動」「朝」「夕」「夜」を順に試し、テクスチャの境目、折り鶴の読みやすさ、切り替え時の白飛びを確認する。

## 実験で分かった制約と調整

- 深度マップから作った1枚のメッシュだけでは、遠景が抜け、手前の物の裏が黒く見える。手前の物を消した背景画像とその深度を作り、背景メッシュを後ろへ敷く。
- 元画像と背景画像の深度は別々に推定される。`tools/build.py` の `decode_depth()` で両方をメートルへ戻し、有限かつ `far_m` 未満の共通画素に絞って `background-depth / depth` の中央値を確認してから重ねる。この実験では比が 1.00 前後だった。大きくずれる素材では、同じ倍率と決めつけず、深度マップと重なりを確認してから調整する。`tools/build.py` はこの比を自動計算しない。
- 奥行きが急に変わる三角形は切る。実験の通常メッシュは深度比 1.05 以下、背景メッシュは 1.6 以下を残す条件だった。船は分離メッシュで 1.22、手前の細部は 1.07、船の裏をふさぐ補助面は 3.0 を使った。
- 白は無限遠のままにせず、ビルド設定の `far_m`（実験では 40m）へ固定する。背景は 1.02 倍奥へ置き、船の裏をふさぐ面は 1.035 倍奥へ置いた。
- 動かしたい船は画像上の輪郭多角形で静的メッシュから分ける。船は2画素おきの細かい格子にし、少し奥に置く緩い条件の補助メッシュで、手すりなどに隠れて写らない部分の穴をふさぐ。
- 色画像には光と影が焼き込まれている。昼の表示に追加ライトを当てると二重に照らされたようになるため、昼はライトを足さない。法線マップは夜のランタン照明に使う。
- 扉の外は、背景画像から切り抜いた空や港を左右に折り返して広げた板で補う。大きく回すと平面投影の綻びが見えるので、カメラの動きは小さく保つ。

これらは一つの題材で得た実験値であり、別の画像で同じ見え方を保証する値ではない。最終的な深度の連続性、穴、照明、回転時の崩れは生成画像と Three.js の表示で確認する。
