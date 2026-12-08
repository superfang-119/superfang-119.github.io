## Overview: 153 Hardware-Verified Local MiniMax H3 Field Guides

This master hub indexes **153 real-GPU MiniMax H3 articles and native-audio video demos** (138 deep-dive X Articles and 15 empirical benchmark posts, including 10 bilingual English editions) produced by **Fang Zhiwei (@superfang119)**. Every entry keeps verified runtime timings, memory footprints, ComfyUI source-level audits, and reproducible failure boundaries.

> **Fast Navigation by Bottleneck**
> - **Low VRAM or Mac users (6GB–16GB / Apple Silicon)?** Read [tela v0.4.11 vs ComfyUI (31.6s & 6GB VRAM)](/en/tela-v0411-minimax-h3-speed-6gb-vram/) and [tela v0.4.21 & CodecOPSD 13-Run Ref2VA Benchmark](/en/tela-v0421-codecopsd-ref2va-13-benchmarks/).
> - **Need deterministic 3D camera blocking (Dolly Zoom, 5-actor blocking, Blender VFX)?** Check the [Three.js × MiniMax H3 48-Experiment Boundary Lab](/en/threejs-minimax-h3-48-camera-control-lab/) or launch the MIT [ComfyUI MiniMax H3 3D Wireframe Studio](https://835213.xyz/comfyui-minimax-h3-3d-kit/).
> - **Building local speaking AI UGC videos?** Open the [MiniMax H3 Local AI UGC Prompt Builder](https://835213.xyz/minimax-h3-ugc-kit/en/).

## 6 Hardware Tiers at a Glance (Measured Local Runtimes)

| Hardware Tier | Recommended Engine & Quant | Verified Runtime & Notes |
| :--- | :--- | :--- |
| **6GB GPU (RTX 2060 / 3060 Laptop)** | `tela v0.4.21` streaming (`INT4` / `--lora` full-VAE 2-pass) or `FreeVideo` | 768p in `45.5–62.3s`, 1080p in `131.0s` (keep Windows pagefile `>= 32GB`, skip zero-VAE sliding window). |
| **8GB GPU (RTX 3070 / 4060)** | `tela + DWD` zero-VAE for 768p; `--lora` full-VAE 2-pass for 1080p | 768p in `47.1s` (`7.21 GiB` pool); true 1080p in `119.5s`. |
| **12GB Sweet-Spot GPU (RTX 3060 12G / 4070 / 5070)** | `tela + DWD 613MB` zero-VAE or `ComfyUI + CodecOPSD` | 768p in `61.1s`, single-window 1080p in `98.4s` (`0.22s` decode); Ref2VA cut from `17.5 min` to `4.4 min` (`INT8` for 30/40 series, `NVFP4` for 50 series). |
| **16GB GPU (RTX 4060 Ti 16G / 4080 / 5070 Ti)** | `ComfyUI + CodecOPSD` + mask-free character swap | Full-video character replacement without LoRA training plus 30s latent relay takes. |
| **Mac Unified Memory (M1–M5 16GB+)** | `Phosphene` open-source desktop app (native MLX) | Zero NVIDIA GPU and zero Python setup required; validate memory headroom with 5s clips first. |
| **24GB+ Workstation (RTX 3090 / 4090 / 5090 / PRO 6000)** | `ComfyUI PR #17993` + `Three.js` + `Blender` 28-skill bridge | 30s 768p non-looping long takes, 15% early-cutoff 3D wireframe control, and `0.0ms` FX mastering. |

## 8 Core Production Modules (153 Guides)

1. **Consumer GPU Engines, VRAM Acceleration & ComfyUI Source Audits (23 Guides)** — `tela v0.4.1/v0.4.21`, `DWD` 613MB zero-VAE decoding, `CodecOPSD` token pruning, `YUZU Creator Studio`, `Phosphene` Mac desktop, 30-run 3-engine stress tests, `pi-H3`, and `HyperFlow` audits.
2. **Three.js / Blender 3D Camera Control, Acoustics & Code Video (19 Guides)** — 28 Blender skills integrated into H3 (97 runs), 6 rendering pass tests, 15% early-cutoff sweet spot, 48-exp / 379-video physics rules, and 27.4x material acoustic deltas.
3. **Multi-Shot Hard Cuts, 30s Non-Looping Takes & Directing Series (41 Guides)** — `ComfyUI PR #17993` 30s non-looping takes, mask-free 16GB actor replacement, `27.4s` transparent 56-frame sprite sheets, 17-segment 2.5K MV rebuilds, and 27 directing lessons.
4. **Character Identity Lock, AI UGC Live Tests & Frame Audits (16 Guides)** — 62-image 30-video Eastern cinema 3-card workflow conclusion, local AI UGC testing, 6-angle Ref2VA verification, and behind-the-scenes frame checks.
5. **Clean-Room 3-Layer Video FX & Zero-Drift Audio Mastering (5 Guides)** — Fixing CJK font breaks, landscape overflow, and `19ms` A/V drift across 173 runs (`0.0ms` drift, `2.6x` faster), plus `0.15s` dialogue pauses.
6. **Short Dramas, Long-Form Editing & Agent Orchestration (23 Guides)** — `309.5s` multi-chapter narrative verification, 5-tool partial dialogue re-renders, and error-checking storyboards.
7. **Offline Image Generation Archive (MiniMax H3-Image 4MP Boundaries) (8 Guides)** — Preserved archive of 10,000+ 4MP images, 1,956 failure autopsies, and 210 lighting studies while active R&D focuses on local MiniMax H3 video engines.
8. **Classical Poetry Videos & Traditional-Style MV Pipelines (18 Guides)** — End-to-end 59s production breakdowns, cross-poem reruns, and lip-sync frame inspections.

## 4 Golden Guardrails to Save 80% of Wasted Reruns

1. **Cut off 3D control at 15% (~step 2)**: Full-step clay proxies turn faces gray; use high-contrast wireframes and release early.
2. **Lock 24.0fps & `17k+5` frame counts**: Web 60fps or 12fps captures cause slow-motion pitch shifts; target `73 / 90 / 107 / 124` frames.
3. **Match checkpoint quantization to GPU architecture**: Use `INT4` / `INT8` on RTX 30/40 GPUs; reserve `NVFP4` for RTX 50 Blackwell GPUs.
4. **Keep pre-upscale inputs grain-free & master at 48kHz**: Avoid feeding heavy 35mm grain into diffusion upscalers and lock final muxing to `48kHz` zero-drift audio.

## Full Chinese Edition & Interactive Discussion

All 153 direct links, embedded `48kHz` comparison reels, and ongoing reader Q&A are hosted on the pinned X Article and the Chinese edition of this page.
