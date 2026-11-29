#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write epg/coverage.json: how many channels of each Online4Tech pack have programme data in the
daily guides (epg/guides/*.xml). The plugin shows this on its status screen.

Counts only OUR daily guides; other sources in the pack (bevy, ziko, ...) are not included, so the
real coverage on a receiver is equal or higher.
Usage: coverage.py --epg-dir epg --out epg/coverage.json
"""
import argparse, collections, datetime, json, os, xml.etree.ElementTree as ET

PACKS = {"nilesat-ar": "o4t-epg-nilesat-ar.channels.xml", "allsats": "o4t-epg-allsats.channels.xml",
         "nilesat-en": "o4t-epg-nilesat-en.channels.xml"}
GROUPS = {"MBC": "mbc", "beIN": "bein", "OSN": "osn", "Rotana": "rotana"}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--epg-dir", default="epg"); ap.add_argument("--out", default="epg/coverage.json")
    a = ap.parse_args()
    gdir = os.path.join(a.epg_dir, "guides")
    have, guides = set(), {}
    for fn in sorted(os.listdir(gdir)):
        if not fn.endswith(".xml"):
            continue
        cnt, dates = collections.Counter(), []
        for _ev, el in ET.iterparse(os.path.join(gdir, fn)):
            if el.tag == "programme":
                cnt[el.get("channel")] += 1
                dates.append(el.get("start", "")[:8])
                el.clear()
        have |= set(cnt)
        guides[fn[:-4]] = {"channels": len(cnt), "programmes": sum(cnt.values()),
                           "from": min(dates) if dates else "", "to": max(dates) if dates else ""}
    packs = {}
    for name, fn in PACKS.items():
        ids = sorted(set(c.get("id") for c in ET.parse(os.path.join(a.epg_dir, fn)).getroot().findall("channel")))
        item = {"channels": len(ids), "with_epg": sum(1 for i in ids if i in have), "groups": {}}
        for g, key in GROUPS.items():
            members = [i for i in ids if key in i.lower()]
            if members:
                item["groups"][g] = [sum(1 for i in members if i in have), len(members)]
        packs[name] = item
    out = {"generated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "packs": packs, "guides": guides}
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps(packs, ensure_ascii=False))


if __name__ == "__main__":
    main()
