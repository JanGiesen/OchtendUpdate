#!/usr/bin/env python3
"""Wat er gisteren aan de talkshowtafels gezegd is: afleveringen, transcripten en zoeken.

Leest de openbare bubbel-API (alleen-lezen, geen sleutel nodig). Alleen de standaardbibliotheek.

    gisteren.py gisteren                 de talkshows van gisteren, met hun onderwerpen
    gisteren.py transcript 25656         het transcript van één aflevering, met tijden en sprekers
    gisteren.py zoek "Keijzer partij"    waar een onderwerp gisteren viel
    gisteren.py wrijving 25656           waar het schuurt: de passages met de meeste hitte, als vangnet
    gisteren.py programmas               alles wat gevolgd wordt (voor --programmas)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta

BRON = os.environ.get("TALKSHOW_BRON", "https://bubbel.jeroenwollaars.nl").rstrip("/")
# De praatprogramma's van tv en radio, en Nieuwsuur. De rest van de bron (podcasts, partijkanalen) doet alleen mee
# als de gebruiker erom vraagt, met --programmas.
TALKSHOWS = ["eva", "renze", "pauw-de-wit", "nieuwsuur", "sven-op-1", "buitenhof", "wnl-op-zondag"]
DAGEN = ["maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag"]


def api(pad: str, **q) -> object:
    url = f"{BRON}/api/{pad}?" + urllib.parse.urlencode({k: v for k, v in q.items() if v not in (None, "")})
    req = urllib.request.Request(url, headers={"User-Agent": "gisteren-gehoord/1"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except Exception as e:
        sys.exit(f"De bron is niet bereikbaar ({url}): {e}")


def klok(s: float) -> str:
    s = int(s)
    return f"{s // 3600}:{s // 60 % 60:02}:{s % 60:02}" if s >= 3600 else f"{s // 60}:{s % 60:02}"


def de_dag(tekst: str | None) -> date:
    if not tekst or tekst == "gisteren":
        return date.today() - timedelta(days=1)
    if tekst == "vandaag":
        return date.today()
    try:
        return datetime.strptime(tekst, "%Y-%m-%d").date()
    except ValueError:
        sys.exit(f"Datum '{tekst}' begrijp ik niet: gebruik gisteren, vandaag of JJJJ-MM-DD.")


def keuze(tekst: str | None) -> list[str] | None:
    """De slugs waar het om gaat; None is alles."""
    if not tekst:
        return TALKSHOWS
    return None if tekst == "alles" else [s.strip() for s in tekst.split(",") if s.strip()]


def afleveringen(dag: date, slugs: list[str] | None) -> list[dict]:
    """De afleveringen van die dag. Een late talkshow komt soms pas na middernacht online en draagt dan
    de datum van de dag erna: die telt mee bij de avond ervoor, en krijgt 'na_middernacht'."""
    dagen = (date.today() - dag).days + 2
    rijen = api("afleveringen", sinds=f"{max(dagen, 2) * 24}h")
    rijen = [e for e in rijen if slugs is None or e["slug"] in slugs]
    uit = [e for e in rijen if e["datum"] == dag.isoformat()]
    # Alleen de ochtend erna, en alleen als het programma op de dag zelf niets heeft: anders is die van de
    # dag erna gewoon de volgende uitzending.
    er_al = {e["slug"] for e in uit}
    if dag + timedelta(days=1) == date.today():
        uit += [{**e, "na_middernacht": True} for e in rijen
                if e["datum"] == date.today().isoformat() and e["slug"] in TALKSHOWS and e["slug"] not in er_al]
    return uit


def cmd_gisteren(args) -> None:
    dag, slugs = de_dag(args.datum), keuze(args.programmas)
    gevonden = afleveringen(dag, slugs)
    if args.json:
        print(json.dumps({"datum": dag.isoformat(), "afleveringen": gevonden}, ensure_ascii=False, indent=1))
        return
    print(f"# Talkshows van {DAGEN[dag.weekday()]} {dag.isoformat()}\n")
    if not gevonden:
        print("Geen afleveringen gevonden. Het uitschrijven loopt soms een paar uur achter; in het weekend en in "
              "vakanties zenden de dagelijkse talkshows niet uit. Probeer --datum met een eerdere dag, of "
              "--programmas alles.")
        return
    for e in gevonden:
        wie = ", ".join(f"{s['naam']} ({s['rol']})" if s.get("rol") else s["naam"]
                        for s in e.get("sprekers", []) if s.get("naam"))
        laat = " · na middernacht online gezet, mogelijk de uitzending van de dag erna" if e.get("na_middernacht") else ""
        print(f"## [{e['episode_id']}] {e['podcast']} — {e['aflevering']}")
        print(f"{e['afzender']} · {e['datum']} · {e['duur']}{laat}")
        if wie:
            print(f"Aan tafel (automatisch bepaald): {wie}")
        if e.get("beschrijving"):
            print(e["beschrijving"])
        print()


def cmd_transcript(args) -> None:
    e = api("transcript", id=args.id)
    if not e:
        sys.exit(f"Aflevering {args.id} bestaat niet.")
    van, tot = args.van * 60, (args.tot * 60 if args.tot is not None else None)
    print(f"# [{e['episode_id']}] {e['podcast']} — {e['aflevering']}")
    print(f"{e['afzender']} · {e['datum']} · {e['duur']} · geluid: {e['luister']}")
    print("Automatisch uitgeschreven. Namen voor de tekst zijn op de stem bepaald: meestal goed, niet altijd. "
          "Namen kunnen verkeerd gespeld zijn. Luisterlink bij een moment: het geluidsadres met #t=SECONDEN erachter.\n")
    for p in e["passages"]:
        if p["start_s"] < van or (tot is not None and p["start_s"] >= tot):
            continue
        beurten = p.get("beurten") or []
        tekst = "\n".join(f"{b['spreker']}: {b['tekst'].strip()}" for b in beurten) if beurten else p["tekst"]
        print(f"[{klok(p['start_s'])} · {int(p['start_s'])}s] {tekst}\n")


def cmd_zoek(args) -> None:
    dag, slugs = de_dag(args.datum), keuze(args.programmas)
    dagen = (date.today() - dag).days + 2
    treffers = api("zoek", q=args.query, sinds=f"{max(dagen, 2) * 24}h", limit=40)
    goed = {dag.isoformat(), (dag + timedelta(days=1)).isoformat()}
    treffers = [t for t in treffers if t["datum"] in goed and (slugs is None or t["slug"] in slugs)]
    if not treffers:
        print(f"Niets gevonden voor '{args.query}'. Losse woorden moeten samen in één passage van ~40 seconden "
              "vallen; probeer minder woorden, een synoniem, A OR B, of woord* voor een woordbegin.")
        return
    for t in treffers[:args.limit]:
        beurten = t.get("beurten") or []
        tekst = " ".join(f"{b['spreker']}: {b['tekst'].strip()}" for b in beurten) if beurten else t["tekst"]
        print(f"### [{t['episode_id']}] {t['podcast']} ({t['datum']}) op {t['tijd']} · {t['start_s']}s")
        print(tekst)
        print(f"Luister: {t['luister']}\n")


# Woorden die vallen waar het schuurt, lacht of nieuws wordt. Een vangnet naast het lezen, geen oordeel:
# het wijst plekken aan die een lezer niet mag overslaan.
BOTSING = re.compile(
    r"sorry hoor|laat me (even )?uitpraten|mag ik (even )?(uitpraten|mijn zin)|dat (zeg|zei) ik niet|dat heb ik niet gezegd|"
    r"dat zijn uw woorden|uw woorden|niet waar|onzin|flauwekul|belachelijk|schandalig|schandaal|hoe kunt u|hoe durf|"
    r"u luistert niet|geen antwoord|u draait|eromheen|verdacht|beschuldig|verwijt|nee,? nee|ho,? ho|wacht even|"
    r"doorheen (blijven )?praten|met alle respect|kom op|doe normaal|doe eens normaal", re.I)
NIEUWS = re.compile(
    r"juridische stappen|rechtszaak|naar de rechter|advocaat|aangifte|kort geding|aftreden|stapt op|ontslag|excuses|"
    r"voor het eerst|nooit eerder|onthul|geheim|ik kan (u )?(vertellen|melden)|primeur|toezegg|beloof|garandeer|"
    r"wantrouwen|kabinetscrisis|breuk|opgestapt|geschorst", re.I)
GEVOEL = re.compile(r"schiet (ik )?(weer )?vol|tranen|huilen|kippenvel|emotioneel|geraakt|slappe lach|kapot gelachen|"
                    r"niet te geloven|echt waar\?|dat meen je|ongelooflijk|krankzinnig|bizar|nep", re.I)


def hitte(p: dict) -> tuple[float, list[str]]:
    """Hoeveel er in een passage van ~40 seconden gebeurt: snelle wisselingen, vragen, en woorden die
    op een botsing, nieuws of emotie wijzen."""
    beurten = p.get("beurten") or []
    kort = sum(1 for b in beurten if len(b["tekst"].split()) <= 8)
    tekst = p["tekst"]
    waarom, score = [], 0.0
    if len(beurten) >= 5:
        score += min(len(beurten), 12) * 0.5 + kort * 0.4
        waarom.append(f"{len(beurten)} beurten")
    for naam, patroon, gewicht in (("botsing", BOTSING, 2.5), ("nieuws", NIEUWS, 2.5), ("gevoel", GEVOEL, 2.0)):
        gevonden = sorted({m.group().lower() for m in patroon.finditer(tekst)})
        if gevonden:
            score += gewicht * len(gevonden)
            waarom.append(f"{naam}: {', '.join(gevonden[:4])}")
    vragen = tekst.count("?")
    if vragen >= 3:
        score += vragen * 0.4
        waarom.append(f"{vragen} vragen")
    return score, waarom


def cmd_wrijving(args) -> None:
    e = api("transcript", id=args.id)
    if not e:
        sys.exit(f"Aflevering {args.id} bestaat niet.")
    gemeten = [(hitte(p), p) for p in e["passages"]]
    top = sorted(gemeten, key=lambda x: -x[0][0])[:args.n]
    drempel = top[-1][0][0] if top else 0
    print(f"# Wrijving in [{e['episode_id']}] {e['podcast']} — de {len(top)} heetste passages, op tijd\n"
          "Een vangnet: elk van deze plekken hoort in het logboek te staan, als moment of met de reden waarom niet. "
          "Wat hier ontbreekt kan nog steeds een moment zijn (een stille bekentenis telt geen uitroeptekens).\n")
    for (score, waarom), p in gemeten:
        if score >= drempel and score > 0 and ((score, waarom), p) in top:
            begin = " ".join(p["tekst"].split()[:22])
            print(f"[{klok(p['start_s'])} · {int(p['start_s'])}s] {score:4.1f}  {'; '.join(waarom)}\n    {begin} …")


def cmd_programmas(_args) -> None:
    for p in api("status")["podcasts"]:
        ster = "*" if p["slug"] in TALKSHOWS else " "
        print(f"{ster} {p['slug']}: {p['naam']} ({p['afzender']})")
    print("\n* = doet standaard mee")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    gedeeld = argparse.ArgumentParser(add_help=False)
    gedeeld.add_argument("--datum", help="gisteren (standaard), vandaag of JJJJ-MM-DD")
    gedeeld.add_argument("--programmas", help="slugs met komma's, of 'alles'; standaard de talkshows")
    p = sub.add_parser("gisteren", parents=[gedeeld], help="de afleveringen van die dag met hun onderwerpen")
    p.add_argument("--json", action="store_true")
    p.set_defaults(f=cmd_gisteren)
    p = sub.add_parser("transcript", help="het transcript van één aflevering")
    p.add_argument("id", type=int)
    p.add_argument("--van", type=int, default=0, help="vanaf deze minuut")
    p.add_argument("--tot", type=int, help="tot deze minuut")
    p.set_defaults(f=cmd_transcript)
    p = sub.add_parser("zoek", parents=[gedeeld], help="zoek in de afleveringen van die dag")
    p.add_argument("query")
    p.add_argument("--limit", type=int, default=12)
    p.set_defaults(f=cmd_zoek)
    p = sub.add_parser("wrijving", help="de passages waar het schuurt, als vangnet naast het lezen")
    p.add_argument("id", type=int)
    p.add_argument("-n", type=int, default=12, help="aantal passages")
    p.set_defaults(f=cmd_wrijving)
    p = sub.add_parser("programmas", help="alle gevolgde programma's")
    p.set_defaults(f=cmd_programmas)
    args = ap.parse_args()
    args.f(args)


if __name__ == "__main__":
    main()
