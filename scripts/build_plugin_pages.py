#!/usr/bin/env python3
"""Generate SEO-friendly static HTML pages for plugins in data/plugins.json.

Handwritten pages in plugins/*.html (those without the GENERATED_MARKER) are never overwritten.
"""
from __future__ import annotations

import html
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "data" / "plugins.json"
PLUGINS_DIR = ROOT / "plugins"
BASE = "https://online4tech.github.io/online4Tech"
OG_DEFAULT = f"{BASE}/assets/og-image.jpg"
GENERATED_MARKER = "<!-- generated:build_plugin_pages -->"


def sanitize_slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9-]+", "-", str(value or "").strip().lower()).strip("-")
    return slug


def build_slug_map(plugins: list[dict]) -> dict[str, str]:
    """Return deterministic plugin.id -> filename stem (without .html)."""
    raw_slugs: dict[str, str] = {}
    for p in plugins:
        pid = str(p.get("id") or "").strip()
        if not pid:
            continue
        base = sanitize_slug(p.get("slug") or pid) or sanitize_slug(pid)
        raw_slugs[pid] = base

    counts = Counter(raw_slugs.values())
    result: dict[str, str] = {}
    used: set[str] = set()
    for p in plugins:
        pid = str(p.get("id") or "").strip()
        if not pid:
            continue
        base = raw_slugs[pid]
        candidate = base if counts[base] == 1 else f"{base}-{sanitize_slug(pid)}"
        # Avoid reserved filenames
        if candidate in ("index", "plugin") or candidate in used:
            candidate = f"{candidate}-{sanitize_slug(pid)}"
        used.add(candidate)
        result[pid] = candidate
    return result


def pick_og_image(plugin: dict) -> str:
    shots = plugin.get("screenshots") or []
    if shots and isinstance(shots[0], str) and shots[0].startswith("images/"):
        return f"{BASE}/{shots[0]}"
    return OG_DEFAULT


