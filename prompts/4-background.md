# 4. 猫と船を消した背景

- モデル: `gemini-nano-banana-3`
- 渡し方: 色の画像を参照に渡し、レイヤーに分解させる。layer 0 を背景に使う
- 出力: 16:9 / 2K

## プロンプト

```text
Decompose this image into separate full-canvas registered layers, keeping every element at its EXACT original pixel coordinates and scale. Layer 0: the empty workshop only, with all cats, the red boat, its wooden cradle and rails, the ramp, the hanging chain and hook, and the rope coil removed, and the floor, walls, doors, harbor and sky behind them inpainted naturally. Layer 1: all of the removed objects together on a transparent canvas.
```
