# 3. 法線マップ

- モデル: `gemini-nano-banana-3`
- 渡し方: 色の画像を参照に渡す。夕暮れのランタンの当たり方に使う
- 出力: 16:9 / 2K

## プロンプト

```text
Generate a camera-space 3D surface normal map aligned 1:1 with every pixel of this image (+x right, +y up, +z toward viewer; R = (1 - nx)/2 * 255, G = (1 + ny)/2 * 255, B = (1 + nz)/2 * 255), stripping away all lighting, shadows, and textures.
```
