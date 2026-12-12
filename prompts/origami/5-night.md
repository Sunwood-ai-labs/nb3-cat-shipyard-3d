# 折り庭の夜

Nano Banana 3 の GenerateContent で 16:9／2K の JPEG を2枚生成。どちらも 2720×1530。生成出力を元の画素座標のまま採用した。生成額は依頼時の目安で約 $0.10。確定請求額は未確認。

## 既存マップとの照合

昼夜の画像と `depth.png`、`normals.jpg`、`background-depth.png` の輪郭を、拡大縮小や位置合わせなしで重ねた。選択範囲内で昼の輝度エッジから夜の最寄りの輝度エッジまでを計測した。中央値は全範囲で 0 px。照明によるエッジの強弱も測定値に含む。

| 範囲 | 色の90パーセンタイル | 背景の90パーセンタイル |
| --- | ---: | ---: |
| 折り鶴 | 1.0 px | — |
| 左の岩 | 3.2 px | 除去 |
| 右の岩 | 4.2 px | 除去 |
| 左の草 | 2.0 px | 3.0 px |
| 右の草 | 5.4 px | 6.4 px |
| 左の山稜 | 1.0 px | 1.0 px |

- 色画像の折り鶴と地形には既存の深度・法線を流用できる見込み。提灯・蛍・月・星は色テクスチャへの描き込みで、個別の深度や法線は持たない。
- 既存の背景深度には手前の左右の岩が残っている。夜背景では岩を消して紙の地面を描いたため、同じ背景深度を当てると岩跡の地面に凹凸が残る。岩跡には岩を消した背景深度が必要。既存の法線は折り鶴と岩がある色画像用。
- この照合は2Dの重ね合わせ。3Dビューでの視差とライティングは未検品。

## night_color.jpg

Reference: `color.jpg`.

```text
Edit the supplied 16:9 origami diorama into a quiet midnight scene. Return one image at 2720 x 1530. This is a registered texture for an existing depth mesh. Work directly on the input at the exact same pixel coordinates. Lock the camera, canvas edges, scale and every paper contour and crease. Preserve the suspended vermilion crane pixel for pixel, including the three wing tips, narrow beak, tail and lower edge. Preserve both foreground rock groups, all grass blades, stepped terraces, mountain ridgelines and all existing occlusion boundaries. Keep the same folded paper fibers and crisp facets.

Relight the paper with silver-blue moonlight from the upper left, soft indigo shadows and warm amber bounce. Keep the red crane readable with a warm rim beneath and a cool rim above. Put a small pale paper moon near (570,280) and a sparse set of tiny cut-paper stars high in the blank sky. Put exactly two small softly glowing folded-paper lanterns on unoccupied paper ground at (710,1100) and (1930,1080), each under 95 pixels tall. Surround them with soft amber light pools. A few tiny gold-green fireflies above the low foreground edges are fine. Keep additions clear of all existing silhouettes. Preserve gentle local contrast and the darkest paper detail. No lettering. No reframing. No extra rocks, grass, mountains, birds, or changes to their shapes.
```

## night_background.jpg

References in order: `background.jpg`, `night_color.jpg`.

```text
Edit the FIRST supplied image, the daytime background, into a registered night background. The SECOND image, the full night scene, is the visual target for relighting and for the positions and appearance of the small moon, paper stars, the two amber paper lanterns and fireflies. Match them as precisely as possible. Return one 2720 x 1530 image with the exact camera, scale, framing and pixel coordinates of the first input.

Keep the crane and its cast shadow absent, as in the first input. Remove only the ochre rock groups at the bottoms on the left and right, including their shadows. Extend the adjacent paper ground beneath the rocks and preserve every existing grass blade, ground boundary, terrace crease, paper mountain and ridgeline. Keep all unoccluded pixels of the night scene as close as possible to the second input; the two night layers will be used together in a depth-based 3D viewer. Match its cool silver-blue moonlight, soft indigo shadows and warm amber light pools. Keep the same paper grain, and keep unlit folds readable. No new scenery, no reframing.
```