def render_page(plugin: dict, page_slug: str) -> str:
    pid = str(plugin.get("id") or "").strip()
    name = str(plugin.get("name") or pid).strip()
    desc = str(plugin.get("arabicDescription") or plugin.get("description") or f"تفاصيل وتثبيت إضافة {name} لأجهزة Enigma2.").strip()
    short_desc = desc if len(desc) <= 160 else desc[:157].rstrip() + "…"
    version = str(plugin.get("version") or "غير محدد").strip()
    author = str(plugin.get("author") or "Enigma2 Community").strip()
    category = str(plugin.get("category") or "Enigma2").strip()
    devices = [str(x).strip() for x in (plugin.get("supportedDevices") or []) if str(x).strip()]
    images = [str(x).strip() for x in (plugin.get("supportedImages") or []) if str(x).strip()]
    canonical = f"{BASE}/plugins/{page_slug}.html"
    og_image = pick_og_image(plugin)
    title = f"{name} | بلجنات Enigma2 — Online4Tech"

    dl = plugin.get("downloads") or {}
    download_url = str(dl.get("githubRelease") or plugin.get("downloadUrl") or "").strip()
    github_url = str(plugin.get("githubUrl") or dl.get("repository") or "").strip()
    telnet_cmds = [
        c.get("command", "").strip()
        for c in (plugin.get("telnetCommands") or [])
        if isinstance(c, dict) and str(c.get("command") or "").strip()
    ]

    ld_software = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": name,
        "description": desc,
        "applicationCategory": "UtilitiesApplication",
        "operatingSystem": "Enigma2",
        "softwareVersion": version,
        "url": canonical,
        "inLanguage": "ar",
        "author": {"@type": "Person", "name": author},
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EGP"},
    }
    ld_breadcrumb = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "الرئيسية", "item": f"{BASE}/"},
            {"@type": "ListItem", "position": 2, "name": "مركز إضافات Enigma2", "item": f"{BASE}/plugins/index.html"},
            {"@type": "ListItem", "position": 3, "name": name, "item": canonical},
        ],
    }

    e = html.escape
    meta_pills = [f'<span class="pill">{e(category)}</span>', f'<span class="pill">الإصدار: {e(version)}</span>']
    if author:
        meta_pills.append(f'<span class="pill">المطور: {e(author)}</span>')

    action_links = []
    if download_url:
        action_links.append(f'<a class="btn btn-primary" href="{e(download_url)}" target="_blank" rel="noopener noreferrer">تنزيل الإضافة ↗</a>')
    if github_url:
        action_links.append(f'<a class="btn btn-secondary" href="{e(github_url)}" target="_blank" rel="noopener noreferrer">صفحة GitHub ↗</a>')

    telnet_block = ""
    if telnet_cmds:
        telnet_block = f'<section class="detail-panel"><h2>أمر التثبيت عبر Telnet</h2><pre dir="ltr"><code>{e(telnet_cmds[0])}</code></pre></section>'

    devices_block = f"<p><strong>الأجهزة المدعومة:</strong> {e('، '.join(devices))}</p>" if devices else ""
    images_block = f"<p><strong>صور النظام المدعومة:</strong> {e('، '.join(images))}</p>" if images else ""

    return f"""<!doctype html>
{GENERATED_MARKER}
<html lang="ar" dir="rtl"><head>
<link rel="icon" type="image/svg+xml" href="/online4Tech/assets/icons/favicon.svg">
<link rel="icon" type="image/png" sizes="16x16" href="/online4Tech/assets/icons/favicon-16x16.png">
<link rel="icon" type="image/png" sizes="32x32" href="/online4Tech/assets/icons/favicon-32x32.png">
<link rel="shortcut icon" href="/online4Tech/assets/icons/favicon.ico">
<link rel="apple-touch-icon" sizes="180x180" href="/online4Tech/assets/icons/apple-touch-icon.png">
<link rel="manifest" href="/online4Tech/assets/icons/site.webmanifest">
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#0B1728">
<title>{e(title)}</title>
<meta name="description" content="{e(short_desc)}">
<meta name="robots" content="index,follow">
<link rel="canonical" href="{e(canonical)}">
<meta property="og:type" content="article">
<meta property="og:locale" content="ar_EG">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(short_desc)}">
<meta property="og:url" content="{e(canonical)}">
<meta property="og:image" content="{e(og_image)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(short_desc)}">
<meta name="twitter:image" content="{e(og_image)}">
<script type="application/ld+json">{json.dumps(ld_software, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(ld_breadcrumb, ensure_ascii=False)}</script>
<link rel="stylesheet" href="../assets/site-header.css?v=6">
<link rel="stylesheet" href="../css/plugins.css?v=8">
<script defer src="../assets/site-header.js?v=6"></script>
<script defer src="../js/plugins-search.js?v=2"></script>
<script defer src="../js/plugin-detail.js?v=16"></script>
</head><body>
<header class="site-top"><div class="container topbar"><a href="../index.html" class="brand"><img src="../assets/site-logo.svg" alt="Online4Tech" width="210" height="55"><span>مركز إضافات Enigma2</span></a><nav><a href="index.html">كل البلجنز</a><a href="../tutorials.html">الشروحات</a></nav></div></header>
<main class="container detail-main"><a class="back-link" href="index.html">← الرجوع لمركز البلجنز</a>
<div id="pluginDetail" data-plugin-id="{e(pid)}"><article class="detail-panel"><h1>{e(name)}</h1><div class="badge-row">{"".join(meta_pills)}</div><p>{e(desc)}</p>{devices_block}{images_block}<div class="card-actions">{"".join(action_links)}</div></article>{telnet_block}</div>
<section id="relatedSection" class="related-section" hidden><div class="section-heading"><div><small>قد تهمك</small><h2>إضافات مشابهة</h2></div></div><div id="relatedPlugins" class="plugin-grid related-grid"></div></section>
</main>
<footer><div class="container footer-inner"><span>© Online4Tech — Enigma2 Plugin Center</span><a href="index.html">مركز البلجنز</a></div></footer>
</body></html>
"""


def main() -> None:
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    plugins = data.get("plugins", [])
    slug_map = build_slug_map(plugins)

    generated = 0
    preserved = 0
    expected_files: set[str] = set()

    for plugin in plugins:
        pid = str(plugin.get("id") or "").strip()
        if not pid or pid not in slug_map:
            continue
        page_slug = slug_map[pid]
        filename = f"{page_slug}.html"
        expected_files.add(filename)
        target = PLUGINS_DIR / filename

        if target.exists():
            existing_text = target.read_text(encoding="utf-8", errors="ignore")
            if GENERATED_MARKER not in existing_text:
                preserved += 1
                continue

        target.write_text(render_page(plugin, page_slug), encoding="utf-8")
        generated += 1

    # Remove stale generated pages whose plugin was removed from catalog
    removed = 0
    for html_file in PLUGINS_DIR.glob("*.html"):
        if html_file.name in expected_files or html_file.name in ("index.html", "plugin.html"):
            continue
        text = html_file.read_text(encoding="utf-8", errors="ignore")
        if GENERATED_MARKER in text:
            html_file.unlink()
            removed += 1

    print(f"Static plugin pages: generated={generated}, preserved_handwritten={preserved}, removed_stale={removed}")


if __name__ == "__main__":
    main()
