#!/usr/bin/env python3
"""Minimal zero-dependency static SEO site generator for superfang-119.github.io.

Usage:
  python build_site.py --sync --check   # Sync from local_sources.json (if present), build HTML/sitemap/RSS, run strict SEO & privacy checks
  python build_site.py --check          # Build from repo content/ only and verify
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
MANIFEST_PATH = ROOT / "site_manifest.json"
LOCAL_SOURCES_PATH = ROOT / "local_sources.json"

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
VIDEO_EXTS = {".mp4", ".mov", ".webm"}

FORBIDDEN_PATTERNS = [
    (re.compile(r"[A-Za-z]:\\(?:Users|codexproject|ai)\\", re.I), "Windows drive path leak"),
    (re.compile(r"file:///", re.I), "file:/// URI leak"),
    (re.compile(r"127\.0\.0\.1|192\.168\.\d+\.\d+", re.I), "Private IP leak"),
    (re.compile(r"localvramlab", re.I), "Cross-account @localvramlab leak"),
]


def parse_frontmatter(md_text: str) -> tuple[dict[str, str], str]:
    text = md_text.replace("\r\n", "\n")
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    raw_fm = text[4:end]
    body = text[end + 5 :].lstrip("\n")
    meta: dict[str, str] = {}
    for line in raw_fm.split("\n"):
        if ":" in line and not line.startswith((" ", "\t")):
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta, body


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", name)
    return cleaned.strip("_") or "image.png"


def sync_from_local_sources(manifest: dict[str, Any]) -> None:
    if not LOCAL_SOURCES_PATH.exists():
        print("[sync] local_sources.json not found; skipping sync and building from repo content/.")
        return
    local_cfg = json.loads(LOCAL_SOURCES_PATH.read_text(encoding="utf-8"))
    sources: dict[str, str] = local_cfg.get("sources", {})

    for art in manifest["articles"]:
        if art.get("draft"):
            continue
        slug = art["slug"]
        if slug not in sources:
            continue
        src_md = Path(sources[slug])
        if not src_md.exists():
            print(f"[sync][WARN] Missing source md for {slug}: {src_md}")
            continue
        raw_text = src_md.read_text(encoding="utf-8")
        fm, body = parse_frontmatter(raw_text)
        src_dir = src_md.parent
        asset_dir = ROOT / "assets" / slug
        asset_dir.mkdir(parents=True, exist_ok=True)

        # Copy cover image if declared in frontmatter
        cover_src_rel = fm.get("cover", "")
        if cover_src_rel:
            cover_src = (src_dir / cover_src_rel).resolve()
            if cover_src.exists() and cover_src.suffix.lower() in IMAGE_EXTS:
                cover_dst = ROOT / art["cover_rel"]
                cover_dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(cover_src, cover_dst)

        # Rewrite markdown media references
        def repl_media(match: re.Match[str]) -> str:
            alt = match.group(1).strip()
            rel_target = match.group(2).strip()
            if rel_target.startswith(("http://", "https://")):
                return match.group(0)
            src_file = (src_dir / rel_target).resolve()
            ext = src_file.suffix.lower()
            if ext in VIDEO_EXTS:
                return f"[VIDEO_CARD: {alt or '在 X 原帖观看 48kHz 原声实拍对比视频'}]"
            if ext in IMAGE_EXTS and src_file.exists():
                dst_name = sanitize_filename(src_file.name)
                shutil.copy2(src_file, asset_dir / dst_name)
                return f"![{alt}](/assets/{slug}/{dst_name})"
            return f"![{alt}]({rel_target})"

        rewritten = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", repl_media, body)
        rewritten = re.sub(r"\b127\.0\.0\.1:(\d+)\b", r"<local-host>:\1", rewritten)
        rewritten = re.sub(r"\b127\.0\.0\.1\b", "<local-host>", rewritten)
        zh_dst = ROOT / art["zh_md"]
        zh_dst.parent.mkdir(parents=True, exist_ok=True)
        zh_dst.write_text(rewritten.strip() + "\n", encoding="utf-8")
        print(f"[sync] Synced {slug} -> {art['zh_md']}")


def inline_md(text: str) -> str:
    # Protect inline code first
    code_tokens: list[str] = []

    def stash_code(m: re.Match[str]) -> str:
        code_tokens.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"@@CODE{len(code_tokens) - 1}@@"

    s = re.sub(r"`([^`]+)`", stash_code, text)
    s = html.escape(s)

    # Markdown links [text](url)
    def repl_link(m: re.Match[str]) -> str:
        label = m.group(1)
        url = html.unescape(m.group(2))
        ext = ' target="_blank" rel="noopener noreferrer"' if url.startswith(("http://", "https://")) else ""
        return f'<a href="{html.escape(url, quote=True)}"{ext}>{label}</a>'

    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", repl_link, s)
    # Bold & Italic
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)

    for idx, tok in enumerate(code_tokens):
        s = s.replace(f"@@CODE{idx}@@", tok)
    return s


def slugify_heading(text: str, counter: int) -> str:
    ascii_part = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return f"sec-{counter}-{ascii_part[:36]}" if ascii_part else f"sec-{counter}"


def render_markdown(md_text: str, x_url: str, lang: str) -> tuple[str, list[tuple[str, str]]]:
    lines = md_text.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    toc: list[tuple[str, str]] = []
    i = 0
    sec_counter = 0

    def flush_para(buf: list[str]) -> None:
        if not buf:
            return
        joined = " ".join(x.strip() for x in buf if x.strip())
        if joined:
            out.append(f"<p>{inline_md(joined)}</p>")
        buf.clear()

    para_buf: list[str] = []

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            flush_para(para_buf)
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            flush_para(para_buf)
            lang_hint = stripped[3:].strip()
            code_lines: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            cls = f' class="lang-{html.escape(lang_hint)}"' if lang_hint else ""
            out.append(f"<pre><code{cls}>{html.escape(chr(10).join(code_lines))}</code></pre>")
            continue

        # Horizontal rule
        if stripped in ("---", "***", "___"):
            flush_para(para_buf)
            out.append("<hr />")
            i += 1
            continue

        # Headings
        hm = re.match(r"^(#{2,4})\s+(.+)$", stripped)
        if hm:
            flush_para(para_buf)
            level = len(hm.group(1))
            title_raw = hm.group(2).strip()
            sec_counter += 1
            hid = slugify_heading(title_raw, sec_counter)
            if level == 2:
                toc.append((hid, title_raw))
            out.append(f'<h{level} id="{hid}">{inline_md(title_raw)}</h{level}>')
            i += 1
            continue

        # Video card placeholder
        vm = re.match(r"^\[VIDEO_CARD:\s*(.+?)\]$", stripped)
        if vm:
            flush_para(para_buf)
            cap = vm.group(1).strip()
            btn_txt = "在 X 原帖观看 48kHz 原声对比视频 →" if lang == "zh" else "Watch 48kHz Native-Audio Comparison Video on X →"
            badge_txt = "48kHz 原声实拍演示" if lang == "zh" else "48kHz Native-Audio Video Proof"
            out.append(
                f'<div class="video-cta">'
                f'<span class="v-badge">{badge_txt}</span>'
                f'<div class="v-title">{html.escape(cap)}</div>'
                f'<a class="v-btn" href="{html.escape(x_url, quote=True)}" target="_blank" rel="noopener noreferrer">{btn_txt}</a>'
                f"</div>"
            )
            i += 1
            continue

        # Bare X status URL line
        if re.match(r"^https://x\.com/[A-Za-z0-9_]+/status/\d+$", stripped):
            flush_para(para_buf)
            lbl = "点击前往 X 查看嵌入式原声实拍演示 →" if lang == "zh" else "Open Embedded Video Demo on X →"
            out.append(
                f'<div class="video-cta">'
                f'<span class="v-badge">X Native Video</span>'
                f'<div class="v-title">{html.escape(stripped)}</div>'
                f'<a class="v-btn" href="{html.escape(stripped, quote=True)}" target="_blank" rel="noopener noreferrer">{lbl}</a>'
                f"</div>"
            )
            i += 1
            continue

        # Standalone image line
        im = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", stripped)
        if im:
            flush_para(para_buf)
            alt = im.group(1).strip()
            src = im.group(2).strip()
            cap_html = f"<figcaption>{html.escape(alt)}</figcaption>" if alt else ""
            out.append(
                f'<figure class="media-fig">'
                f'<img src="{html.escape(src, quote=True)}" alt="{html.escape(alt, quote=True)}" loading="lazy" />'
                f"{cap_html}</figure>"
            )
            i += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            flush_para(para_buf)
            bq_lines: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                bq_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            bq_html, _ = render_markdown("\n".join(bq_lines), x_url, lang)
            out.append(f"<blockquote>{bq_html}</blockquote>")
            continue

        # Markdown Table
        if "|" in stripped and i + 1 < len(lines) and re.match(r"^\|?[\s:\-]+\|[\s:\-|]+$", lines[i + 1].strip()):
            flush_para(para_buf)
            header_cells = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and "|" in lines[i].strip() and lines[i].strip():
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            thead = "".join(f"<th>{inline_md(c)}</th>" for c in header_cells)
            tbody = "".join("<tr>" + "".join(f"<td>{inline_md(c)}</td>" for c in r) + "</tr>" for r in rows)
            out.append(f'<div class="table-wrap"><table><thead><tr>{thead}</tr></thead><tbody>{tbody}</tbody></table></div>')
            continue

        # Unordered list (- , * , · )
        if re.match(r"^(?:[-*·])\s+.+", stripped):
            flush_para(para_buf)
            items: list[str] = []
            while i < len(lines) and re.match(r"^(?:[-*·])\s+.+", lines[i].strip()):
                items.append(re.sub(r"^(?:[-*·])\s+", "", lines[i].strip()))
                i += 1
            out.append("<ul>" + "".join(f"<li>{inline_md(it)}</li>" for it in items) + "</ul>")
            continue

        # Ordered list (1. )
        if re.match(r"^\d+\.\s+.+", stripped):
            flush_para(para_buf)
            items = []
            while i < len(lines) and re.match(r"^\d+\.\s+.+", lines[i].strip()):
                items.append(re.sub(r"^\d+\.\s+", "", lines[i].strip()))
                i += 1
            out.append("<ol>" + "".join(f"<li>{inline_md(it)}</li>" for it in items) + "</ol>")
            continue

        para_buf.append(stripped)
        i += 1

    flush_para(para_buf)
    return "\n".join(out), toc


BASE_CSS = """
:root {
  --bg: #F8FAFC;
  --surface: #FFFFFF;
  --soft: #F1F5F9;
  --ink: #0F172A;
  --muted: #475569;
  --border: #E2E8F0;
  --brand: #2563EB;
  --brand-soft: #EFF6FF;
  --ok: #059669;
  --ok-soft: #ECFDF5;
  --code-bg: #0F172A;
  --code-ink: #E2E8F0;
  --r: 16px;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "HarmonyOS Sans SC", "Microsoft YaHei", sans-serif;
  background: var(--bg);
  color: var(--ink);
  line-height: 1.75;
  -webkit-font-smoothing: antialiased;
}
a { color: var(--brand); text-decoration: none; }
a:hover { text-decoration: underline; }
.topbar {
  position: sticky; top: 0; z-index: 40;
  background: rgba(255,255,255,0.94);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--border);
}
.topbar-in {
  max-width: 1080px; margin: 0 auto; padding: 12px 20px;
  display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
}
.brand { font-weight: 800; font-size: 16px; color: var(--ink); display: flex; align-items: center; gap: 8px; }
.brand-dot { width: 10px; height: 10px; border-radius: 50%; background: var(--brand); display: inline-block; }
.nav { display: flex; gap: 14px; align-items: center; font-size: 13px; font-weight: 600; flex-wrap: wrap; }
.pill {
  border: 1px solid var(--border); background: var(--surface); color: var(--ink);
  padding: 4px 11px; border-radius: 999px; font-size: 12px; font-weight: 700;
}
.pill.x { background: #0F172A; color: #FFFFFF; border-color: #0F172A; }
.wrap { max-width: 1080px; margin: 0 auto; padding: 28px 20px 72px; }
.wrap.article { max-width: 860px; }
.hero {
  background: var(--surface); border: 1px solid var(--border); border-radius: var(--r);
  padding: 28px; box-shadow: 0 10px 28px rgba(15,23,42,0.05); margin-bottom: 28px;
}
.eyebrow {
  display: inline-block; font-size: 12px; font-weight: 700; color: var(--brand);
  background: var(--brand-soft); padding: 3px 10px; border-radius: 999px; margin-bottom: 10px;
}
h1 { margin: 0 0 12px; font-size: clamp(24px, 3.6vw, 34px); line-height: 1.28; letter-spacing: -0.02em; }
.lead { margin: 0 0 16px; color: var(--muted); font-size: 15px; }
.meta-row { display: flex; gap: 12px; flex-wrap: wrap; font-size: 13px; color: var(--muted); margin-bottom: 16px; }
.cta-bar {
  display: flex; gap: 10px; flex-wrap: wrap; align-items: center;
  padding: 14px 16px; border-radius: 12px; background: var(--brand-soft); border: 1px solid #BFDBFE;
  margin: 18px 0;
}
.btn {
  display: inline-block; padding: 8px 15px; border-radius: 10px; font-size: 13px; font-weight: 700;
  background: var(--surface); color: var(--ink); border: 1px solid var(--border);
}
.btn.primary { background: var(--brand); color: #FFF; border-color: var(--brand); }
.btn.dark { background: #0F172A; color: #FFF; border-color: #0F172A; }
.cover-img { width: 100%; border-radius: 14px; border: 1px solid var(--border); display: block; margin: 16px 0 6px; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 18px; }
.card {
  background: var(--surface); border: 1px solid var(--border); border-radius: var(--r);
  overflow: hidden; display: flex; flex-direction: column;
  box-shadow: 0 4px 14px rgba(15,23,42,0.03);
}
.card img { width: 100%; aspect-ratio: 5/2; object-fit: cover; display: block; border-bottom: 1px solid var(--border); }
.card-body { padding: 18px; display: flex; flex-direction: column; gap: 8px; flex: 1; }
.card-cat { font-size: 11px; font-weight: 700; color: var(--brand); text-transform: uppercase; letter-spacing: 0.04em; }
.card-title { margin: 0; font-size: 17px; line-height: 1.4; }
.card-title a { color: var(--ink); }
.card-desc { margin: 0; font-size: 13px; color: var(--muted); flex: 1; }
.card-foot { display: flex; justify-content: space-between; align-items: center; font-size: 12px; color: var(--muted); padding-top: 8px; border-top: 1px solid var(--border); }
.sec-h { font-size: 22px; margin: 32px 0 14px; letter-spacing: -0.01em; }
.toc {
  background: var(--surface); border: 1px solid var(--border); border-radius: 14px;
  padding: 16px 20px; margin: 18px 0 26px;
}
.toc strong { display: block; font-size: 13px; margin-bottom: 8px; color: var(--muted); }
.toc ul { margin: 0; padding-left: 18px; font-size: 14px; }
.toc li { margin: 4px 0; }
.prose {
  background: var(--surface); border: 1px solid var(--border); border-radius: var(--r);
  padding: 28px; box-shadow: 0 4px 18px rgba(15,23,42,0.03);
}
.prose h2 { font-size: 22px; margin: 34px 0 12px; padding-top: 14px; border-top: 1px solid var(--border); line-height: 1.35; }
.prose h2:first-child { margin-top: 0; padding-top: 0; border-top: none; }
.prose h3 { font-size: 18px; margin: 24px 0 10px; line-height: 1.4; }
.prose p { margin: 0 0 14px; font-size: 15.5px; }
.prose ul, .prose ol { margin: 0 0 16px; padding-left: 22px; font-size: 15px; }
.prose li { margin: 6px 0; }
.prose blockquote {
  margin: 18px 0; padding: 14px 18px; border-left: 4px solid var(--brand);
  background: var(--soft); border-radius: 0 12px 12px 0;
}
.prose blockquote p:last-child { margin-bottom: 0; }
.prose code { background: var(--soft); padding: 2px 6px; border-radius: 6px; font-size: 0.9em; font-family: ui-monospace, SFMono-Regular, Consolas, monospace; }
.prose pre { background: var(--code-bg); color: var(--code-ink); padding: 16px; border-radius: 12px; overflow-x: auto; font-size: 13px; line-height: 1.55; }
.prose pre code { background: none; padding: 0; color: inherit; }
.media-fig { margin: 22px 0; }
.media-fig img { width: 100%; border-radius: 12px; border: 1px solid var(--border); display: block; }
.media-fig figcaption { font-size: 12.5px; color: var(--muted); text-align: center; margin-top: 8px; }
.video-cta {
  margin: 20px 0; padding: 16px 18px; border-radius: 14px;
  background: #0F172A; color: #F8FAFC;
  display: flex; flex-direction: column; gap: 8px;
}
.v-badge { font-size: 11px; font-weight: 700; color: #38BDF8; text-transform: uppercase; letter-spacing: 0.05em; }
.v-title { font-size: 14px; font-weight: 600; color: #E2E8F0; }
.v-btn { align-self: flex-start; background: #2563EB; color: #FFF; padding: 7px 14px; border-radius: 9px; font-size: 13px; font-weight: 700; }
.table-wrap { overflow-x: auto; margin: 18px 0; }
table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
th, td { border-bottom: 1px solid var(--border); padding: 9px 10px; text-align: left; }
th { background: var(--soft); font-weight: 700; }
.faq-box { background: var(--surface); border: 1px solid var(--border); border-radius: var(--r); padding: 24px; margin-top: 26px; }
.faq-box h2 { margin: 0 0 12px; font-size: 20px; }
.faq-item { border-bottom: 1px solid var(--border); padding: 12px 0; }
.faq-item:last-child { border-bottom: none; }
.faq-item h3 { margin: 0 0 6px; font-size: 15.5px; }
.faq-item p { margin: 0; font-size: 14px; color: var(--muted); }
.rel-box { margin-top: 28px; }
.breadcrumb { font-size: 13px; color: var(--muted); margin-bottom: 14px; }
footer {
  margin-top: 44px; padding-top: 20px; border-top: 1px solid var(--border);
  font-size: 13px; color: var(--muted); display: flex; justify-content: space-between; flex-wrap: wrap; gap: 12px;
}
@media (max-width: 640px) {
  .prose, .hero { padding: 18px; }
}
""".strip()


def page_shell(
    *,
    lang_attr: str,
    title: str,
    description: str,
    keywords: list[str],
    canonical: str,
    zh_url: str,
    en_url: str,
    og_image: str,
    og_type: str,
    json_ld: dict[str, Any],
    brand: str,
    home_href: str,
    alt_href: str,
    alt_label: str,
    x_url: str,
    x_handle: str,
    body_html: str,
    base_url: str = "https://835213.xyz",
    article_mode: bool = False,
) -> str:
    kw_str = ", ".join(keywords)
    wrap_cls = "wrap article" if article_mode else "wrap"
    og_locale = "zh_CN" if lang_attr == "zh-CN" else "en_US"
    alt_locale = "en_US" if lang_attr == "zh-CN" else "zh_CN"
    ld_json = json.dumps(json_ld, ensure_ascii=False, indent=2)
    return f"""<!DOCTYPE html>
<html lang="{lang_attr}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description, quote=True)}" />
  <meta name="keywords" content="{html.escape(kw_str, quote=True)}" />
  <meta name="robots" content="index, follow" />
  <link rel="canonical" href="{html.escape(canonical, quote=True)}" />
  <link rel="alternate" hreflang="zh-CN" href="{html.escape(zh_url, quote=True)}" />
  <link rel="alternate" hreflang="en" href="{html.escape(en_url, quote=True)}" />
  <link rel="alternate" hreflang="x-default" href="{html.escape(zh_url, quote=True)}" />
  <link rel="alternate" type="application/rss+xml" title="MiniMax H3 Lab RSS" href="/feed.xml" />
  <meta property="og:type" content="{og_type}" />
  <meta property="og:locale" content="{og_locale}" />
  <meta property="og:locale:alternate" content="{alt_locale}" />
  <meta property="og:title" content="{html.escape(title, quote=True)}" />
  <meta property="og:description" content="{html.escape(description, quote=True)}" />
  <meta property="og:url" content="{html.escape(canonical, quote=True)}" />
  <meta property="og:image" content="{html.escape(og_image, quote=True)}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:site" content="{html.escape(x_handle, quote=True)}" />
  <meta name="twitter:title" content="{html.escape(title, quote=True)}" />
  <meta name="twitter:description" content="{html.escape(description, quote=True)}" />
  <meta name="twitter:image" content="{html.escape(og_image, quote=True)}" />
  <script type="application/ld+json">
{ld_json}
  </script>
  <style>
{BASE_CSS}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-in">
      <a class="brand" href="{home_href}"><span class="brand-dot"></span><span>{html.escape(brand)}</span></a>
      <nav class="nav" aria-label="Main navigation">
        <a href="{home_href}">{"首页" if lang_attr == "zh-CN" else "Home"}</a>
        <a href="{html.escape(base_url.rstrip('/'), quote=True)}/minimax-h3-ugc-kit/{"en/" if lang_attr == "en" else ""}">AI UGC Kit</a>
        <a href="{html.escape(base_url.rstrip('/'), quote=True)}/comfyui-minimax-h3-3d-kit/">3D Wireframe Kit</a>
        <a class="pill" href="{alt_href}">{alt_label}</a>
        <a class="pill x" href="{html.escape(x_url, quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(x_handle)}</a>
      </nav>
    </div>
  </header>
  <main class="{wrap_cls}">
{body_html}
    <footer>
      <span>{"方知微 MiniMax H3 本地制片实验室 · 全部数据源自真机同种子实测" if lang_attr == "zh-CN" else "Fang Zhiwei · MiniMax H3 Local GPU Lab · Same-Seed Hardware-Verified Benchmarks"}</span>
      <span><a href="{html.escape(x_url, quote=True)}" target="_blank" rel="noopener noreferrer">X ({html.escape(x_handle)})</a> · <a href="https://github.com/superfang-119" target="_blank" rel="noopener noreferrer">GitHub</a> · <a href="/sitemap.xml">Sitemap</a> · <a href="/feed.xml">RSS</a></span>
    </footer>
  </main>
</body>
</html>
"""


def build_article_pages(manifest: dict[str, Any], published_articles: list[dict[str, Any]]) -> None:
    site = manifest["site"]
    base = site["base_url"].rstrip("/")

    for art in published_articles:
        slug = art["slug"]
        zh_url = f"{base}/zh/{slug}/"
        en_url = f"{base}/en/{slug}/"
        cover_url = f"{base}/{art['cover_rel'].lstrip('/')}"
        cover_src = "/" + art["cover_rel"].lstrip("/")
        others = [a for a in published_articles if a["slug"] != slug][:3]

        for lang in ("zh", "en"):
            is_zh = lang == "zh"
            md_path = ROOT / (art["zh_md"] if is_zh else art["en_md"])
            md_raw = md_path.read_text(encoding="utf-8")
            body_html, toc = render_markdown(md_raw, art["x_article_url"], lang)

            title = art["title_zh"] if is_zh else art["title_en"]
            desc = art["description_zh"] if is_zh else art["description_en"]
            cat = art["category_zh"] if is_zh else art["category_en"]
            faqs = art.get("faq_zh" if is_zh else "faq_en", [])
            keywords = art.get("keywords_zh" if is_zh else "keywords_en", [])

            toc_html = ""
            if len(toc) >= 2:
                toc_items = "".join(f'<li><a href="#{hid}">{html.escape(t)}</a></li>' for hid, t in toc)
                toc_html = f'<nav class="toc" aria-label="Table of contents"><strong>{"本文目录" if is_zh else "On This Page"}</strong><ul>{toc_items}</ul></nav>'

            faq_html = ""
            if faqs:
                f_items = "".join(
                    f'<div class="faq-item"><h3>{html.escape(f["q"])}</h3><p>{html.escape(f["a"])}</p></div>'
                    for f in faqs
                )
                faq_html = f'<section class="faq-box"><h2>{"常见实操问答（FAQ）" if is_zh else "Frequently Asked Questions"}</h2>{f_items}</section>'

            rel_cards = "".join(
                f'<article class="card"><div class="card-body">'
                f'<span class="card-cat">{html.escape(o["category_zh" if is_zh else "category_en"])}</span>'
                f'<h3 class="card-title"><a href="/{lang}/{o["slug"]}/">{html.escape(o["title_zh" if is_zh else "title_en"])}</a></h3>'
                f'<p class="card-desc">{html.escape(o["description_zh" if is_zh else "description_en"])}</p>'
                f"</div></article>"
                for o in others
            )
            rel_html = f'<section class="rel-box"><h2 class="sec-h">{"延伸阅读与同系列实测" if is_zh else "More MiniMax H3 Local Benchmarks"}</h2><div class="grid">{rel_cards}</div></section>'

            x_cta_top = (
                f'<div class="cta-bar">'
                f'<a class="btn dark" href="{html.escape(art["x_article_url"], quote=True)}" target="_blank" rel="noopener noreferrer">'
                f'{"在 X 查看原长文与 48kHz 视频讨论 →" if is_zh else "Read Original X Article & Watch 48kHz Videos →"}</a>'
                f'<a class="btn primary" href="{html.escape(site["x_url"], quote=True)}" target="_blank" rel="noopener noreferrer">'
                f'{"关注 @superfang119 获取最新实测" if is_zh else "Follow @superfang119 on X"}</a>'
                f'<a class="btn" href="/{"en" if is_zh else "zh"}/{slug}/">'
                f'{"Switch to English Summary" if is_zh else "阅读完整中文实测全文"}</a>'
                f"</div>"
            )

            breadcrumb_html = (
                f'<div class="breadcrumb"><a href="{"/" if is_zh else "/en/"}">{"首页" if is_zh else "Home"}</a>'
                f' / {html.escape(cat)} / {html.escape(art["date_published"])}</div>'
            )

            main_html = f"""
{breadcrumb_html}
<header class="hero">
  <span class="eyebrow">{html.escape(cat)}</span>
  <h1>{html.escape(title)}</h1>
  <p class="lead">{html.escape(desc)}</p>
  <div class="meta-row">
    <span>{"作者：方知微 (@superfang119)" if is_zh else "Author: Fang Zhiwei (@superfang119)"}</span>
    <span>{"发布：" if is_zh else "Published: "}{art["date_published"]}</span>
    <span>{"更新：" if is_zh else "Updated: "}{art["date_modified"]}</span>
  </div>
  {x_cta_top}
  <img class="cover-img" src="{html.escape(cover_src, quote=True)}" alt="{html.escape(title, quote=True)}" />
</header>
{toc_html}
<article class="prose">
{body_html}
</article>
{faq_html}
<div class="cta-bar" style="margin-top:26px;">
  <span><strong>{"想看完整视频例证、一楼源码链接或参与评论区实战交流？" if is_zh else "Want the embedded 48kHz comparison videos, extra benchmarks, or live Q&A?"}</strong></span>
  <a class="btn dark" href="{html.escape(art["x_status_url"], quote=True)}" target="_blank" rel="noopener noreferrer">{"前往 X 原帖参与讨论 →" if is_zh else "Join the Discussion on X →"}</a>
</div>
{rel_html}
"""
            graph: list[dict[str, Any]] = [
                {
                    "@type": "TechArticle",
                    "headline": title,
                    "description": desc,
                    "image": [cover_url],
                    "datePublished": art["date_published"],
                    "dateModified": art["date_modified"],
                    "inLanguage": "zh-CN" if is_zh else "en",
                    "mainEntityOfPage": zh_url if is_zh else en_url,
                    "keywords": ", ".join(keywords),
                    "author": {
                        "@type": "Person",
                        "name": "方知微 (Fang Zhiwei)" if is_zh else "Fang Zhiwei",
                        "url": site["x_url"],
                        "sameAs": [site["x_url"], site["github_url"], base + "/"],
                    },
                    "publisher": {
                        "@type": "Person",
                        "name": "Fang Zhiwei",
                        "url": base + "/",
                    },
                },
                {
                    "@type": "BreadcrumbList",
                    "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "首页" if is_zh else "Home", "item": f"{base}/" if is_zh else f"{base}/en/"},
                        {"@type": "ListItem", "position": 2, "name": title, "item": zh_url if is_zh else en_url},
                    ],
                },
            ]
            if faqs:
                graph.append(
                    {
                        "@type": "FAQPage",
                        "mainEntity": [
                            {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
                            for f in faqs
                        ],
                    }
                )

            full_html = page_shell(
                lang_attr="zh-CN" if is_zh else "en",
                title=f"{title} | {site['brand_zh' if is_zh else 'brand_en']}",
                description=desc,
                keywords=keywords,
                canonical=zh_url if is_zh else en_url,
                zh_url=zh_url,
                en_url=en_url,
                og_image=cover_url,
                og_type="article",
                json_ld={"@context": "https://schema.org", "@graph": graph},
                brand=site["brand_zh" if is_zh else "brand_en"],
                home_href="/" if is_zh else "/en/",
                alt_href=f"/en/{slug}/" if is_zh else f"/zh/{slug}/",
                alt_label="EN" if is_zh else "中文",
                x_url=site["x_url"],
                x_handle=site["x_handle"],
                body_html=main_html,
                base_url=base,
                article_mode=True,
            )
            out_dir = ROOT / lang / slug
            out_dir.mkdir(parents=True, exist_ok=True)
            (out_dir / "index.html").write_text(full_html, encoding="utf-8")


def build_home_pages(manifest: dict[str, Any], published_articles: list[dict[str, Any]]) -> None:
    site = manifest["site"]
    base = site["base_url"].rstrip("/")
    og_img = f"{base}/{published_articles[0]['cover_rel'].lstrip('/')}" if published_articles else f"{base}/minimax-h3-ugc-kit/assets/board_01_assets.jpg"

    for lang in ("zh", "en"):
        is_zh = lang == "zh"
        art_cards = []
        for a in published_articles:
            t = a["title_zh"] if is_zh else a["title_en"]
            d = a["description_zh"] if is_zh else a["description_en"]
            c = a["category_zh"] if is_zh else a["category_en"]
            href = f"/{lang}/{a['slug']}/"
            cover = "/" + a["cover_rel"].lstrip("/")
            art_cards.append(
                f'<article class="card">'
                f'<a href="{href}"><img src="{html.escape(cover, quote=True)}" alt="{html.escape(t, quote=True)}" loading="lazy" /></a>'
                f'<div class="card-body">'
                f'<span class="card-cat">{html.escape(c)}</span>'
                f'<h3 class="card-title"><a href="{href}">{html.escape(t)}</a></h3>'
                f'<p class="card-desc">{html.escape(d)}</p>'
                f'<div class="card-foot"><span>{a["date_published"]}</span><a href="{href}">{"阅读全文 →" if is_zh else "Read Benchmark →"}</a></div>'
                f"</div></article>"
            )

        tool_cards = []
        for t in manifest.get("tools", []):
            name = t["name_zh"] if is_zh else t["name_en"]
            desc = t["desc_zh"] if is_zh else t["desc_en"]
            turl = t["url_zh"] if is_zh else t["url_en"]
            tool_cards.append(
                f'<article class="card"><div class="card-body">'
                f'<span class="card-cat">Open-Source Toolkit (MIT)</span>'
                f'<h3 class="card-title"><a href="{html.escape(turl, quote=True)}">{html.escape(name)}</a></h3>'
                f'<p class="card-desc">{html.escape(desc)}</p>'
                f'<div class="card-foot"><a href="{html.escape(turl, quote=True)}">{"打开在线工具 →" if is_zh else "Open Live Tool →"}</a>'
                f'<a href="{html.escape(t["repo"], quote=True)}" target="_blank" rel="noopener noreferrer">GitHub</a></div>'
                f"</div></article>"
            )

        hero_title = (
            "MiniMax H3 本地开源制片实测库 &amp; 开源工具集"
            if is_zh
            else "MiniMax H3 Local GPU Benchmarks, Field Guides &amp; Open-Source Kits"
        )
        hero_lead = (
            "所有文章均源自本地显卡控制变量同种子实测，涵盖 ComfyUI / tela / CodecOPSD 提速、6GB–96GB 显存选型、Three.js 3D 线框控镜与 AI 短剧画质去假修复。完整视频对比与日常实时更新同步发布在 X (@superfang119)。"
            if is_zh
            else "Same-seed hardware benchmarks, ComfyUI source audits, VRAM sizing guides (6 GB to 96 GB), Three.js 3D camera control thresholds, and MIT open-source toolkits for local MiniMax H3 video production by Fang Zhiwei (@superfang119)."
        )

        body = f"""
<section class="hero">
  <span class="eyebrow">{"MiniMax H3 工业制片与本地全栈应用" if is_zh else "100% Open-Weight Local Video Engineering"}</span>
  <h1>{hero_title}</h1>
  <p class="lead">{hero_lead}</p>
  <div class="cta-bar">
    <a class="btn primary" href="/{lang}/minimax-h3-master-index-133/">{"浏览 133 篇本地实作总索引 →" if is_zh else "Browse 133-Guide Master Index →"}</a>
    <a class="btn dark" href="{html.escape(site["x_url"], quote=True)}" target="_blank" rel="noopener noreferrer">{"关注 X 主号 @superfang119" if is_zh else "Follow @superfang119 on X"}</a>
    <a class="btn" href="{"/en/" if is_zh else "/"}">{"English Benchmarks" if is_zh else "中文完整实测站"}</a>
  </div>
</section>

<h2 class="sec-h">{"精选本地实测与排雷长文" if is_zh else "Featured Same-Seed Benchmarks & Field Guides"}</h2>
<section class="grid">
{"".join(art_cards)}
</section>

<h2 class="sec-h">{"免费开源在线工具套件（MIT）" if is_zh else "Free MIT Open-Source Interactive Kits"}</h2>
<section class="grid">
{"".join(tool_cards)}
</section>
"""
        json_ld = {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "WebSite",
                    "name": site["brand_zh" if is_zh else "brand_en"],
                    "url": f"{base}/" if is_zh else f"{base}/en/",
                    "inLanguage": "zh-CN" if is_zh else "en",
                    "description": site["tagline_zh" if is_zh else "tagline_en"],
                },
                {
                    "@type": "Person",
                    "name": "方知微 (Fang Zhiwei)" if is_zh else "Fang Zhiwei",
                    "url": site["x_url"],
                    "sameAs": [site["x_url"], site["github_url"], base + "/"],
                },
                {
                    "@type": "ItemList",
                    "itemListElement": [
                        {
                            "@type": "ListItem",
                            "position": idx + 1,
                            "name": a["title_zh" if is_zh else "title_en"],
                            "url": f"{base}/{lang}/{a['slug']}/",
                        }
                        for idx, a in enumerate(published_articles)
                    ],
                },
            ],
        }

        html_out = page_shell(
            lang_attr="zh-CN" if is_zh else "en",
            title=f"{site['brand_zh']} — {site['tagline_zh']}" if is_zh else f"{site['brand_en']} — {site['tagline_en']}",
            description=site["tagline_zh" if is_zh else "tagline_en"],
            keywords=(
                ["MiniMax H3", "MiniMax H3 教程", "ComfyUI MiniMax H3", "tela 实测", "Three.js 控镜", "本地 AI 视频"]
                if is_zh
                else ["MiniMax H3", "MiniMax H3 ComfyUI", "MiniMax H3 VRAM benchmark", "tela MiniMax H3", "Three.js camera control", "local AI video"]
            ),
            canonical=f"{base}/" if is_zh else f"{base}/en/",
            zh_url=f"{base}/",
            en_url=f"{base}/en/",
            og_image=og_img,
            og_type="website",
            json_ld=json_ld,
            brand=site["brand_zh" if is_zh else "brand_en"],
            home_href="/" if is_zh else "/en/",
            alt_href="/en/" if is_zh else "/",
            alt_label="EN" if is_zh else "中文",
            x_url=site["x_url"],
            x_handle=site["x_handle"],
            body_html=body,
            base_url=base,
            article_mode=False,
        )
        dst = ROOT / ("index.html" if is_zh else "en/index.html")
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(html_out, encoding="utf-8")


def build_sitemap_robots_rss(manifest: dict[str, Any], published_articles: list[dict[str, Any]]) -> None:
    site = manifest["site"]
    base = site["base_url"].rstrip("/")
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    # sitemap.xml with xhtml:link hreflang pairs
    url_blocks = [
        f"""  <url>
    <loc>{base}/</loc>
    <lastmod>{today}</lastmod>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
    <xhtml:link rel="alternate" hreflang="zh-CN" href="{base}/" />
    <xhtml:link rel="alternate" hreflang="en" href="{base}/en/" />
    <xhtml:link rel="alternate" hreflang="x-default" href="{base}/" />
  </url>""",
        f"""  <url>
    <loc>{base}/en/</loc>
    <lastmod>{today}</lastmod>
    <changefreq>daily</changefreq>
    <priority>0.9</priority>
    <xhtml:link rel="alternate" hreflang="zh-CN" href="{base}/" />
    <xhtml:link rel="alternate" hreflang="en" href="{base}/en/" />
    <xhtml:link rel="alternate" hreflang="x-default" href="{base}/" />
  </url>""",
    ]
    for a in published_articles:
        slug = a["slug"]
        lm = a.get("date_modified", today)
        zh_u = f"{base}/zh/{slug}/"
        en_u = f"{base}/en/{slug}/"
        for loc, prio in ((zh_u, "0.9"), (en_u, "0.85")):
            url_blocks.append(
                f"""  <url>
    <loc>{loc}</loc>
    <lastmod>{lm}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>{prio}</priority>
    <xhtml:link rel="alternate" hreflang="zh-CN" href="{zh_u}" />
    <xhtml:link rel="alternate" hreflang="en" href="{en_u}" />
    <xhtml:link rel="alternate" hreflang="x-default" href="{zh_u}" />
  </url>"""
            )

    sitemap_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "\n".join(url_blocks)
        + "\n</urlset>\n"
    )
    (ROOT / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")

    # robots.txt referencing root + project tool sitemaps
    robots = (
        "User-agent: *\n"
        "Allow: /\n\n"
        f"Sitemap: {base}/sitemap.xml\n"
        f"Sitemap: {base}/minimax-h3-ugc-kit/sitemap.xml\n"
        f"Sitemap: {base}/comfyui-minimax-h3-3d-kit/sitemap.xml\n"
    )
    (ROOT / "robots.txt").write_text(robots, encoding="utf-8")

    # RSS 2.0 feed.xml
    items_xml = []
    for a in published_articles:
        for lang in ("zh", "en"):
            t = a["title_zh" if lang == "zh" else "title_en"]
            d = a["description_zh" if lang == "zh" else "description_en"]
            u = f"{base}/{lang}/{a['slug']}/"
            items_xml.append(
                f"    <item>\n"
                f"      <title>{html.escape(t)}</title>\n"
                f"      <link>{u}</link>\n"
                f"      <guid>{u}</guid>\n"
                f"      <description>{html.escape(d)}</description>\n"
                f"    </item>"
            )
    rss = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n'
        "  <channel>\n"
        f"    <title>{html.escape(site['brand_zh'])}</title>\n"
        f"    <link>{base}/</link>\n"
        f"    <description>{html.escape(site['tagline_zh'])}</description>\n"
        + "\n".join(items_xml)
        + "\n  </channel>\n</rss>\n"
    )
    (ROOT / "feed.xml").write_text(rss, encoding="utf-8")


def run_checks() -> int:
    errors: list[str] = []
    html_files = sorted(p for p in ROOT.rglob("*.html") if "drafts" not in p.parts)
    if not html_files:
        errors.append("No HTML files generated.")

    for hf in html_files:
        txt = hf.read_text(encoding="utf-8")
        rel = hf.relative_to(ROOT)
        for tag in ("<title>", 'name="description"', 'rel="canonical"', 'hreflang="zh-CN"', 'hreflang="en"', 'application/ld+json'):
            if tag not in txt:
                errors.append(f"{rel}: missing {tag}")
        for ld_match in re.findall(r'<script type="application/ld\+json">(.*?)</script>', txt, re.S):
            try:
                json.loads(ld_match)
            except json.JSONDecodeError as exc:
                errors.append(f"{rel}: invalid JSON-LD ({exc})")
        # Verify local asset images exist
        for img_src in re.findall(r'<img[^>]+src="(/assets/[^"]+)"', txt):
            asset_path = ROOT / img_src.lstrip("/")
            if not asset_path.exists() or asset_path.stat().st_size == 0:
                errors.append(f"{rel}: missing image asset {img_src}")

    # Validate XML files
    for xml_name in ("sitemap.xml", "feed.xml"):
        try:
            ET.parse(ROOT / xml_name)
        except Exception as exc:
            errors.append(f"{xml_name}: invalid XML ({exc})")

    # Privacy & cross-account isolation scan across all public files
    for pub_file in ROOT.rglob("*"):
        if pub_file.is_dir() or "drafts" in pub_file.parts or ".git" in pub_file.parts:
            continue
        if pub_file.name in ("local_sources.json", "build_site.py"):
            continue
        if pub_file.suffix.lower() not in {".html", ".md", ".json", ".xml", ".txt"}:
            continue
        txt = pub_file.read_text(encoding="utf-8", errors="ignore")
        rel = pub_file.relative_to(ROOT)
        for pat, desc in FORBIDDEN_PATTERNS:
            if pat.search(txt):
                errors.append(f"{rel}: {desc}")

    if errors:
        print("[CHECK FAILED]")
        for e in errors:
            print("  -", e)
        return 1

    print(f"[CHECK PASSED] Verified {len(html_files)} HTML pages, sitemap.xml, feed.xml, all assets, zero privacy/isolation leaks.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Build superfang-119.github.io static SEO site.")
    parser.add_argument("--sync", action="store_true", help="Sync public articles & images from local_sources.json")
    parser.add_argument("--check", action="store_true", help="Run strict SEO, JSON-LD, asset & privacy checks")
    args = parser.parse_args()

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    if args.sync:
        sync_from_local_sources(manifest)

    published = [a for a in manifest["articles"] if not a.get("draft")]
    build_article_pages(manifest, published)
    build_home_pages(manifest, published)
    build_sitemap_robots_rss(manifest, published)
    print(f"[build] Generated home + {len(published)} bilingual articles ({len(published) * 2 + 2} pages total).")

    if args.check:
        return run_checks()
    return 0


if __name__ == "__main__":
    sys.exit(main())
