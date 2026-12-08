## Overview: 133 Verified Local MiniMax H3 Field Guides

This master hub indexes **133 hardware-verified MiniMax H3 articles and native-audio video demos** produced on local GPUs by **Fang Zhiwei (@superfang119)**. Every guide preserves exact VRAM peaks, frame-by-frame inspection crops, ComfyUI source line audits, and honest failure logs rather than cherry-picked hype.

> **Fast Navigation by Bottleneck**
> - **Need deterministic 3D camera control (Dolly Zoom, 360° roll, 5-actor blocking)?** Read the [Three.js × MiniMax H3 48-Experiment Boundary Lab](/en/threejs-minimax-h3-48-camera-control-lab/) or launch the MIT [ComfyUI MiniMax H3 3D Wireframe Studio](https://superfang-119.github.io/comfyui-minimax-h3-3d-kit/).
> - **Tired of 60 GB VRAM spikes and 1-minute ComfyUI waits?** Check the [tela v0.4.11 vs ComfyUI Speed & 6GB VRAM Benchmark](/en/tela-v0411-minimax-h3-speed-6gb-vram/).
> - **Running multi-reference video (Ref2VA) taking 5+ minutes?** Read the [tela v0.4.21 CodecOPSD 13-Run Ref2VA Benchmark](/en/tela-v0421-codecopsd-ref2va-13-benchmarks/).
> - **Building local open-weight speaking AI UGC ads?** Open the [MiniMax H3 Local AI UGC Prompt Builder](https://superfang-119.github.io/minimax-h3-ugc-kit/en/).

## 8 Core Production Modules Covered in the Full Index

1. **Three.js 3D Camera Control & Surgical Mask Editing (14 Guides)** — Wireframe vs. solid clay anti-fog (`keep_steps=2`), 24.0fps vocoder pitch lock, `controlnet_strength >= 0.70` text-override threshold, and 5-actor occlusion Re-ID.
2. **MiniMax H3-Image 4MP Keyframes & Physical Lighting (10,000+ Frames Audited)** — Typography rules, 210 same-seed lighting studies, avoiding softbox prompt leakage, and when to fall back to Qwen-Image 2.1 for dense `<14pt` posters.
3. **Local GPU VRAM Tiers, Quantization & ComfyUI Source Audits** — Practical recipes from `6 GB` / `8 GB` laptops up to `24 GB` RTX 4090 and `96 GB` workstations across `tela`, `pi-H3`, `CodecOPSD`, `HyperFlow Flash`, and `FreeVideo`.
4. **Single-Pass Multi-Shot Hard Cuts & Action Directing** — Compressing 36-shot 2.5K MVs into 17 native segments, `MotionContext +22` frame math, and controlled Wuxia LoRA blind tests.
5. **Anti-Plastic Realism, RelayVSR 2x Upscaling & Audio Mastering** — Eliminating over-bright flat skin, avoiding the 35mm film-grain + diffusion-upscale bark-texture trap, and achieving `<= 1.0 ms` A/V sync (`48kHz anullsrc`, `-14 LUFS`).
6. **Clean-Room Video FX Library (173 Runs)** — Fixing broken CJK fonts, landscape overflow, and prop-mask errors across 51 open-source motion-graphics templates.
7. **Multi-Angle Character Sheets & Identity Lock** — 6-angle & 13-angle reference sheets, headless wardrobe grids, and zero-drift Ref2VA slot routing.
8. **End-to-End Short Drama & AI Music Video Pipelines** — Beat-locked editing (`YuE2 Studio` + `BS-RoFormer` vocal isolation + `VoxCPM2` 48kHz voice cloning + `IndexTTS 2.5`).

## GPU VRAM Quick Selector for Local MiniMax H3

| VRAM Tier | Recommended Local Path | Best Starting Point |
| :--- | :--- | :--- |
| **6–8 GB** | `tela` INT4 with `--vram-budget 6gb` or `FreeVideo` | Start with 480p / 768p offline renders and low-VRAM streaming |
| **12–16 GB** | `tela v0.4.21` INT4/NVFP4 or ComfyUI + `INT8` / `CodecOPSD` | 12 GB runs 5s 768p Ref2VA in ~60s via `tela` auto-streaming |
| **24 GB (RTX 3090/4090)** | ComfyUI `pi-H3` 4-step / `FastH3 OmniRef 8-step` + `tela` batch | Best all-around workstation balance for daily local filmmaking |
| **48–96 GB** | Full resident BF16 / NVFP4 + multi-seed blind selection + RelayVSR 2x | Sub-40s Ref2VA and full-length 2.5K series production |

## Full Chinese Edition & Interactive Discussion

All 133 direct X Article links, full Chinese annotations, and embedded 48kHz comparison videos live on the pinned X Article and the Chinese edition of this page.
