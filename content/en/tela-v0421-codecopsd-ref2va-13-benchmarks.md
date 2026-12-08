## Executive Summary: Cutting MiniMax H3 Ref2VA from 318s to 40s (13 Controlled Runs)

Multi-reference video generation (**Ref2VA** — feeding a character sheet, a scene image, and a 5-second motion reference video into MiniMax H3) is notoriously heavy in ComfyUI: **318.4 seconds (5m 18s)** and **51.6 GB peak VRAM** on a 768p clip, crashing 24 GB cards outright.

We ran **13 same-seed controlled benchmarks** (`1344×768`, 124 frames / 5.17s, 6 steps, native audio) comparing **ComfyUI 0.47**, **ComfyUI + Adobe CodecOPSD**, and **`sfumato-ai/tela v0.4.21`** (which fuses CodecOPSD pruning, native spatial pruning, and attention caching into C++20/CUDA) — including strict **1:1 equal-pixel tests**, **12 GB / 16 GB VRAM cap tests**, and **native Chinese speech integrity verification**.

## Dual-Ruler Speed & VRAM Comparison (No Hidden Downscaling)

Cross-engine benchmarks often mislead readers by quietly downscaling reference videos. Here are both rulers side-by-side:

| Benchmark Configuration | Reference Resolution Mode | Total Time | Peak VRAM | Speedup vs. ComfyUI Full |
| :--- | :--- | :---: | :---: | :---: |
| **ComfyUI 0.47 Full Baseline** | Full 1:1 Ref Tokens | 318.4s | 51.6 GB | 1.00× |
| **ComfyUI 0.47 + CodecOPSD Plugin** | Full 1:1 + H.264 Pruning (-85% tokens) | 120.7s | 47.7 GB | 2.64× |
| **tela v0.4.21 (1:1 Full, No Pruning)** | Strict 1:1 Pixel Match | 94.2s | 25.0 GB | 3.38× |
| **tela v0.4.21 (1:1 + Native Prune + LoRA)** | Strict 1:1 Pixel Match | **86.7s** | **24.1 GB** | **3.67×** (1.39× faster than ComfyUI+CodecOPSD) |
| **tela v0.4.21 Default Guide (Warm Cache)** | Smart Guide Scale (~21% ref tokens) | **40.2s** | **23.2 GB** | **7.92×** |
| **tela v0.4.21 Hard-Capped at 16 GB VRAM** | Default Guide (11.4 GB resident, zero swap) | **42.8s** | **<= 16 GB** | **7.44×** |
| **tela v0.4.21 Hard-Capped at 12 GB VRAM** | Default Guide (8.9 GB resident, auto stream) | **60.0s** | **<= 12 GB** | **5.31×** |

## Two Visual Pitfalls Caught Under 1:1 Inspection

1. **Do NOT rely on pure cache-only acceleration blindly**: While numerically fast, visual inspection revealed the character's **red wrist guards completely vanished** under pure cache-only mode.
2. **Do NOT skip the 2.6 GB CodecOPSD LoRA (zero-LoRA bare pruning)**: Bare pruning saves disk download but erases facial expression intensity — turning an open-mouth martial arts shout during a punch into a tight closed-lip face and muting punch energy.

## Does the Silent-Trained CodecOPSD LoRA Mute Native Dialogue?

No. Controlled 768p native-speech tests verified **audio envelope correlation of 0.9574** and a loudness delta of just **0.04 dB** with intact word-for-word intelligibility.

## GPU Recommendations for Multi-Reference MiniMax H3

- **12 GB Consumer GPUs (RTX 4070 / 5070 Ti Laptop)**: Run `tela v0.4.21` with `--vram-budget 12gb` — 60.0s per 5s 768p Ref2VA clip with zero quality degradation.
- **16 GB Consumer GPUs (RTX 5060 Ti)**: `--vram-budget 16gb` holds the 11.4 GB model fully resident with zero paging (**42.8s** per clip).
- **24 GB+ GPUs (RTX 3090/4090/5090)**: Daily production runs in **40.2s** (`23.2 GB` peak), or switch to strict 1:1 mode (**86.7s**) when maximum micro-detail parity is needed.
