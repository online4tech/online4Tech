#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Add id-mapping entries for the Phase-2 sites (shahid.mbc.net, rotana.net, roya-tv.com, startimestv.com).

For each grabbed channel (output id = xmltv_id without "@..." or the site_id), find EVERY id in our
Nilesat channel files whose normalized name is EXACTLY equal (case/space/punctuation/country-suffix/HD
insensitive; "+" counts as "plus"). Several pack ids for one channel are different feeds/satellites of the
same channel, so the mapping value is a LIST and remap-epg-ids.py writes the guide under each id.
Only exact matches are accepted (no fuzzy guessing); existing keys of id-mapping.json are never changed.

Usage: build-mapping-v3.py --iptv-org /path/to/iptv-org/epg --pack epg/o4t-epg-nilesat-ar.channels.xml \
           --mapping epg/scripts/id-mapping.json [--write]
"""
import argparse, json, os, re, xml.etree.ElementTree as ET

# (startimestv.com is African/Chinese channels and roya-tv.com has no ids in our pack: both left out on purpose)
SITES = {"shahid.mbc.net": ["shahid.mbc.net_ar.channels.xml"], "rotana.net": ["rotana.net_ar.channels.xml"]}
# grabbed id -> extra pack ids chosen by hand (reviewed); keys must be the output id
OVERRIDES = {
    "RotanaCinemaEgypt.eg": ["Rotana Cinema EGY"], "RotanaCinemaKSA.sa": ["Rotana Cinema KSA"],
    "RotanaClassic.sa": ["Rotana Classic"], "RotanaComedy.sa": ["Rotana Comedy.eg"], "RotanaDrama.sa": ["Rotana Drama"],
    "RotanaKhalijia.sa": ["Rotana Khalijia"], "AlQuranAlKareemTV.sa": ["Saudi_Quran"], "AlSunnahAlNabawiyahTV.sa": ["Saudi_Sunnah"],
    "AlSaudiya.sa": ["Saudiya_TV"], "SaudiThaqafiyaTV.sa": ["AlThaqafeya HD"], "IqraaArabic.sa": ["Iqraa"],
}
# grabbed ids that must NOT be mapped (a different channel with the same name, other region feeds, radio ...)
DENY = {"MBC1USA.us", "MBC3USA.us", "MBCDramaUSA.us", "MBCMasrUSA.us"}


def norm(s):
    s = s.split("@", 1)[0].replace("+", "plus")
    s = re.sub(r"\.[a-z]{2}$", "", s.strip(), flags=re.I)
    s = re.sub(r"[^a-z0-9]", "", s.lower())
    return re.sub(r"(hd|sd)$", "", s)


def out_id(ch):
    return (ch.get("xmltv_id") or "").split("@", 1)[0].strip() or ch.get("site_id")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iptv-org", required=True); ap.add_argument("--pack", required=True)
    ap.add_argument("--mapping", required=True); ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    pack = sorted(set(c.get("id") for c in ET.parse(a.pack).getroot().findall("channel")))
    idx = {}
    for p in pack:
        idx.setdefault(norm(p), []).append(p)
    mapping = json.load(open(a.mapping, encoding="utf-8"))
    added, skipped = {}, []
    for site, files in SITES.items():
        d = os.path.join(a.iptv_org, "sites", site)
        names = files or sorted(f for f in os.listdir(d) if f.endswith(".channels.xml"))
        for fn in names:
            for ch in ET.parse(os.path.join(d, fn)).getroot().findall("channel"):
                oid = out_id(ch)
                if not (ch.get("xmltv_id") or "") or oid in DENY or oid in mapping or oid in added:
                    continue
                hits = OVERRIDES.get(oid) or idx.get(norm(oid))
                if hits:
                    added[oid] = hits[0] if len(hits) == 1 else hits
                else:
                    skipped.append((site, oid))
    print("new mapping keys: %d   unmatched: %d" % (len(added), len(skipped)))
    for k, v in sorted(added.items()):
        print("  %-26s -> %s" % (k, v))
    print("unmatched:", ", ".join("%s:%s" % s for s in skipped))
    if a.write:
        mapping.update(added)
        json.dump(mapping, open(a.mapping, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
        print("written", a.mapping, len(mapping))


if __name__ == "__main__":
    main()
