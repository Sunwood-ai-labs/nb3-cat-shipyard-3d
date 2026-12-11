# Nano Banana 3 の1枚絵を、回せる3Dにする

猫の造船工房を Nano Banana 3 で1枚生成し、同じ Nano Banana 3 に深度も描かせて、ブラウザでドラッグして回せる3Dにする実験です。

![回している様子](media/orbit.jpg)

- ブラウザで回せるデモ(約30MB読み込みます): https://sunwood-ai-labs.github.io/nb3-cat-shipyard-3d/
- 動画: [media/orbit.mp4](media/orbit.mp4)

## 手順

使ったプロンプトは [prompts/](prompts/) の4本です。モデルは `gemini-nano-banana-3`、画像は 16:9 の 2K(2720×1530)です。

| 順 | 作るもの | 渡すもの | プロンプト |
|---|---|---|---|
| 1 | 色の画像 | 文章のみ | [1-image.txt](prompts/1-image.txt) |
| 2 | 深度マップ(虹色) | 1の画像 | [2-depth.txt](prompts/2-depth.txt) |
| 3 | 法線マップ | 1の画像 | [3-normals.txt](prompts/3-normals.txt) |
| 4 | 猫と船を消した背景(レイヤー分解) | 1の画像 | [4-background.txt](prompts/4-background.txt) |
| 5 | 背景の深度マップ | 4の背景 | [2-depth.txt](prompts/2-depth.txt) |

2〜5 は Interactions API で呼びました。4の背景は JPEG にして `docs/bg_layer_0.jpg` に置いています。

## 3Dにする

1. 虹色の深度をメートルに戻す
2. 4画素おきに点を並べて三角形でつなぎ、奥行きが急に変わるところは切る
3. 後ろに、背景だけで作ったメッシュを敷く
4. 扉の向こうは、空と港の切り抜きを1枚の板にして足す
5. ライトを足さず、色の画像をそのまま貼る

```
pip install numpy pillow playwright
python docs/build.py     # メッシュを作り直す
python docs/measure.py   # ドラッグ操作の確認と FPS 計測(Windows の Chrome)
python record.py         # 動画を録り直す(Chrome と ffmpeg)
```

## やってみて分かったこと

- 深度だけの1枚メッシュは、無限遠の空が抜けて黒くなり、猫や船の裏も黒い影になりました
- 「猫と船を消した背景」を生成して後ろに敷くと、裏の黒抜けがほぼ埋まりました
- 元の画像と背景は、77% の画素がほぼ同じ色でした。その画素で比べた深度の比は中央値 1.00 で、そのまま重ねられました
- 光と影は色の画像に入っているので、ライトと法線を足さない方が元の絵に近くなりました。法線は生成しましたが、完成版では使っていません

## 計測

三角形 997,232。RTX 3060、1920×1080 のヘッドレス Chrome で平均 59.95 FPS([docs/benchmark.json](docs/benchmark.json))。

## できないこと

見えていなかった側は作れません。大きく回すと破綻するので、正面から左右に少し回す使い方です。輪郭にはギザギザが残ります。

## クレジット

- 画像1枚と深度から3Dにする遊びのきっかけ: [かぶまるさんの投稿](https://x.com/kabumaru555/status/2131043980486004759)。題材とプロンプトはこの実験用に作りました
- 虹色の深度を復号する方法: [xikhar/playbanana3](https://github.com/xikhar/playbanana3)(MIT)
- 表示: [Three.js](https://threejs.org/)(MIT)
