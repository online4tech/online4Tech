#!/usr/bin/env python3
"""Refresh sitemap plugin URLs from data/plugins.json using clean static page URLs."""
from pathlib import Path
import json, re, sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_plugin_pages import build_slug_map

SITEMAP = ROOT / "sitemap.xml"
CATALOG = ROOT / "data" / "plugins.json"
BASE = "https://online4tech.github.io/online4Tech"

xml = SITEMAP.read_text(encoding="utf-8")
# Remove legacy query-string plugin detail URLs
xml = re.sub(r'\s*<url>\s*<loc>' + re.escape(BASE) + r'/plugins/plugin\.html\?id=[^<]+</loc>.*?</url>', '', xml, flags=re.S)

existing_locs = set(re.findall(r'<loc>([^<]+)</loc>', xml))
data = json.loads(CATALOG.read_text(encoding="utf-8"))
plugins = data.get("plugins", [])
slug_map = build_slug_map(plugins)

urls = []
for p in plugins:
    pid = str(p.get("id", "")).strip()
    page_slug = slug_map.get(pid)
    if not page_slug:
        continue
    loc = f"{BASE}/plugins/{page_slug}.html"
    if loc in existing_locs:
        continue
    existing_locs.add(loc)
    urls.append(f'  <url><loc>{loc}</loc><changefreq>monthly</changefreq><priority>0.6</priority></url>')

if urls:
    insert = "\n".join(urls)
    xml = xml.replace("</urlset>", insert + "\n</urlset>")

SITEMAP.write_text(xml, encoding="utf-8")
print(f"Added {len(urls)} clean static plugin URLs to sitemap.xml (total unique locs: {len(existing_locs)})")
