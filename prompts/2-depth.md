# 2. 深度マップ

- モデル: `gemini-nano-banana-3`
- 渡し方: 色の画像を参照に渡す。背景の深度にも同じ文を使う
- 出力: 16:9 / 2K

## プロンプト

```text
Produce a metric depth map of this image using a continuous rainbow gradient: black at 0m, dark red at 0.38m, red at 0.80m, orange at 1.28m, yellow at 1.83m, yellow-green at 2.47m, green at 3.23m, aquamarine at 4.14m, cyan at 5.28m, sky blue at 6.73m, blue at 8.71m, violet at 11.6m, magenta at 16.5m, pink at 27.4m, pale pink at 50m, and white at infinity. Blend depth smoothly without original colors, textures, or shadows.
```
