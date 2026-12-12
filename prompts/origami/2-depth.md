# 2. 深度マップ

- モデル: `gemini-nano-banana-3`
- 渡し方: Interactions API、depth、thinking minimal。色と背景にそれぞれ適用
- 出力: 16:9 / 2K

## プロンプト

```text
Produce a metric depth map of this image using a continuous rainbow gradient: black at 0m, dark red at 0.38m, red at 0.80m, orange at 1.28m, yellow at 1.83m, yellow-green at 2.47m, green at 3.23m, aquamarine at 4.14m, cyan at 5.28m, sky blue at 6.73m, blue at 8.71m, violet at 11.6m, magenta at 16.5m, pink at 27.4m, pale pink at 50m, and white at infinity. Blend depth smoothly without original colors, textures, or shadows. Match the reference pixel-for-pixel without recropping, rescaling, or changing camera perspective. Resolve thin folded edges accurately. In the origami garden the nearest folded grass and stones are in front of the open central paper lane; if a crane is visible, its entire silhouette is closer than the surface behind it. Blue folded hills are far behind the lane. Keep all depth anchored to these same physical surfaces with or without the crane.
```
