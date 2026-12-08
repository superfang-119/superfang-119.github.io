## Executive Summary: 48 Boundary Experiments & 185 Real-GPU Videos

Controlling complex camera motion (Hitchcock dolly zoom, 360° barrel rolls, 5-actor crossing choreography) in **MiniMax H3** via text prompts alone is a slot machine. Feeding **Three.js 3D proxy animations** into ComfyUI fixes spatial control — until you hit hidden physical traps: **20.82% gray clay fog**, **-60% audio pitch collapse**, and **background studio-patch artifacts**.

Over 48 controlled experiments (**185/185 verified video variants** evaluated via optical flow, Edge F1, HSV identity tracking, and audio spectral analysis), we mapped the exact engineering thresholds for deterministic Three.js × MiniMax H3 production.

> **Open-Source Companion Toolkit (MIT)**: You can download or run our zero-dependency 24.0fps wireframe studio, `keep_steps=2` recipes, and frame guard CLI directly at [ComfyUI MiniMax H3 3D Kit](https://superfang-119.github.io/comfyui-minimax-h3-3d-kit/).

## 1. Stop Feeding Full-Step Solid Clay — Use White Wireframe on Black

In our 5-channel same-seed test (`E12` — Lambert clay, flat shading, normal map, depth map, and wireframe), solid gray clay polluted realistic skin and lighting with **20.82% low-saturation gray fog**.

- **Winner — White Wireframe on Pure Black**: Achieved the highest structural alignment (**Edge F1 = 0.5088**, `3×` stronger than clay) and the lowest material contamination (**0.0073**). Wireframe passes lock vanishing points and silhouettes while leaving interior pixels free for natural skin and lighting.
- **Fallback if you only have solid clay meshes (`E36`)**: Truncate guidance at **`keep_steps = 2`** (end at `10%–15%` of total steps; step 2 of 20, or step 1 of 8-step Turbo). Clay contamination drops off a cliff from `0.106` down to `0.0147` (gray fog `20.82% → 2.89%`).

## 2. Hard Engineering Thresholds (Cheat Sheet)

| Control Dimension | Golden Threshold | Hardware Evidence (185 Runs) |
| :--- | :--- | :--- |
| **3D Proxy Channel** | White Wireframe on Black (`1–2px`) | `Edge F1 = 0.5088`, contamination `0.0073` |
| **Solid Clay Cutoff** | `keep_steps = 2` (`end_percent = 0.25`) | Drops gray fog from `20.82%` → `2.89%` |
| **Text vs. 3D Priority** | `controlnet_strength >= 0.70` | Motion dot product `+0.9776` (`0.35` loses at `-0.9999`) |
| **Minimum Subject Height** | `>= 10%` of frame height | `93.55%` recall at 10% vs. `29.03%` collapse at 5% |
| **Guide Video Frame Rate** | Exact **`24.0 fps`** | `60fps` collapses audio pitch `-60%`; `12fps` shifts `+100%` |
| **Multi-Actor Occlusion** | `<= 24 frames` (`1.0s`) | 5-actor crossing weave achieves `1.0` ID Re-ID (`HSV 0.95–0.99`) |
| **Local Surgical Inpaint** | `mask_source` + Same Seed | Swaps a single teacup while freezing `80%–90%` untouched pixels (`SSIM 0.90`) |
| **Temporal Aliasing Trap** | Avoid `3-frame` (`8.0 Hz`) cycles | `2f` and `4f` show `0.0 Hz` error; `3f` severely ghosts (`0.8504`) |

## 3. Why Non-24fps 3D Guides Destroy Native 48kHz Audio

Browser screen capture defaults to `60fps` or variable frame rates. Because MiniMax H3 ties its native audio vocoder directly to a `24.0 fps` grid, feeding a `60fps` guide video produces intact visuals paired with slowed, `-60%` deep-pitched audio — while `12fps` creates `+100%` chipmunk speech. Always render or remux 3D guides to exact constant `24.0 fps` before ComfyUI ingestion.

## 4. Camera Optics & 5-Actor Blocking Highlights

- **Hitchcock Dolly Zoom (`E02`)**: Simultaneous backward dolly + narrow-to-wide FOV counter-tracking held foreground subject height at **`CV = 0.0`** while compressing background skyscrapers.
- **360° Barrel Roll (`E03`)**: Full Z-axis camera roll preserved real-world gravity on chandeliers and walking pedestrians.
- **5-Actor Corridor Weave (`E15`)**: Five color-coded capsule proxies crossing paths maintained **100% identity preservation** with zero face-swap or outfit bleed.
