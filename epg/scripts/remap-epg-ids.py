#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Remap iptv-org channel ids in generated EPG guides to the
Online4Tech (Khaled) xmltv ids used by our channels files.

Reads a mapping JSON: {"iptv-org-id": "khaled-xmltv-id", ...}
For every guide XML in --input-dir, renames <channel id="..."> and
<programme channel="..."> to the mapped id. Channels with no mapping
are dropped, so the output only contains channels our pack knows.

Usage:
  python3 remap-epg-ids.py --mapping id-mapping.json \
      --input-dir /tmp/guides --output-dir epg/guides

The mapping file is built after the full-coverage pack rebuild, from
the pack's channels XMLs + the iptv-org channels database.
"""
import argparse
import json
import os
import sys
import xml.etree.ElementTree as ET


def normalize_grabbed_id(raw_id):
    """Normalize an id from the grabber before the mapping lookup.

    The grabber's output ids carry quality/region suffixes that the
    iptv-org API (guides.json) does not list, e.g.
    "beINSports3.qa@USA", "AlJazeeraDocumentary.qa@SD" — strip
    everything from "@" onward (and surrounding whitespace) so the
    bare id matches the mapping keys.
    """
    if raw_id is None:
        return None
    return raw_id.split("@", 1)[0].strip()


def alias_key(name):
    """Normalized channel name: case/space/punctuation/country-suffix/HD-insensitive ("+" = "plus")."""
    import re
    s = name.split("@", 1)[0].replace("+", "plus")
    s = re.sub(r"\.[a-z]{2}$", "", s.strip(), flags=re.I)
    s = re.sub(r"[^a-z0-9]", "", s.lower())
    return re.sub(r"(hd|sd)$", "", s)


def load_aliases(pack_files):
    """norm-name -> every channel id of our pack files with that name (different feeds of one channel)."""
    groups = {}
    for pf in pack_files:
        for ch in ET.parse(pf).getroot().findall("channel"):
            cid = ch.get("id")
            if cid:
                groups.setdefault(alias_key(cid), set()).add(cid)
    return groups


def targets(mapping, raw_id, aliases):
    """All pack ids a grabbed id is written under (the mapped id plus its same-name aliases)."""
    val = mapping.get(normalize_grabbed_id(raw_id))
    if val is None:
        return []
    out = []
    for v in ([val] if isinstance(val, str) else list(val)):
        for t in [v] + sorted(aliases.get(alias_key(v), ())):
            if t not in out:
                out.append(t)
    return out


def remap_file(path, mapping, out_path, aliases=None):
    aliases = aliases or {}
    tree = ET.parse(path)
    root = tree.getroot()
    kept_channels = dropped_channels = kept_programmes = dropped_programmes = 0
    seen_ids = set()
    # Same-name feeds (SD+HD, other satellites) become one guide channel per pack id.
    for channel in list(root.findall("channel")):
        ids = [t for t in targets(mapping, channel.get("id"), aliases) if t not in seen_ids]
        root.remove(channel)
        if not ids:
            dropped_channels += 1
            continue
        for t in ids:
            seen_ids.add(t)
            clone = ET.fromstring(ET.tostring(channel))
            clone.set("id", t)
            root.insert(len([c for c in root if c.tag == "channel"]), clone)
            kept_channels += 1
    first_for = {}
    for programme in list(root.findall("programme")):
        old_id = programme.get("channel")
        ids = targets(mapping, old_id, aliases)
        root.remove(programme)
        if not ids:
            dropped_programmes += 1
            continue
        key = normalize_grabbed_id(old_id)
        # a second grabbed feed that maps to ids already filled by the first one is skipped (no duplicate events)
        owner = first_for.setdefault(ids[0], key)
        if owner != key:
            dropped_programmes += 1
            continue
        for t in ids:
            clone = ET.fromstring(ET.tostring(programme))
            clone.set("channel", t)
            root.append(clone)
            kept_programmes += 1
    tree.write(out_path, encoding="utf-8", xml_declaration=True)
    return kept_channels, dropped_channels, kept_programmes, dropped_programmes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mapping", required=True)
    parser.add_argument("--input-dir", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--pack", action="append", default=[],
                        help="our *.channels.xml (repeatable); same-name ids of these files get the same guide")
    args = parser.parse_args()

    with open(args.mapping, encoding="utf-8") as f:
        mapping = json.load(f)
    print("mapping entries: %d" % len(mapping))

    aliases = load_aliases(args.pack)
    print("alias groups: %d" % len(aliases))
    os.makedirs(args.output_dir, exist_ok=True)
    for name in sorted(os.listdir(args.input_dir)):
        if not name.endswith(".xml"):
            continue
        src = os.path.join(args.input_dir, name)
        dst = os.path.join(args.output_dir, name)
        kc, dc, kp, dp = remap_file(src, mapping, dst, aliases)
        print("%s: channels kept %d dropped %d, programmes kept %d dropped %d"
              % (name, kc, dc, kp, dp))
    return 0


if __name__ == "__main__":
    sys.exit(main())
