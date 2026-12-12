<p align="center">
  <img src="assets/readme/header.png" alt="A cat-run shipyard, a red boat, and a small 3D launch demo">
</p>

<h1 align="center">🐈 Cat Shipyard in 3D</h1>

<p align="center">Two Nano Banana 3 illustrations become small, turnable Three.js dioramas: a cat shipyard and an origami garden.</p>

<p align="center">
  <a href="https://github.com/Sunwood-ai-labs/nb3-cat-shipyard-3d/actions/workflows/ci.yml"><img src="https://github.com/Sunwood-ai-labs/nb3-cat-shipyard-3d/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI status"></a>
  <a href="https://github.com/Sunwood-ai-labs/nb3-cat-shipyard-3d/blob/main/LICENSE"><img src="https://img.shields.io/github/license/Sunwood-ai-labs/nb3-cat-shipyard-3d" alt="MIT License"></a>
</p>

<p align="center">
  <a href="https://sunwood-ai-labs.github.io/nb3-cat-shipyard-3d/"><img src="https://img.shields.io/badge/Live%20demo-Open-496b55?logo=three.js&logoColor=white" alt="Open the live demo"></a>
  <a href="README.md"><img src="https://img.shields.io/badge/English-English-6b4637" alt="English README"></a>
  <a href="README.ja.md"><img src="https://img.shields.io/badge/日本語-日本語版-6b4637" alt="日本語版 README"></a>
</p>

## 🎬 Demo

Open the [demo](https://sunwood-ai-labs.github.io/nb3-cat-shipyard-3d/) and use the scene picker at the top to switch between 猫の造船工房 (Cat Shipyard) and 折り庭の朝 (Morning in the Origami Garden). Each scene plays a 15-second animation automatically. Drag for a small change in viewpoint, or use the timeline to revisit a moment.

On the first visit to each scene, the demo downloads about **40 MB** for the shipyard or **44 MB** for the origami garden. It loads the selected scene only. On a slow or metered connection, use Wi-Fi and allow time for the progress bar to finish.

### 🐈 Cat Shipyard

A single workshop illustration becomes a shallow 3D scene.

**The 15-second sequence:** curled wood shavings gather into the workshop, the camera moves closer, the red boat slides down its rails through the doors toward the harbor, dusk falls and lanterns light, then the cats see the boat off.

#### 🖥️ Desktop

![Desktop capture of the cat shipyard demo](assets/readme/demo-desktop.png)

#### 📱 Mobile

<p align="center">
  <img src="assets/readme/demo-mobile.png" width="300" alt="Mobile capture of the cat shipyard demo">
</p>

[Watch the 15-second shipyard video](media/launch.mp4)

### 🕊️ Morning in the Origami Garden

Paper fragments assemble into a garden of folded grass, stone terraces, and distant mountains. A red paper crane lifts off as morning fades into dusk and then night. In the [origami demo](https://sunwood-ai-labs.github.io/nb3-cat-shipyard-3d/?scene=origami), use the time-of-day controls to hold morning, dusk, or night, or select Auto to follow the animation.

Night blends in two textures painted from the same viewpoint. The original depth and normals are reused, and the shader uses surface normals to shade the paper under moonlight and lantern light. The [origami production notes](prompts/origami/README.md) cover the original maps and crane cutout. The [night texture prompts](prompts/origami/5-night.md) cover the two additional images, which cost about $0.10 in total (estimate).

After dusk, 54 fireflies drift through the garden and blink individually, each at its own pace. A fixed seed and the animation timeline determine their positions and flashes, so revisiting the same point under the same lighting reproduces the same pattern.

#### 🖥️ Desktop

![Desktop capture of Morning in the Origami Garden](assets/readme/origami/demo-desktop.png)

#### 📱 Mobile

<p align="center">
  <img src="assets/readme/origami/demo-mobile.png" width="300" alt="Mobile capture of Morning in the Origami Garden">
</p>

[![Morning, dusk, and night video poster](media/origami-night-v4-poster.jpg)](media/origami-night-v4.mp4)

[Watch the morning → dusk → night video (v4)](media/origami-night-v4.mp4)

[![Night-only video poster](media/origami-night-only-v3-13s.png)](media/origami-night-only-v3.mp4)

[Watch the night-only video (v3)](media/origami-night-only-v3.mp4)

## 🧩 How it is made

For the shipyard, four prompts in [prompts/](prompts/) produce the color image, its depth map, a normal map, and an inpainted workshop background. The same depth prompt is also used for that background. The build decodes the rainbow depth into geometry and combines the color image and background in Three.js.

```text
Nano Banana 3: color image + depth + normals + clean background
                         ↓
           Python build → docs/data/
                         ↓
       Three.js scene → GitHub Pages
```

The normal map is generated for the lantern lighting pass. The project started from the image-and-depth-to-3D experiment in [this post by Kabumaru](https://x.com/kabumaru555/status/2131043980486004759); the shipyard subject and its sequence are original to this repository.

## 🛠️ Build and record

From the repository root, build the scene data with Python 3.10 or newer and [uv](https://docs.astral.sh/uv/):

```bash
uv run --with numpy --with pillow python tools/build.py --scene cat
uv run --with numpy --with pillow python tools/build.py --scene origami
```

The cat build reads `assets/source/` and writes to `docs/data/`. The origami build reads `assets/origami/source/` and writes to `docs/data/origami/`. Open `docs/index.html` through a local web server or GitHub Pages to view the demo. The deployed demo is at <https://sunwood-ai-labs.github.io/nb3-cat-shipyard-3d/>.

To record the 15-second launch video, install Playwright and make Chrome and FFmpeg available on `PATH`, then run:

```bash
uv run --with playwright python tools/record.py --scene cat
uv run --with playwright python tools/record.py --scene origami --shots
```

The cat recording is written to `media/launch.mp4`. The origami screenshot command writes the desktop and mobile captures to `assets/readme/origami/`. The CI workflow checks README structure, Python syntax, and the presence of origami inputs and prompts. It verifies the committed origami mesh sizes against the scene manifest. Mesh generation and browser playback are manual checks.

Run the same lightweight README and Python checks locally with `python scripts/check.py`.

## 🧭 Repository map

```text
assets/source/          Cat shipyard source maps
assets/origami/source/  Origami garden source maps
prompts/                Shipyard prompts
prompts/origami/        Origami prompts and production notes
tools/           Scene-data builder and browser recorder
docs/            Three.js demo and generated scene data
media/           Demo videos and posters
skills/          Reusable Nano Banana 3D diorama workflow
```

The [reproduction skill](skills/nano-banana-3d-diorama/SKILL.md) documents the workflow for Claude Code and Codex.

## ⚠️ Limits

Each diorama reconstructs shallow 2.5D geometry from a single camera view. Hidden surfaces are missing, close views expose jagged edges, and moving the camera too far or moving a cut-out too far from its original position reveals gaps and warped shapes. In the shipyard, parts of the deck can appear to flow. In the origami garden, the paper edges and the crane silhouette show these limits. Touch controls on a physical phone remain unverified.

## 📜 Credits and license

- The depth-map decoding approach is based on [xikhar/playbanana3](https://github.com/xikhar/playbanana3) (MIT); its license is in [`tools/PLAYBANANA3-LICENSE.txt`](tools/PLAYBANANA3-LICENSE.txt).
- The renderer is [Three.js](https://threejs.org/) (MIT); its license is in [`docs/vendor/THREE-LICENSE.txt`](docs/vendor/THREE-LICENSE.txt).
- Original project code and documentation are under the [MIT License](LICENSE). Third-party notices are collected in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

