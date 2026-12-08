## Executive Summary: tela v0.4.11 Beats ComfyUI by 1.85× with 58% Less VRAM

Running **MiniMax H3** locally in ComfyUI typically consumes **61.6 GB peak VRAM** and takes **58.4 seconds** (warm) for a 5.17-second `1344×768` 8-step video with native audio. After upgrading the pure C++20/CUDA single-binary engine **`sfumato-ai/tela`** to **`v0.4.11`** (following a 12-hour kernel rewrite triggered by our same-seed profiling logs), the exact same prompt and seed drops to **31.6 seconds** end-to-end and **25.8 GB peak VRAM** (12.9 GB resident).

> **30-Second Hardware Decision Guide**
> - **RTX 50 Series (Blackwell)**: Use `tela v0.4.11+` with the **12.8 GB `MiniMax-H3-NVFP4`** build and FP4 attention — **31.6s** total (`1.85×` faster than warm ComfyUI, `-58%` peak VRAM).
> - **RTX 30 / 40 Series (12–24 GB)**: Download the **11.8 GB universal `MiniMax-H3-INT4`** weights (do **not** download the RTX 50-only NVFP4 checkpoint).
> - **6–8 GB Legacy / Laptop GPUs**: Use universal `INT4` with `--vram-budget 6gb` — runs zero-OOM with a **5.33 GB active working set**.
> - **Apple Silicon Mac / AMD GPUs**: `tela` is NVIDIA CUDA-only; Apple Silicon users should look at native MLX runners (`Phosphene`), while AMD users should stay on ComfyUI/Vulkan paths.

## Same-Seed Benchmark Table (`1344×768`, 5.17s, 8 Steps, Native Stereo Audio)

| Engine & Configuration | End-to-End Runtime | Peak VRAM | Notes |
| :--- | :---: | :---: | :--- |
| **ComfyUI 0.46 (SolAttn, Warm)** | 58.4s | 61.6 GB | Flexible node prototyping, high VRAM ceiling |
| **tela v0.4.2 (NVFP4, Pre-Fix)** | 66.0s | 25.8 GB | Halved VRAM but trailed ComfyUI by 8s before kernel rewrite |
| **tela v0.4.11 (NVFP4 + FP4 Attn)** | **31.6s** | **25.8 GB** | **1.85× faster** than ComfyUI; DiT denoising alone is 27.6s |
| **tela v0.4.11 + Dynamic 208-Factor LoRA** | **34.9s** | **25.95 GB** | Only `+3.28s` and `+148 MB` overhead — no weight re-baking |
| **tela v0.4.11 (`--vram-budget 6gb`)** | Zero-OOM streaming | **5.33 GB active** | Verified streaming execution for 6 GB consumer cards |

## ComfyUI vs. tela: When to Use Which

- **Use ComfyUI as your R&D lab**: Complex Three.js wireframe control graphs, multi-node experimental patches, custom ControlNet masks, and prompt iteration.
- **Use `tela` as your bare-metal production renderer**: Once your recipe is locked, `tela` removes Python/PyTorch overhead, slices VRAM in half, and lets you swap LoRAs dynamically at runtime without recompiling weights.

## Critical Download Pitfall to Avoid

Many RTX 3090 and RTX 4090 users accidentally download `MiniMax-H3-NVFP4` (12.8 GB), which targets Blackwell hardware FP4 tensor cores. On Ada / Ampere cards (`RTX 30/40`), always pick **`sfumato-ai/MiniMax-H3-INT4` (11.8 GB)** to avoid slow software fallback or launch errors.

## Official Links & Full Chinese Deep-Dive

- Official `tela` Releases: [github.com/sfumato-ai/tela/releases](https://github.com/sfumato-ai/tela/releases)
- Universal INT4 Checkpoint (RTX 30/40): [huggingface.co/sfumato-ai/MiniMax-H3-INT4](https://huggingface.co/sfumato-ai/MiniMax-H3-INT4)
- Blackwell NVFP4 Checkpoint (RTX 50): [huggingface.co/sfumato-ai/MiniMax-H3-NVFP4](https://huggingface.co/sfumato-ai/MiniMax-H3-NVFP4)
- Full Chinese guide with 1:1 Frame-62 blade micro-crops, PR-by-PR kernel breakdown, and persistent daemon commands is linked at the top of this page.
