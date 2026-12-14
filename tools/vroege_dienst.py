#!/usr/bin/env python3
"""Kijkt in Jan's rooster (iCal-feed) of hij op een dag een vroege dienst heeft.

    ROOSTER_ICS=<adres van de feed> python3 tools/vroege_dienst.py [--datum JJJJ-MM-DD] [--voor 07:00]

Print "JA <begintijd> <omschrijving>" of "NEE", en eindigt met code 0 (ja) of 1 (nee). Het adres van de feed is
privé: het staat alleen in de geplande taak, nooit in deze (publieke) repo.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import urllib.request
from datetime import date, datetime
from zoneinfo import ZoneInfo

GEEN_DIENST = re.compile(r"afwezig|weekenddag|vakantie|feestdag|verlof|ziek", re.I)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--datum", help="standaard vandaag (Amsterdam)")
    ap.add_argument("--voor", default="07:00", help="een dienst die vóór deze tijd begint telt als vroeg")
    a = ap.parse_args()
    url = os.environ.get("ROOSTER_ICS") or sys.exit("zet ROOSTER_ICS op het adres van de roosterfeed")
    dag = date.fromisoformat(a.datum) if a.datum else datetime.now(ZoneInfo("Europe/Amsterdam")).date()
    grens = a.voor.replace(":", "") + "00"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "OchtendUpdate"}), timeout=60) as r:
        tekst = r.read().decode("utf-8", errors="replace")
    tekst = tekst.replace("\r\n ", "").replace("\r\n", "\n").replace("\n ", "")
    vroeg = []
    for ev in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", tekst, re.S):
        start = re.search(r"^DTSTART[^:\n]*:(\d{8})T(\d{6})", ev, re.M)
        if not start or start.group(1) != dag.strftime("%Y%m%d"):
            continue
        wat = (re.search(r"^SUMMARY[^:\n]*:(.*)$", ev, re.M) or [None, ""])[1].strip()
        if GEEN_DIENST.search(wat):
            continue
        if start.group(2) < grens:
            vroeg.append((start.group(2), wat))
    if vroeg:
        tijd, wat = min(vroeg)
        print(f"JA {tijd[:2]}:{tijd[2:4]} {wat}")
        sys.exit(0)
    print("NEE")
    sys.exit(1)


if __name__ == "__main__":
    main()
