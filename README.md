<p align="center">
  <img src="assets/readme/header.png" alt="A cat-run shipyard, a red boat, and a small 3D launch demo">
</p>

<h1 align="center">🐈 Cat Shipyard in 3D</h1>

<p align="center">One Nano Banana 3 illustration becomes a small, turnable Three.js shipyard and a 15-second launch.</p>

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

The demo loads about 40 MB. It turns a single generated workshop illustration into a shallow 3D scene. Drag to rotate it a little; the launch animation plays through on its own.

**The 15-second sequence:** curled wood shavings gather into the workshop, the camera moves closer, the red boat slides down its rails through the doors toward the harbor, dusk falls and lanterns light, then the cats see the boat off.

### 🖥️ Desktop

![Desktop capture of the cat shipyard demo](assets/readme/demo-desktop.png)

### 📱 Mobile

<p align="center">
  <img src="assets/readme/demo-mobile.png" width="300" alt="Mobile capture of the cat shipyard demo">
</p>

[Watch the 15-second video](media/launch.mp4)

## 🧩 How it is made

Four prompts in [prompts/](prompts/) produce the color image, its depth map, a normal map, and an inpainted workshop background. The same depth prompt is also used for that background. The build decodes the rainbow depth into geometry and combines the color image and background in Three.js.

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
uv run --with numpy --with pillow python tools/build.py
```

This reads the source maps in `assets/source/` and writes the generated scene data to `docs/data/`. Open `docs/index.html` through a local web server or GitHub Pages to view the demo. The deployed demo is at <https://sunwood-ai-labs.github.io/nb3-cat-shipyard-3d/>.

To record the 15-second launch video, install Playwright and make Chrome and FFmpeg available on `PATH`, then run:

```bash
uv run --with playwright python tools/record.py
```

The recording is written to `media/launch.mp4`. The CI workflow checks README structure and Python syntax; it does not generate meshes or launch a browser.

Run the same lightweight README and Python checks locally with `python scripts/check.py`.

## 🧭 Repository map

```text
assets/source/   Generated color, depth, normal, and background images
prompts/         The four generation prompts and their notes
tools/           Scene-data builder and browser recorder
docs/            Three.js demo and generated scene data
media/           Launch video and poster
skills/          Reusable Nano Banana 3D diorama workflow
```

The [reproduction skill](skills/nano-banana-3d-diorama/SKILL.md) documents the workflow for Claude Code and Codex.

## ⚠️ Limits

This is a 2.5D reconstruction from one camera view, not a complete 3D model. Hidden sides are not inferred, and large rotations make the scene break apart. Close views still show jagged edges, and parts of the deck can appear to flow because the source image is being projected onto shallow geometry.

## 📜 Credits and license

- The depth-map decoding approach is based on [xikhar/playbanana3](https://github.com/xikhar/playbanana3) (MIT); its license is in [`tools/PLAYBANANA3-LICENSE.txt`](tools/PLAYBANANA3-LICENSE.txt).
- The renderer is [Three.js](https://threejs.org/) (MIT); its license is in [`docs/vendor/THREE-LICENSE.txt`](docs/vendor/THREE-LICENSE.txt).
- Original project code and documentation are under the [MIT License](LICENSE). Third-party notices are collected in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

