#!/usr/bin/env python3
"""Zet een nieuwe aflevering van de OchtendUpdate in de site-map (een checkout van de tak gh-pages) en bouwt
feed.xml en index.html opnieuw.

    python3 tools/bouw_feed.py --site ../site --datum 2026-12-11 --mp3 podcast.mp3 \
        --titel "OchtendUpdate: vrijdag 11 december" --notities archief/2026-12-11/briefing.md

Houdt alleen de laatste BEWAAR afleveringen; oudere mp3's verdwijnen uit de map. Daarna zet
tools/publiceer.sh de site-map als één verse commit op gh-pages, zodat de repo niet elke dag 10 MB groeit.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

TOOLS = Path(__file__).resolve().parent
BASIS = "https://jangiesen.github.io/OchtendUpdate"
NAAM = "OchtendUpdate"
OMSCHRIJVING = ("Elke ochtend de belangrijkste momenten uit de talkshows en Nieuwsuur van gisteren, met extra "
                "aandacht voor tv, media, tech en AI. Persoonlijke podcast, alleen voor eigen gebruik; de "
                "fragmenten zijn van de genoemde omroepen. Weer: Open-Meteo.com.")
BEWAAR = 7


def md_naar_html(md: str) -> str:
    """Genoeg Markdown voor de shownotes: koppen, lijsten, vet, cursief en links."""
    uit, in_lijst = [], False
    for regel in md.splitlines():
        r = html.escape(regel.rstrip(), quote=False)
        r = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{html.escape(html.unescape(m.group(2)))}">{m.group(1)}</a>', r)
        r = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", r)
        r = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", r)
        lijst = re.match(r"^\s*[-*] (.*)", r)
        if lijst:
            if not in_lijst:
                uit.append("<ul>")
                in_lijst = True
            uit.append(f"<li>{lijst.group(1)}</li>")
            continue
        if in_lijst:
            uit.append("</ul>")
            in_lijst = False
        kop = re.match(r"^(#{1,3}) (.*)", r)
        if kop:
            n = len(kop.group(1)) + 1
            uit.append(f"<h{n}>{kop.group(2)}</h{n}>")
        elif r.strip() == "---":
            uit.append("<hr>")
        elif r.strip():
            uit.append(f"<p>{r}</p>")
    if in_lijst:
        uit.append("</ul>")
    return "\n".join(uit)


def duur(mp3: Path) -> int:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp3)],
                         capture_output=True, text=True).stdout.strip()
    return int(float(out or 0))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--site", required=True, help="checkout van de tak gh-pages")
    ap.add_argument("--datum", required=True, help="de dag waar de aflevering over gaat, JJJJ-MM-DD")
    ap.add_argument("--mp3", required=True)
    ap.add_argument("--titel", required=True)
    ap.add_argument("--notities", help="briefing.md, komt als shownotes in de feed")
    ap.add_argument("--uitgebracht", help="publicatietijd (ISO); standaard nu")
    a = ap.parse_args()
    HIER = Path(a.site).resolve()
    HIER.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(TOOLS / "cover.jpg", HIER / "cover.jpg")
    (HIER / ".nojekyll").touch()

    map_ = HIER / "afleveringen"
    map_.mkdir(exist_ok=True)
    lijst_pad = HIER / "afleveringen.json"
    lijst = json.loads(lijst_pad.read_text(encoding="utf-8")) if lijst_pad.exists() else []

    doel = map_ / f"{a.datum}.mp3"
    shutil.copyfile(a.mp3, doel)
    notities = Path(a.notities).read_text(encoding="utf-8") if a.notities else ""
    notities = "\n".join(r for r in notities.splitlines() if not r.startswith("# "))  # de titel staat al in de feed
    uit = (datetime.fromisoformat(a.uitgebracht) if a.uitgebracht
           else datetime.now(ZoneInfo("Europe/Amsterdam")))
    nieuw = {"datum": a.datum, "titel": a.titel, "bestand": doel.name, "bytes": doel.stat().st_size,
             "duur": duur(doel), "uitgebracht": uit.isoformat(), "notities": notities}
    lijst = [x for x in lijst if x["datum"] != a.datum] + [nieuw]
    lijst.sort(key=lambda x: x["datum"], reverse=True)
    weg, lijst = lijst[BEWAAR:], lijst[:BEWAAR]
    for x in weg:
        (map_ / x["bestand"]).unlink(missing_ok=True)
    lijst_pad.write_text(json.dumps(lijst, ensure_ascii=False, indent=1), encoding="utf-8")

    items = []
    for x in lijst:
        url = f"{BASIS}/afleveringen/{x['bestand']}"
        pub = format_datetime(datetime.fromisoformat(x["uitgebracht"]).astimezone(timezone.utc))
        d = x["duur"]
        items.append(f"""    <item>
      <title>{html.escape(x['titel'])}</title>
      <guid isPermaLink="false">ochtendupdate-{x['datum']}</guid>
      <pubDate>{pub}</pubDate>
      <enclosure url="{url}" length="{x['bytes']}" type="audio/mpeg" />
      <itunes:duration>{d // 3600:02}:{d // 60 % 60:02}:{d % 60:02}</itunes:duration>
      <description><![CDATA[{md_naar_html(x['notities']).replace(']]>', ']]&gt;')}]]></description>
    </item>""")
    # Een nieuw adres zodra de cover verandert: podcast-apps bewaren covers lang op hun oude adres.
    cover = f"{BASIS}/cover.jpg?v={hashlib.sha1((HIER / 'cover.jpg').read_bytes()).hexdigest()[:8]}"
    feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{NAAM}</title>
    <link>{BASIS}/</link>
    <atom:link href="{BASIS}/feed.xml" rel="self" type="application/rss+xml" />
    <description>{html.escape(OMSCHRIJVING)}</description>
    <language>nl-nl</language>
    <itunes:author>Jan</itunes:author>
    <itunes:explicit>false</itunes:explicit>
    <itunes:block>Yes</itunes:block>
    <itunes:image href="{cover}" />
    <image><url>{html.escape(cover)}</url><title>{NAAM}</title><link>{BASIS}/</link></image>
{chr(10).join(items)}
  </channel>
</rss>
"""
    (HIER / "feed.xml").write_text(feed, encoding="utf-8")
    regels = "\n".join(f'<li><a href="afleveringen/{x["bestand"]}">{html.escape(x["titel"])}</a></li>' for x in lijst)
    (HIER / "index.html").write_text(f"""<!doctype html><html lang="nl"><meta charset="utf-8">
<meta name="robots" content="noindex"><title>{NAAM}</title>
<body style="font-family:system-ui;max-width:40rem;margin:3rem auto;padding:0 1rem">
<h1>{NAAM}</h1><p>Persoonlijke podcast. Abonneren: <code>{BASIS}/feed.xml</code></p><ul>{regels}</ul></body></html>
""", encoding="utf-8")
    print(f"{len(lijst)} afleveringen in de feed; nieuwste: {nieuw['titel']} ({nieuw['duur'] // 60} min)")


if __name__ == "__main__":
    main()
