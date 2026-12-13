#!/usr/bin/env python3
"""Vult {weer} in een draaiboek met één of twee zinnen over het weer in Huissen vandaag (bron: Open-Meteo).

    python3 tools/weer.py archief/<dag>/draaiboek.json      # past het bestand ter plekke aan
    python3 tools/weer.py --toon                             # alleen de zinnen laten zien

Lukt het ophalen niet, dan verdwijnt {weer} gewoon uit de tekst; de aflevering gaat altijd door.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path

HUISSEN = (51.935, 5.94)
URL = ("https://api.open-meteo.com/v1/forecast?latitude={}&longitude={}&timezone=Europe%2FAmsterdam&forecast_days=1"
       "&daily=weather_code,temperature_2m_min,temperature_2m_max,precipitation_sum,precipitation_probability_max"
       "&hourly=precipitation_probability,precipitation")
GETAL = {0: "nul", 1: "één", 2: "twee", 3: "drie", 4: "vier", 5: "vijf", 6: "zes", 7: "zeven", 8: "acht",
         9: "negen", 10: "tien", 11: "elf", 12: "twaalf", 13: "dertien", 14: "veertien", 15: "vijftien",
         16: "zestien", 17: "zeventien", 18: "achttien", 19: "negentien", 20: "twintig"}


def getal(x: float) -> str:
    n = round(x)
    woord = GETAL.get(abs(n), str(abs(n)))
    return f"min {woord}" if n < 0 else woord


def omschrijving(code: int) -> str:
    if code == 0:
        return "zonnig"
    if code in (1, 2):
        return "half bewolkt met af en toe zon"
    if code == 3:
        return "bewolkt"
    if code in (45, 48):
        return "met mist"
    if 51 <= code <= 57:
        return "met motregen"
    if 61 <= code <= 67 or 80 <= code <= 82:
        return "met regen"
    if 71 <= code <= 77 or code in (85, 86):
        return "met kans op sneeuw"
    if code >= 95:
        return "met onweersbuien"
    return "wisselvallig"


def zinnen(d: dict) -> str:
    dag, uur = d["daily"], d["hourly"]
    lo, hi = dag["temperature_2m_min"][0], dag["temperature_2m_max"][0]
    temp = (f"rond de {getal(hi)} graden" if round(hi) - round(lo) <= 1
            else f"{getal(lo)} tot {getal(hi)} graden")
    eerste = f"Het weer in Huissen: vandaag {temp}, {omschrijving(dag['weather_code'][0])}."
    kans = [p or 0 for p in uur["precipitation_probability"]]
    mm = [p or 0 for p in uur["precipitation"]]
    delen = {"ochtend": range(7, 12), "middag": range(12, 18), "avond": range(18, 24)}
    nat = [naam for naam, uren in delen.items() if max(kans[u] for u in uren) >= 50 or sum(mm[u] for u in uren) >= 1]
    if nat:
        wanneer = nat[0] if len(nat) == 1 else ", ".join(nat[:-1]) + " en " + nat[-1]
        tweede = (f"In de {wanneer} grote kans op regen, dus neem een paraplu mee." if len(nat) < 3
                  else "Het gaat de hele dag regenen, dus neem een paraplu mee.")
    elif (dag["precipitation_probability_max"][0] or 0) >= 25:
        tweede = "Er is een kleine kans op een bui."
    else:
        tweede = "Het blijft droog."
    return f"{eerste} {tweede}"


def haal() -> str:
    try:
        with urllib.request.urlopen(URL.format(*HUISSEN), timeout=30) as r:
            return zinnen(json.load(r))
    except Exception as e:  # het weer is een extraatje: nooit de aflevering laten mislukken
        print(f"weer niet opgehaald: {e}", file=sys.stderr)
        return ""


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "--toon":
        print(haal())
        return
    pad = Path(sys.argv[1])
    tekst = pad.read_text(encoding="utf-8")
    if "{weer}" not in tekst:
        print("geen {weer} in het draaiboek")
        return
    weer = haal()
    d = json.loads(tekst)
    for deel in d["delen"]:
        if "stem" in deel:
            deel["stem"] = re.sub(r"\s{2,}", " ", deel["stem"].replace("{weer}", weer)).strip()
    pad.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"weer: {weer or '(weggelaten)'}")


if __name__ == "__main__":
    main()
