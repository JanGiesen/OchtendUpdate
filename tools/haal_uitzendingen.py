#!/usr/bin/env python3
"""Haalt alvast het geluid op van elke uitzending in een draaiboek, in stukken die elk binnen een paar minuten
passen. Draai het zo vaak als nodig: een download gaat verder waar hij was. maak_podcast.py gebruikt daarna de
bewaarde bestanden in $TALKSHOW_MAP/uitzendingen.

    TALKSHOW_MAP=... python3 haal_uitzendingen.py draaiboek.json [--seconden 150]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

BRON = os.environ.get("TALKSHOW_BRON", "https://bubbel.jeroenwollaars.nl").rstrip("/")
MAP = Path(os.environ.get("TALKSHOW_MAP", Path.home() / ".config" / "gisteren-gehoord"))
# Bij deze uitgevers verschilt de reclame per download: daar nooit hervatten, altijd opnieuw beginnen.
WISSELEND = re.compile(r"omny\.fm|art19|megaphone|acast|byspotify|op3\.dev|podtrac|pdst\.fm|chrt\.fm|simplecast|libsyn")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("draaiboek")
    ap.add_argument("--seconden", type=int, default=150, help="hoe lang deze ronde maximaal mag duren")
    a = ap.parse_args()
    eind = time.time() + a.seconden
    ids = []
    for deel in json.loads(Path(a.draaiboek).read_text(encoding="utf-8"))["delen"]:
        f = deel.get("fragment")
        if f and f["aflevering"] not in ids:
            ids.append(f["aflevering"])
    opslag = MAP / "uitzendingen"
    opslag.mkdir(parents=True, exist_ok=True)
    klaar = True
    for eid in ids:
        bewaard, deels = opslag / f"{eid}.audio", opslag / f"{eid}.deels"
        if bewaard.exists() and bewaard.stat().st_size > 0:
            print(f"{eid}: al binnen")
            continue
        over = int(eind - time.time())
        if over < 10:
            klaar = False
            break
        with urllib.request.urlopen(f"{BRON}/api/transcript?id={eid}", timeout=60) as r:
            url = json.load(r)["luister"]
        hervat = [] if WISSELEND.search(url) else ["-C", "-"]
        subprocess.run(["curl", "-s", "-L", *hervat, "--max-time", str(over), "-A", UA, "-o", str(deels), url])
        kop = subprocess.run(["curl", "-sIL", "-A", UA, url], capture_output=True, text=True).stdout.lower()
        lengtes = [int(r.split(":")[1]) for r in kop.splitlines() if r.startswith("content-length:")]
        if lengtes and deels.exists() and deels.stat().st_size >= lengtes[-1]:
            deels.replace(bewaard)
            print(f"{eid}: binnen ({bewaard.stat().st_size // 1_000_000} MB)")
        else:
            klaar = False
            print(f"{eid}: nog bezig ({deels.stat().st_size // 1_000_000 if deels.exists() else 0} MB)")
    print("KLAAR" if klaar else "NOG NIET KLAAR: draai opnieuw")
    sys.exit(0 if klaar else 3)


if __name__ == "__main__":
    main()
