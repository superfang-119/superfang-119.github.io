# superfang-119.github.io — MiniMax H3 Local GPU Benchmark & Field Guide Hub

Zero-dependency static SEO hub for **Fang Zhiwei ([@superfang119](https://x.com/superfang119))** — publishing hardware-verified **MiniMax H3** benchmarks, ComfyUI source audits, VRAM guides (`6 GB–96 GB`), and MIT open-source toolkits in both Chinese and English (`hreflang` paired).

- **Chinese Hub**: https://superfang-119.github.io/
- **English Benchmarks**: https://superfang-119.github.io/en/
- **AI UGC Prompt Builder**: https://superfang-119.github.io/minimax-h3-ugc-kit/
- **3D Wireframe Camera Studio**: https://superfang-119.github.io/comfyui-minimax-h3-3d-kit/

## Build & Verify (Pure Python 3 Standard Library)

```powershell
# Sync newly published Markdown + static images from local_sources.json (gitignored), build HTML/sitemap/RSS & run checks
python build_site.py --sync --check

# Rebuild from repo content/ only & verify SEO/JSON-LD/assets/privacy
python build_site.py --check
```

## Publishing a New Article

1. Add the article's local Markdown path to your gitignored `local_sources.json` under `"sources"`.
2. Add an English summary Markdown under `content/en/<slug>.md` and register metadata + FAQ entries in `site_manifest.json`.
3. Run `python build_site.py --sync --check` and push to `main`. GitHub Pages publishes automatically and updates `sitemap.xml` and `feed.xml`.
