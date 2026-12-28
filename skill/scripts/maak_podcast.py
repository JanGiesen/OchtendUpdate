#!/usr/bin/env python3
"""Monteert een korte podcast uit een draaiboek: gesproken tussenteksten (ElevenLabs) en fragmenten uit
de talkshows, in de volgorde van het draaiboek.

    maak_podcast.py sleutel                          vraagt om de sleutel van de stemdienst en bewaart hem
    maak_podcast.py stemmen                          de stemmen in het account
    maak_podcast.py bedje                            laat een muziekbedje maken (ElevenLabs) en bewaart het
    maak_podcast.py controleer draaiboek.json        zoekt alle fragmenten op, zonder geluid te maken
    maak_podcast.py maak draaiboek.json -o uit.mp3   de podcast

Draaiboek:

    {"titel": "Talkshows van maandag 7 december",
     "stem": "VOICE_ID",                      (mag ook met --stem of in de voorkeuren)
     "delen": [
       {"stem": "Goedemorgen. Gisteren ging het aan drie tafels over de nieuwe partij van Mona Keijzer."},
       {"fragment": {"aflevering": 25656, "van": "Nou, ik denk dat er echt wel kans is",
                     "tot": "bij kiezers die iets anders willen.", "rond": "3:55"}},
       {"stem": "Bij Pauw en De Wit klonk het anders."}
     ]}

Een fragment wijs je aan met de eerste en de laatste woorden zoals ze in het transcript staan; het script
zoekt daar de tijden bij, op het woord nauwkeurig. `rond` (m:ss of seconden) is nodig als dezelfde woorden
vaker vallen. Nodig: ffmpeg, en een sleutel van een stemdienst: ElevenLabs (eigen stem) of OpenAI.
`sleutel` vraagt erom, controleert hem en bewaart hem in ~/.config/gisteren-gehoord/; een sleutel in
de omgeving (ELEVENLABS_API_KEY, OPENAI_API_KEY) werkt ook, net als die regel in een .env in die map of
in de werkmap. Met TALKSHOW_MAP wijs je een andere map aan voor sleutel, voorkeuren en bedje.

Onder de stem loopt een muziekbedje als er een is: ~/.config/gisteren-gehoord/bedje.mp3 (gemaakt met
`bedje`), of een eigen bestand via "bedje" in de voorkeuren of het draaiboek. De fragmenten blijven
kaal. Het tempo van de stem staat in de voorkeuren ("tempo", standaard 1.12).
"""
from __future__ import annotations

import argparse
import array
import base64
import getpass
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
import http.client
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BRON = os.environ.get("TALKSHOW_BRON", "https://bubbel.jeroenwollaars.nl").rstrip("/")
MAP = Path(os.environ.get("TALKSHOW_MAP", Path.home() / ".config" / "gisteren-gehoord"))
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"
DIENSTEN = {
    "elevenlabs": {"naam": "ElevenLabs", "env": "ELEVENLABS_API_KEY", "waar": "elevenlabs.io → Developers → API Keys",
                   "model": os.environ.get("ELEVENLABS_MODEL", "eleven_v4")},
    "openai": {"naam": "OpenAI", "env": "OPENAI_API_KEY", "waar": "platform.openai.com → API keys",
               "model": os.environ.get("OPENAI_TTS_MODEL", "gpt-4o-mini-tts")},
    "azure": {"naam": "Azure", "env": "AZURE_SPEECH_KEY",
              "waar": "portal.azure.com → je Speech-resource → Keys and Endpoint (Key 1)", "model": "azure-neural"},
}
OPENAI_STEMMEN = ["alloy", "ash", "ballad", "coral", "echo", "fable", "nova", "onyx", "sage", "shimmer"]
RUIMER = (0, 15, 30, 60)  # seconden geluid extra rond een fragment dat niet te vinden is, oplopend
MAX_FRAGMENT_S = 120  # langer is geen hoogtepunt meer; knip het op of vat het samen (bij ons 120 i.p.v. 75)
# Uitgevers die bij elke download andere reclame invoegen: de tijden van het transcript kloppen dan niet
# met het bestand dat je nu binnenhaalt, en het fragment moet op het geluid worden teruggezocht.
WISSELENDE_RECLAME = re.compile(r"omny\.fm|art19|megaphone|acast|byspotify|op3\.dev|podtrac|pdst\.fm|chrt\.fm|simplecast|libsyn")
HZ, RATE = 10, 16000
TEMPO = 1.12       # de stem iets vlotter dan de dienst hem aflevert
BED_ZACHT, BED_VOL = 0.2, 0.85   # het bedje onder de stem, en als het even alleen klinkt (bedje staat op -20 LUFS)
SFEER = ("Understated modern news podcast underscore. Soft pulsing synth bass, light brushed percussion, warm pads, "
         "around 105 bpm, steady and forward-moving, no lead melody, no vocals, instrumental, stays in the background.")


def stop(tekst: str) -> None:
    sys.exit(f"FOUT: {tekst}")


def api(pad: str, **q):
    url = f"{BRON}/api/{pad}?" + urllib.parse.urlencode(q)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "gisteren-gehoord/1"}), timeout=120) as r:
        return json.load(r)


def ffmpeg(*args: str) -> None:
    r = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", *args], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[-400:] or "ffmpeg mislukte")


# ---------- fragmenten opzoeken ----------

def kaal(woord: str) -> str:
    t = unicodedata.normalize("NFD", woord.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in t if not unicodedata.combining(c)))


def seconden(waarde) -> float | None:
    if waarde in (None, ""):
        return None
    if isinstance(waarde, (int, float)):
        return float(waarde)
    delen = [float(x) for x in str(waarde).replace("s", "").split(":")]
    return sum(x * 60 ** i for i, x in enumerate(reversed(delen)))


def woorden(aflevering: dict) -> list[tuple[str, float, float]]:
    """Elk woord van de aflevering met begin en eind in seconden. Waar het transcript alleen een tijd per
    zin of per passage heeft, worden de woorden daartussen naar hun lengte verdeeld."""
    uit: list[list] = []
    for p in aflevering["passages"]:
        tekst, marks = p["tekst"], p.get("marks") or [[0, p["start_s"]]]
        marks = [(int(pos), float(t)) for pos, t in marks] + [(len(tekst), float(p["eind_s"]))]
        for (pos, t), (pos2, t2) in zip(marks, marks[1:]):
            stuk = tekst[pos:pos2]
            t2 = max(t2, t)
            for m in re.finditer(r"\S+", stuk):
                a = t + (t2 - t) * m.start() / max(len(stuk), 1)
                b = t + (t2 - t) * m.end() / max(len(stuk), 1)
                if kaal(m.group()):
                    uit.append([kaal(m.group()), a, b])
    # Een tijd per woord zegt waar het begint; het loopt tot het volgende, maar niet langer dan het woord
    # kan duren: wat erna klinkt en niet is uitgeschreven ("ja, precies") hoort er niet bij.
    for w, volgende in zip(uit, uit[1:]):
        w[2] = max(w[1] + 0.05, min(volgende[1], w[1] + 0.3 + 0.07 * len(w[0]))) if volgende[1] > w[1] else w[2]
    return [tuple(w) for w in uit]


def plekken(lijst: list[tuple], zin: str) -> list[int]:
    zoek = [kaal(w) for w in zin.split() if kaal(w)]
    if not zoek:
        return []
    kale = [w[0] for w in lijst]
    return [i for i in range(len(kale) - len(zoek) + 1) if kale[i:i + len(zoek)] == zoek]


def zoek_fragment(aflevering: dict, f: dict, nr: int) -> tuple[float, float, str]:
    lijst = woorden(aflevering)
    naam = f"deel {nr} (aflevering {aflevering['episode_id']})"
    if "van" not in f or "tot" not in f:
        stop(f"{naam}: een fragment heeft 'van' en 'tot' nodig, de eerste en laatste woorden uit het transcript.")
    rond = seconden(f.get("rond"))
    begin = plekken(lijst, f["van"])
    if not begin:
        stop(f"{naam}: de beginwoorden “{f['van']}” staan niet zo in het transcript. Neem ze letterlijk over "
             "(4 tot 8 woorden, binnen één beurt).")
    if len(begin) > 1 and rond is None:
        tijden = ", ".join(f"{int(lijst[i][1]) // 60}:{int(lijst[i][1]) % 60:02}" for i in begin[:6])
        stop(f"{naam}: “{f['van']}” valt {len(begin)} keer ({tijden}). Geef 'rond' mee, of neem meer woorden.")
    a = min(begin, key=lambda i: abs(lijst[i][1] - rond)) if rond is not None else begin[0]
    n_tot = len([w for w in f["tot"].split() if kaal(w)])
    eind = [i + n_tot - 1 for i in plekken(lijst, f["tot"]) if i + n_tot - 1 >= a]
    if not eind:
        stop(f"{naam}: de slotwoorden “{f['tot']}” komen na het begin niet meer voor in het transcript.")
    b = eind[0]
    start, einde = lijst[a][1], lijst[b][2]
    if einde - start > MAX_FRAGMENT_S:
        stop(f"{naam}: het fragment duurt {einde - start:.0f} seconden; houd het onder de {MAX_FRAGMENT_S}. "
             "Kies een korter stuk of knip het in tweeën met een zin van de stem ertussen.")
    if einde - start < 1.5:
        stop(f"{naam}: het fragment duurt nog geen twee seconden; kloppen 'van' en 'tot'?")
    return start, einde, " ".join(w[0] for w in lijst[a:b + 1])


# ---------- geluid ----------

def afdruk(pad: Path) -> bytes:
    """Hoe hard het geluid is, tien keer per seconde: dezelfde maat als de bron bewaart."""
    frame = RATE // HZ * 2
    p = subprocess.Popen(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(pad), "-vn", "-ac", "1", "-ar", str(RATE),
                          "-f", "s16le", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    uit = bytearray()
    while len(stuk := p.stdout.read(frame)) == frame:
        s = array.array("h", stuk)
        db = 10 * math.log10(sum(x * x for x in s) / len(s) / 32768 ** 2 + 1e-10)
        uit.append(max(0, min(255, round(2 * (db + 100)))))
    p.wait()
    return bytes(uit)


def verschuiving(ref: bytes, hier: bytes, start: float, einde: float) -> float | None:
    """Waar het stuk [start, einde] van het uitgeschreven bestand in dit bestand zit: het verschil in
    seconden, of None als het niet te vinden is. Vergelijkt de vorm van het volume, niet het niveau."""
    a, b = max(0, int(start * HZ) - 50), min(len(ref), int(einde * HZ) + 50)
    stuk = ref[a:b]
    if len(stuk) < 80 or len(hier) < len(stuk):
        return None
    gem = sum(stuk) / len(stuk)
    grof = [(k, stuk[k] - gem) for k in range(0, len(stuk), 4)]

    def afstand(j: int, punten) -> float:
        g = sum(hier[j + k] for k, _ in punten) / len(punten)
        return sum(abs(hier[j + k] - g - v) for k, v in punten) / len(punten)

    beste = sorted(range(len(hier) - len(stuk) + 1), key=lambda j: afstand(j, grof))[:25]
    alles = [(k, stuk[k] - gem) for k in range(len(stuk))]
    j = min(beste, key=lambda j: afstand(j, alles))
    return (j - a) / HZ if afstand(j, alles) < 6 else None  # 6 stappen = 3 dB gemiddeld verschil


class Bron:
    """Het geluid van één aflevering: één keer binnenhalen, daarna knippen."""

    def __init__(self, werk: Path):
        self.werk, self.klaar = werk, {}

    def haal(self, aflevering: dict, vers: bool = False) -> tuple[Path, bytes | None, bytes | None]:
        """`vers`: haal het geluid opnieuw op, ook als het er al is (andere reclame, andere kans om te vinden)."""
        eid = aflevering["episode_id"]
        if eid in self.klaar and not vers:
            return self.klaar[eid]
        url, pad = aflevering["luister"], self.werk / f"aflevering-{eid}.audio"
        if "youtube.com" in url:
            stop(f"aflevering {eid} is een YouTube-video; daar kan dit script geen fragment uit knippen.")
        # Bewaar opgehaalde uitzendingen een paar dagen, zodat een tweede montage ze niet opnieuw hoeft op te halen.
        opslag = MAP / "uitzendingen"
        opslag.mkdir(parents=True, exist_ok=True)
        for oud in opslag.glob("*.audio"):
            if time.time() - oud.stat().st_mtime > 3 * 86400:
                try:
                    oud.unlink()
                except OSError:
                    pass
        bewaard = opslag / f"{eid}.audio"
        if bewaard.exists() and bewaard.stat().st_size > 0 and not vers:
            print(f"  geluid van {aflevering['podcast']} (al opgehaald) …", file=sys.stderr)
        else:
            print(f"  geluid ophalen van {aflevering['podcast']} …", file=sys.stderr)
            deels = opslag / f"{eid}.deels"
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=300) as r, open(deels, "wb") as f:
                    shutil.copyfileobj(r, f)
                deels.replace(bewaard)
            except Exception as e:
                stop(f"het geluid van aflevering {eid} is niet op te halen: {e}")
        shutil.copyfile(bewaard, pad)
        ref = hier = None
        if WISSELENDE_RECLAME.search(url):
            try:
                g = api("geluid", id=eid)
                ref = base64.b64decode(g["afdruk"]) if g else None
            except Exception:
                ref = None
            hier = afdruk(pad) if ref else None
        self.klaar[eid] = (pad, ref, hier)
        return self.klaar[eid]

    def meet(self, aflevering: dict, start: float, einde: float) -> float | None:
        """De verschuiving van één fragment, gemeten op het geluid; None als het niet terug te vinden is.
        Een kort fragment heeft te weinig vorm om zeker te zijn: dan helpt het geluid eromheen."""
        _, ref, hier = self.haal(aflevering)
        if not (ref and hier):
            return None
        for marge in RUIMER:
            schuif = verschuiving(ref, hier, max(0, start - marge), einde + marge)
            if schuif is not None:
                return schuif
        return None

    def verschuivingen(self, fragmenten: list[dict]) -> list[tuple[float, str | None]]:
        """Per fragment de verschuiving en zo nodig een waarschuwing. In twee gangen: eerst alles meten,
        dan krijgt een fragment dat niet te vinden was de verschuiving van het dichtstbijzijnde fragment
        uit dezelfde aflevering dat wel gevonden is (de reclame ervoor is dan meestal dezelfde)."""
        wisselend = [bool(WISSELENDE_RECLAME.search(x["aflevering"]["luister"])) for x in fragmenten]
        gemeten = [self.meet(x["aflevering"], x["start"], x["einde"]) if w else 0.0
                   for x, w in zip(fragmenten, wisselend)]
        # Elke download heeft andere reclame. Is er in een aflevering iets niet terug te vinden, haal hem dan
        # opnieuw op (hooguit twee keer) en meet álle fragmenten uit die aflevering opnieuw op het nieuwe bestand.
        for eid in {x["aflevering"]["episode_id"] for x, w, g in zip(fragmenten, wisselend, gemeten) if w and g is None}:
            idx = [i for i, x in enumerate(fragmenten) if x["aflevering"]["episode_id"] == eid]
            for poging in range(2):
                if all(gemeten[i] is not None for i in idx):
                    break
                print(f"  {fragmenten[idx[0]]['aflevering']['podcast']}: fragment niet gevonden, geluid opnieuw ophalen …",
                      file=sys.stderr)
                self.haal(fragmenten[idx[0]]["aflevering"], vers=True)
                nieuw = [self.meet(fragmenten[i]["aflevering"], fragmenten[i]["start"], fragmenten[i]["einde"]) for i in idx]
                for i, g in zip(idx, nieuw):   # het bestand is vervangen: alleen deze metingen gelden nog
                    gemeten[i] = g
        uit = []
        for x, w, schuif in zip(fragmenten, wisselend, gemeten):
            if schuif is not None:
                uit.append((schuif, None))
                continue
            buren = [(abs(y["start"] - x["start"]), g) for y, v, g in zip(fragmenten, wisselend, gemeten)
                     if v and g is not None and y["aflevering"]["episode_id"] == x["aflevering"]["episode_id"]]
            begin = "deze uitgever voegt wisselende reclame in en het fragment was niet op het geluid terug te vinden: "
            if buren:
                schuif = min(buren)[1]
                uit.append((schuif, begin + f"verschuiving overgenomen van een ander fragment uit dezelfde uitzending "
                                            f"({schuif:+.1f} s), luister het na".replace(".", ",")))
            else:
                # Zonder enig houvast zou er een willekeurig stuk (vaak reclame) in de podcast komen: overslaan.
                uit.append((None, begin + "ook na opnieuw ophalen niet; dit fragment is overgeslagen"))
        return uit

    def knip(self, aflevering: dict, start: float, einde: float, uit: Path, schuif: float = 0.0) -> None:
        """Schrijft het fragment naar `uit`; `schuif` is de verschuiving uit `verschuivingen`."""
        pad, _, _ = self.haal(aflevering)
        start, einde = start + schuif, einde + schuif
        start = max(0, start - 0.3)   # de tijd van een woord ligt vaak net na zijn eerste klank
        duur = einde - start + 0.08
        ffmpeg("-ss", f"{start:.2f}", "-t", f"{duur:.2f}", "-i", str(pad), "-vn", "-ac", "1", "-ar", "44100",
               "-af", f"loudnorm=I=-17:TP=-1.5:LRA=11,afade=t=in:d=0.1,afade=t=out:st={max(duur - 0.18, 0):.2f}:d=0.18",
               str(uit))


# ---------- stem ----------

def uit_env_bestand(naam: str) -> str:
    """Zoekt NAAM=waarde in een .env in de map van de skill-instellingen of in de werkmap. Zo'n bestand
    schrijft bijvoorbeeld `npx @elevenlabs/cli onboard init`."""
    for bestand in (MAP / ".env", Path.cwd() / ".env"):
        try:
            regels = bestand.read_text().splitlines()
        except OSError:
            continue
        for regel in regels:
            m = re.match(rf"\s*(?:export\s+)?{re.escape(naam)}\s*=\s*(.*)", regel)
            if m:
                waarde = m.group(1).split(" #")[0].strip().strip("'\"")
                if waarde:
                    return waarde
    return ""


def bewaarde(dienst: str) -> str:
    """De sleutel, in deze volgorde: de omgeving, het eigen sleutelbestand, een .env."""
    naam = DIENSTEN[dienst]["env"]
    k = os.environ.get(naam, "").strip()
    bestand = MAP / f"{dienst}-sleutel"
    return k or (bestand.read_text().strip() if bestand.exists() else "") or uit_env_bestand(naam)


def vraag_sleutel(dienst: str) -> str:
    """Vraagt de sleutel aan wie achter het toetsenbord zit (de invoer blijft onzichtbaar), probeert hem
    en bewaart hem alleen voor deze gebruiker leesbaar."""
    d = DIENSTEN[dienst]
    print(f"De sleutel van {d['naam']} vind je op {d['waar']}.", file=sys.stderr)
    k = getpass.getpass(f"Plak je {d['naam']}-sleutel (je ziet niets verschijnen) en druk op enter: ").strip()
    if not k:
        stop("geen sleutel ingevuld.")
    try:
        if dienst == "azure":
            azure_token(k)
            print(f"De sleutel werkt (regio {azure_regio()}).", file=sys.stderr)
        elif dienst == "elevenlabs":
            n = len(json.loads(roep(dienst, "/v1/voices", sleutel_=k)).get("voices", []))
            print(f"De sleutel werkt: {n} stemmen in dit account.", file=sys.stderr)
        else:
            roep(dienst, "/v1/models", sleutel_=k)
            print("De sleutel werkt.", file=sys.stderr)
    except SystemExit as e:  # roep() stopt met de melding van de dienst zelf; geef die door
        reden = str(e.code).removeprefix("FOUT: ")
        hint = (" Bij ElevenLabs moet de sleutel toegang hebben tot Text to Speech en Voices (lezen), en voor het "
                "bedje ook tot Music Generation of Sound Effects."
                if dienst == "elevenlabs" and "weigerde (40" in reden else "")
        stop(f"de sleutel is niet bewaard. {reden}{hint}")
    MAP.mkdir(parents=True, exist_ok=True)
    bestand = MAP / f"{dienst}-sleutel"
    bestand.touch(mode=0o600)
    bestand.chmod(0o600)
    bestand.write_text(k + "\n")
    print(f"Bewaard in {bestand}.", file=sys.stderr)
    return k


def sleutel(dienst: str) -> str:
    k = bewaarde(dienst)
    if k:
        return k
    if sys.stdin.isatty():
        return vraag_sleutel(dienst)
    stop(f"er is nog geen sleutel van {DIENSTEN[dienst]['naam']}. Laat de gebruiker in een eigen terminal "
         f"`python3 {Path(__file__).resolve()} sleutel --dienst {dienst}` draaien: het script vraagt er dan om en "
         f"bewaart hem in {MAP}. Hier kan het niet vragen, want er zit geen toetsenbord aan deze run. Kan deze "
         "run niet bij die map, zet dan in beide TALKSHOW_MAP op een map die wel gedeeld is.")


def roep(dienst: str, pad: str, body: dict | None = None, sleutel_: str | None = None, zacht: bool = False) -> bytes | None:
    k = sleutel_ or sleutel(dienst)
    basis, kop = (("https://api.elevenlabs.io", {"xi-api-key": k}) if dienst == "elevenlabs"
                  else ("https://api.openai.com", {"Authorization": f"Bearer {k}"}))
    req = urllib.request.Request(basis + pad, headers={**kop, "Content-Type": "application/json"},
                                 data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        fout = f"{DIENSTEN[dienst]['naam']} weigerde ({e.code}): {e.read().decode(errors='replace')[:400]}"
        if zacht:
            print(fout, file=sys.stderr)
            return None
        stop(fout)
    except urllib.error.URLError as e:
        fout = f"{DIENSTEN[dienst]['naam']} is niet bereikbaar: {e}"
        if zacht:
            print(fout, file=sys.stderr)
            return None
        stop(fout)


def azure_regio() -> str:
    return os.environ.get("AZURE_SPEECH_REGION") or voorkeuren().get("azure_regio") or "westeurope"


def azure_roep(pad: str, ssml: str | None = None, sleutel_: str | None = None) -> bytes:
    """Microsoft Azure Speech: GET zonder ssml, anders een POST die mp3 teruggeeft."""
    k = sleutel_ or sleutel("azure")
    kop = {"Ocp-Apim-Subscription-Key": k, "User-Agent": "gisteren-gehoord"}
    if ssml is not None:
        kop.update({"Content-Type": "application/ssml+xml",
                    "X-Microsoft-OutputFormat": "audio-24khz-96kbitrate-mono-mp3"})
    req = urllib.request.Request(f"https://{azure_regio()}.tts.speech.microsoft.com{pad}", headers=kop,
                                 data=ssml.encode("utf-8") if ssml is not None else None)
    for poging in range(4):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read()
        except http.client.IncompleteRead:
            if poging == 3:
                stop("Azure brak de verbinding steeds halverwege af; probeer het straks nog eens.")
            time.sleep(2)
        except urllib.error.HTTPError as e:
            stop(f"Azure weigerde ({e.code}): {e.read().decode(errors='replace')[:400]}")
        except urllib.error.URLError as e:
            stop(f"Azure is niet bereikbaar: {e}")


def azure_token(k: str) -> None:
    """Lichte controle van de sleutel: vraag een tijdelijk token aan."""
    req = urllib.request.Request(f"https://{azure_regio()}.api.cognitive.microsoft.com/sts/v1.0/issueToken",
                                 headers={"Ocp-Apim-Subscription-Key": k, "Content-Length": "0"}, data=b"")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            r.read()
    except urllib.error.HTTPError as e:
        stop(f"Azure weigerde ({e.code}): {e.read().decode(errors='replace')[:400]}")
    except urllib.error.URLError as e:
        stop(f"Azure is niet bereikbaar: {e}")


def voorkeuren() -> dict:
    bestand = MAP / "voorkeuren.json"
    try:
        return json.loads(bestand.read_text(encoding="utf-8")) if bestand.exists() else {}
    except ValueError:
        return {}


def kies_dienst(*wensen: str | None) -> str:
    """Wat gevraagd is, anders de dienst waar al een sleutel van is, anders ElevenLabs."""
    d = next((w for w in wensen if w), None) or next((x for x in DIENSTEN if bewaarde(x)), "elevenlabs")
    if d not in DIENSTEN:
        stop(f"onbekende stemdienst '{d}'; kies uit {', '.join(DIENSTEN)}.")
    return d


class Terugval(Exception):
    """De gekozen stemdienst geeft geen geluid meer; de montage schakelt over op de terugvaldienst."""


def elevenlabs_tegoed() -> int | None:
    """Aantal tekens dat het ElevenLabs-abonnement nog heeft, of None als dat niet te zien is."""
    k = bewaarde("elevenlabs")
    if not k:
        return None
    req = urllib.request.Request("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": k})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            sub = json.loads(r.read())
        return int(sub["character_limit"]) - int(sub["character_count"])
    except (OSError, ValueError, KeyError):
        return None


def kies_stemdienst(dienst: str, terugval: str | None, tekens: int) -> tuple[str, str | None]:
    """Kiest vóór de montage één dienst voor de hele aflevering, zodat er niet halverwege van stem wisselt.
    Geeft (dienst, waarschuwing). Is er geen sleutel of te weinig tegoed voor de dienst, dan wordt het de terugval."""
    if not terugval or terugval == dienst:
        return dienst, None
    if not bewaarde(dienst):
        return terugval, f"geen sleutel voor {DIENSTEN[dienst]['naam']}: stem van {DIENSTEN[terugval]['naam']} gebruikt"
    if dienst == "elevenlabs":
        over = elevenlabs_tegoed()
        if over is not None and over < tekens * 1.05:
            return terugval, (f"ElevenLabs-tegoed is bijna op ({over} tekens over, ± {tekens} nodig): "
                              f"stem van {DIENSTEN[terugval]['naam']} gebruikt")
    return dienst, None


def spreek(tekst: str, dienst: str, stem: str | None, proef: bool, uit: Path, werk: Path, nr: int, tempo: float = TEMPO) -> None:
    rest = tempo  # wat de dienst niet zelf versnelt, doet ffmpeg (zonder de toonhoogte te veranderen)
    ruw = werk / f"stem-{nr}.{'aiff' if proef else 'mp3'}"
    # Wat al eens is ingesproken, kost bij een tweede montage geen tegoed meer.
    kluis = Path.home() / ".cache" / "gisteren-gehoord"
    merk = hashlib.sha256(json.dumps([dienst, stem, DIENSTEN[dienst]["model"], round(tempo, 2), tekst]).encode()).hexdigest()[:24]
    bewaard = kluis / f"{merk}.mp3"
    if proef:
        if not shutil.which("say"):
            stop("--proef gebruikt de stem van macOS (`say`) en die is hier niet.")
        stemmen = subprocess.run(["say", "-v", "?"], capture_output=True, text=True).stdout
        nl = next((line.split("  ")[0].strip() for line in stemmen.splitlines() if "nl_NL" in line), None)
        subprocess.run(["say", *(["-v", nl] if nl else []), "-o", str(ruw), tekst], check=True)
    elif bewaard.exists():
        ruw.write_bytes(bewaard.read_bytes())
        if dienst == "elevenlabs":
            rest = tempo / min(max(tempo, 0.7), 1.2)
    elif dienst == "elevenlabs":
        geluid = roep(dienst, f"/v1/text-to-speech/{stem}?output_format=mp3_44100_128",
                      {"text": tekst, "model_id": DIENSTEN[dienst]["model"],
                       "voice_settings": {"speed": round(min(max(tempo, 0.7), 1.2), 2)}}, zacht=True)
        if geluid is None:
            raise Terugval("ElevenLabs gaf geen geluid (tegoed op of storing)")
        ruw.write_bytes(geluid)
        rest = tempo / min(max(tempo, 0.7), 1.2)
    elif dienst == "azure":
        from xml.sax.saxutils import escape as xml_escape
        naam = stem or "nl-NL-MaartenNeural"
        ssml = (f'<speak version="1.0" xml:lang="nl-NL"><voice name="{naam}">'
                f'{xml_escape(tekst)}</voice></speak>')
        ruw.write_bytes(azure_roep("/cognitiveservices/v1", ssml))
    else:
        ruw.write_bytes(roep(dienst, "/v1/audio/speech", {
            "model": DIENSTEN[dienst]["model"], "voice": stem, "input": tekst, "response_format": "mp3",
            "instructions": "Spreek Nederlands, als een rustige radiopresentator die het nieuws van gisteren navertelt."}))
    if not proef and not bewaard.exists():
        kluis.mkdir(parents=True, exist_ok=True)
        for oud in kluis.glob("*.mp3"):
            if time.time() - oud.stat().st_mtime > 14 * 86400:
                oud.unlink()
        bewaard.write_bytes(ruw.read_bytes())
    kaal_ = "silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.08"  # zacht genoeg voor een "'s"
    snel = f",atempo={rest:.3f}" if abs(rest - 1) > 0.01 else ""
    # In twee stappen: met loudnorm in dezelfde keten als areverse loopt ffmpeg 7.1 bij sommige opnamen
    # vast op "Assertion best_input >= 0 failed" (ffmpeg_filter.c).
    geknipt = werk / f"stem-{nr}-geknipt.wav"
    ffmpeg("-i", str(ruw), "-ac", "1", "-ar", "44100",
           "-af", f"{kaal_},areverse,{kaal_},areverse{snel}", "-c:a", "pcm_f32le", str(geknipt))
    ffmpeg("-i", str(geknipt), "-ac", "1", "-ar", "44100", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", str(uit))
    geknipt.unlink(missing_ok=True)


def lengte(pad: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(pad)],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def kies_bedje(*wensen) -> Path | None:
    """Het eerste dat gevraagd is; False of "geen" zet het uit. Zonder wens: het bewaarde bedje, als het er is."""
    for w in wensen:
        if w is False or w in ("geen", "uit"):
            return None
        if w:
            pad = Path(str(w)).expanduser()
            if not pad.exists():
                stop(f"het bedje {pad} bestaat niet.")
            return pad
    return MAP / "bedje.mp3" if (MAP / "bedje.mp3").exists() else None


class Bedje:
    """De muziek onder de stem. Loopt door van tekst naar tekst (elke tekst pakt de draad op waar de vorige
    hem liet), zakt weg onder de stem en zwijgt tijdens de fragmenten."""

    def __init__(self, bron: Path, werk: Path):
        self.pad = werk / "bedje.wav"
        ffmpeg("-i", str(bron), "-ac", "1", "-ar", "44100", "-af", "loudnorm=I=-20:TP=-2:LRA=7", str(self.pad))
        self.duur, self.plek = lengte(self.pad), 0.0

    def onder(self, stem: Path, uit: Path, eerste: bool, laatste: bool) -> None:
        voor = 2.4 if eerste else 0.5      # het bedje alleen, vóór de stem
        na = 4.5 if laatste else 0.7       # en erna: kort uitklinken, aan het eind een staartje
        spraak = lengte(stem)
        totaal = voor + spraak + na
        if self.plek + totaal > self.duur:  # niet over de naad van de lus heen
            self.plek = 0.0
        a, b = voor - 0.35, voor + spraak   # zakken vlak voor de stem, opkomen erna
        op = BED_VOL if (eerste or laatste) else 0.5
        vol = (f"{BED_ZACHT}+({op if eerste else 0.45}-{BED_ZACHT})*clip(({a:.2f}-t)/0.35,0,1)"
               f"+({op if laatste else 0.45}-{BED_ZACHT})*clip((t-{b:.2f})/0.5,0,1)")
        ffmpeg("-i", str(stem), "-stream_loop", "-1", "-ss", f"{self.plek:.2f}", "-t", f"{totaal:.2f}", "-i", str(self.pad),
               "-filter_complex",
               f"[1]volume='{vol}':eval=frame,afade=t=in:d={0.6 if eerste else 0.3},"
               f"afade=t=out:st={totaal - (3.0 if laatste else 0.6):.2f}:d={3.0 if laatste else 0.6}[b];"
               f"[0]adelay={int(voor * 1000)}[v];[v][b]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[uit]",
               "-map", "[uit]", "-ac", "1", "-ar", "44100", "-t", f"{totaal:.2f}", str(uit))
        self.plek += totaal


# ---------- opdrachten ----------

def lees(pad: str) -> dict:
    try:
        d = json.loads(Path(pad).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        stop(f"draaiboek {pad} is niet te lezen: {e}")
    if not d.get("delen"):
        stop("het draaiboek heeft geen 'delen'.")
    return d


def opgezocht(d: dict) -> list[dict]:
    """Elk deel met wat er nodig is om het te maken; stopt met uitleg bij het eerste dat niet klopt."""
    afl: dict[int, dict] = {}
    uit = []
    for nr, deel in enumerate(d["delen"], 1):
        if "stem" in deel:
            if not str(deel["stem"]).strip():
                stop(f"deel {nr}: lege tekst.")
            uit.append({"soort": "stem", "tekst": str(deel["stem"]).strip()})
        elif "fragment" in deel:
            f = deel["fragment"]
            eid = int(f.get("aflevering", 0))
            if eid not in afl:
                afl[eid] = api("transcript", id=eid) or stop(f"deel {nr}: aflevering {eid} bestaat niet.")
            start, einde, tekst = zoek_fragment(afl[eid], f, nr)
            uit.append({"soort": "fragment", "aflevering": afl[eid], "start": start, "einde": einde, "tekst": tekst})
        elif "geluid" in deel:
            # Een vast geluid, zoals de leader na de opening: een naam in de instellingenmap (leader -> leader.mp3)
            # of een pad.
            naam = str(deel["geluid"]).strip()
            pad = Path(naam).expanduser()
            if not pad.is_absolute():
                pad = MAP / (naam if pad.suffix else f"{naam}.mp3")
            if not pad.exists():
                stop(f"deel {nr}: geluid {pad} bestaat niet.")
            uit.append({"soort": "geluid", "pad": pad, "tekst": pad.name})
        else:
            stop(f"deel {nr}: een deel is {{\"stem\": \"…\"}}, {{\"fragment\": {{…}}}} of {{\"geluid\": \"leader\"}}.")
    return uit


def overzicht(delen: list[dict]) -> None:
    woorden_stem = sum(len(x["tekst"].split()) for x in delen if x["soort"] == "stem")
    tekens = sum(len(x["tekst"]) for x in delen if x["soort"] == "stem")
    fragmenten = sum(x["einde"] - x["start"] for x in delen if x["soort"] == "fragment")
    for nr, x in enumerate(delen, 1):
        if x["soort"] == "stem":
            print(f"{nr:2}. stem      {x['tekst'][:90]}")
        elif x["soort"] == "geluid":
            print(f"{nr:2}. geluid    {x['tekst']} ({lengte(x['pad']):.0f}s)")
        else:
            a = x["aflevering"]
            print(f"{nr:2}. fragment  {a['podcast']} {int(x['start']) // 60}:{int(x['start']) % 60:02} "
                  f"({x['einde'] - x['start']:.0f}s)  {x['tekst'][:60]} … {x['tekst'][-40:]}")
    fragmenten += sum(lengte(x["pad"]) for x in delen if x["soort"] == "geluid")
    print(f"\nGeschat: {(woorden_stem / 3.0 + fragmenten) / 60:.1f} minuten, waarvan {fragmenten:.0f}s fragmenten; "
          f"{tekens} tekens voor de stem.")


# ---------- bronvermelding ----------

MAANDEN = ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober",
           "november", "december"]


def omroep(a: dict) -> str:
    """'NPO / AVROTROS' -> 'AVROTROS': de afzender zoals je hem noemt."""
    return a.get("afzender", "").split("/")[-1].strip()


def dag(a: dict) -> str:
    try:
        j, m, d = (int(x) for x in a["datum"].split("-"))
        return f"{d} {MAANDEN[m - 1]} {j}"
    except (KeyError, ValueError):
        return a.get("datum", "")


def klok(t: float) -> str:
    return f"{int(t) // 60}:{int(t) % 60:02}"


def gezegd(naam: str) -> str:
    """Een programmanaam zoals de stem hem uitspreekt, ook om te vergelijken met wat er in een tekst staat."""
    n = naam.replace("&", "en")
    n = re.sub(r"\b1\b", "één", n)
    return n.capitalize() if n.isupper() else n


def aftiteling(delen: list[dict]) -> str:
    """Eén zin die elke bron noemt: programma, omroep en dag. Wordt altijd uitgesproken."""
    afl: dict[int, dict] = {}
    for x in delen:
        if x["soort"] == "fragment":
            afl.setdefault(x["aflevering"]["episode_id"], x["aflevering"])
    if not afl:
        return ""
    namen = [f"{gezegd(a['podcast'])} van {omroep(a)}" if omroep(a) else gezegd(a["podcast"]) for a in afl.values()]
    rij = namen[0] if len(namen) == 1 else ", ".join(namen[:-1]) + " en " + namen[-1]
    dagen = sorted({a.get("datum", "") for a in afl.values()})
    wanneer = f", uitgezonden op {dag(next(iter(afl.values()))).rsplit(' ', 1)[0]}" if len(dagen) == 1 else ""
    return f"De fragmenten komen uit {rij}{wanneer}."


def met_aftiteling(d: dict, delen: list[dict]) -> list[dict]:
    """Zet de bronnen vóór de afscheidszin, of aan het eind als die er niet is."""
    zin = aftiteling(delen)
    uit = d.get("aftiteling", voorkeuren().get("aftiteling"))
    if not zin or uit is False:
        return delen
    deel = {"soort": "stem", "tekst": zin, "aftiteling": True}
    if delen[-1]["soort"] == "stem" and len(delen[-1]["tekst"]) < 200:
        return delen[:-1] + [{"soort": "stem", "tekst": f"{zin} {delen[-1]['tekst']}", "aftiteling": True}]
    return delen + [deel]


# Jan verstaat Nederlands, Engels en een beetje Duits. Een fragment in een andere taal (of met de vertaling van een
# tolk over een ander verstaanbare stem heen) hoort er niet in.
_NL = set("de het een en van ik je jij hij zij we wij dat die dit is zijn was niet wel ook maar dan als op in met voor "
          "aan er om naar bij nog al wat hoe heel gewoon moet kan zou heeft hebben want dus nou ja nee".split())
_EN = set("the a an and of to in is are was were it that this you we they he she not but with for on at be have has "
          "do does what so if or very".split())
_DE = set("der die das und ist nicht ich wir sie er es ein eine mit auf für zu den dem des auch aber wie".split())


def andere_taal(delen: list[dict]) -> list[str]:
    uit = []
    for nr, x in enumerate(delen, 1):
        if x["soort"] != "fragment":
            continue
        tekst = x["tekst"].lower()
        if re.search(r"[\u0400-\u04ff\u0600-\u06ff\u0590-\u05ff]", tekst):
            uit.append(f"deel {nr}: dit fragment bevat geen Nederlands, Engels of Duits schrift; kies een ander fragment.")
            continue
        woorden = re.findall(r"[a-zà-ÿ']+", tekst)
        if len(woorden) < 8:
            continue
        nl, en, de = (sum(w in t for w in woorden) / len(woorden) for t in (_NL, _EN, _DE))
        if max(nl, en, de) < 0.2:
            uit.append(f"deel {nr}: dit fragment lijkt niet in het Nederlands, Engels of Duits; kies een ander fragment.")
        elif en > nl and en >= de:
            uit.append(f"~deel {nr}: dit fragment is Engels; check dat er geen tolk over een andere taal heen praat "
                       "(dan is het origineel vaak te horen) en dat het geen vertaalde voice-over is.")
    return uit


def ongenoemd(delen: list[dict]) -> list[str]:
    """Fragmenten waarvan het programma niet valt in de tekst die eraan voorafgaat: de luisteraar weet dan
    niet waar hij naar luistert."""
    uit, vorige, laatste = [], "", None
    plat = lambda t: re.sub(r"[^a-z0-9é ]", "", t.lower().replace("&", "en"))  # noqa: E731
    for nr, x in enumerate(delen, 1):
        if x["soort"] == "stem":
            vorige = plat(x["tekst"])
        elif x["soort"] == "fragment":
            programma = x["aflevering"]["podcast"]
            # Komt het vorige fragment uit hetzelfde programma, dan weet de luisteraar al waar hij is.
            if programma != laatste and plat(gezegd(programma)) not in vorige and plat(programma) not in vorige:
                uit.append(f"deel {nr}: de tekst ervoor noemt het programma niet ({programma}).")
            laatste = programma
    return uit


def bronnenlijst(titel: str, hoofdstukken: list[dict]) -> str:
    regels = [f"# Bronnen bij {titel}", "",
              "Elk fragment in de podcast, met de plek in de podcast, de uitzending en een link naar het moment "
              "in het oorspronkelijke geluid. De fragmenten zijn van de genoemde omroepen.", ""]
    for h in hoofdstukken:
        if h["soort"] == "fragment":
            a = h["aflevering"]
            regels.append(f"- **{klok(h['van'])}** — {a['podcast']} ({a.get('afzender', '')}), {dag(a)}, vanaf "
                          f"{klok(h['start'])}: [luister]({a['luister']}#t={int(h['start'])}) · “{a['aflevering']}”")
    return "\n".join(regels) + "\n"


def cmd_controleer(args) -> None:
    d = lees(args.draaiboek)
    delen = opgezocht(d)
    overzicht(met_aftiteling(d, delen))
    for w in ongenoemd(delen) + andere_taal(delen):
        print(f"OPMERKING: {w[1:]}" if w.startswith("~") else f"LET OP: {w}")


def cmd_maak(args) -> None:
    if not shutil.which("ffmpeg"):
        stop("ffmpeg is nodig (macOS: brew install ffmpeg).")
    d = lees(args.draaiboek)
    vk = voorkeuren()
    dienst = kies_dienst(args.dienst, d.get("dienst"), vk.get("dienst"))
    terugval = args.terugval or d.get("dienst_terugval") or vk.get("dienst_terugval")
    stemmen = {**(vk.get("stemmen") or {}), **(d.get("stemmen") or {})}  # per dienst: {"elevenlabs": "<voice_id>", ...}

    gekozen = dienst

    def stem_van(dienst_: str) -> str | None:
        if args.stem and dienst_ == gekozen:
            return args.stem
        # Oude voorkeuren hebben één "stem": die hoort bij Azure.
        return stemmen.get(dienst_) or ((d.get("stem") or vk.get("stem")) if dienst_ == "azure" else None)

    tempo = float(args.tempo or d.get("tempo") or vk.get("tempo") or TEMPO)
    bedbron = kies_bedje(False if args.zonder_bedje else None, args.bedje, d.get("bedje"), vk.get("bedje"))
    delen = opgezocht(d)
    waarschuwingen = ongenoemd(delen) + [w for w in andere_taal(delen) if not w.startswith("~")]
    if terugval and not args.proef:
        tekens = sum(len(x["tekst"]) for x in delen if x["soort"] == "stem")
        dienst, w = kies_stemdienst(dienst, terugval, tekens)
        if w:
            waarschuwingen.append(w)
            print(f"LET OP: {w}", file=sys.stderr)
    stem = stem_van(dienst)
    if not args.proef:
        sleutel(dienst)  # vóór het werk begint, niet halverwege; vraagt erom als er een toetsenbord is
        if not stem:
            stop(f"geen stem gekozen. Bekijk ze met `maak_podcast.py stemmen --dienst {dienst}` en geef er een mee "
                 "met --stem, in het draaiboek of in de voorkeuren.")
    delen = met_aftiteling(d, delen)
    overzicht(delen)
    uit = Path(args.uit).expanduser()
    uit.parent.mkdir(parents=True, exist_ok=True)
    hoofdstukken, t = [], 0.0
    with tempfile.TemporaryDirectory(prefix="talkshow-") as tmp:
        werk = Path(tmp)
        bron, stukken = Bron(werk), []
        bed = Bedje(bedbron, werk) if bedbron else None
        stilte = werk / "stilte.wav"   # met een bedje vult de muziek de adempauze; zonder is die stilte nodig
        ffmpeg("-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "0.12" if bed else "0.35", str(stilte))
        # Eerst van alle fragmenten de verschuiving bepalen, dan pas knippen: een fragment dat niet op het
        # geluid te vinden is, leent de verschuiving van een ander fragment uit dezelfde aflevering.
        fragmenten = [(nr, x) for nr, x in enumerate(delen, 1) if x["soort"] == "fragment"]
        schuiven, overslaan = {}, set()
        for (nr, x), (schuif, w) in zip(fragmenten, bron.verschuivingen([x for _, x in fragmenten])):
            schuiven[nr] = schuif
            if w:
                waarschuwingen.append(f"deel {nr} ({x['aflevering']['podcast']}): {w}")
            if schuif is None:
                overslaan.add(nr)
                # De inleiding hoort bij dit fragment als die er direct voor staat en zelf niet de opening is.
                if nr > 2 and delen[nr - 2]["soort"] == "stem" and (nr == len(delen) or delen[nr]["soort"] != "fragment"):
                    overslaan.add(nr - 1)
        for nr, x in enumerate(delen, 1):
            if nr in overslaan:
                continue
            wav = werk / f"deel-{nr:03}.wav"
            if x["soort"] == "stem":
                print(f"  stem {nr} …", file=sys.stderr)
                kaal_wav = werk / f"stem-{nr:03}.wav"
                try:
                    spreek(x["tekst"], dienst, stem, args.proef, kaal_wav if bed else wav, werk, nr, tempo)
                except Terugval as e:
                    if not terugval or terugval == dienst:
                        stop(str(e))
                    w = f"{e}: vanaf deel {nr} de stem van {DIENSTEN[terugval]['naam']} (daarvoor nog {DIENSTEN[dienst]['naam']})"
                    waarschuwingen.append(w)
                    print(f"LET OP: {w}", file=sys.stderr)
                    dienst = terugval
                    stem = stem_van(dienst)
                    sleutel(dienst)
                    spreek(x["tekst"], dienst, stem, args.proef, kaal_wav if bed else wav, werk, nr, tempo)
                if bed:
                    bed.onder(kaal_wav, wav, eerste=nr == 1, laatste=nr == len(delen))
            elif x["soort"] == "geluid":
                print(f"  geluid {nr} ({x['tekst']}) …", file=sys.stderr)
                ffmpeg("-i", str(x["pad"]), "-ac", "1", "-ar", "44100", "-af", "loudnorm=I=-17:TP=-1.5:LRA=11", str(wav))
            else:
                bron.knip(x["aflevering"], x["start"], x["einde"], wav, schuiven[nr])
            stukken += [wav, stilte]
            duur = lengte(wav)
            hoofdstukken.append({**x, "van": t, "tot": t + duur})
            t += duur + lengte(stilte)
        titel = d.get("titel", "Gisteren gehoord")
        lijst = werk / "lijst.txt"
        lijst.write_text("".join(f"file '{p}'\n" for p in stukken[:-1]), encoding="utf-8")
        # De bron van elk fragment reist mee in het bestand: als hoofdstuk (podcast-apps tonen de titel
        # terwijl het fragment speelt) en als beschrijving.
        schoon = lambda v: re.sub(r"([=;#\\\n])", r"\\\1", v)  # noqa: E731
        meta = [";FFMETADATA1", f"title={schoon(titel)}", "artist=Gisteren gehoord"]
        bronnen = "; ".join(dict.fromkeys(f"{h['aflevering']['podcast']} ({omroep(h['aflevering'])}, {dag(h['aflevering'])})"
                                          for h in hoofdstukken if h["soort"] == "fragment"))
        meta.append(f"comment={schoon('Fragmenten: ' + bronnen)}")
        for h in hoofdstukken:
            if h["soort"] == "fragment":
                a = h["aflevering"]
                kop = f"{a['podcast']} ({omroep(a)}), {dag(a)}, {klok(h['start'])}"
            else:
                kop = "Bronnen" if h.get("aftiteling") else titel
            meta += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={int(h['van'] * 1000)}", f"END={int(h['tot'] * 1000)}",
                     f"title={schoon(kop)}"]
        (werk / "meta.txt").write_text("\n".join(meta) + "\n", encoding="utf-8")
        ffmpeg("-f", "concat", "-safe", "0", "-i", str(lijst), "-i", str(werk / "meta.txt"), "-map", "0:a",
               "-map_metadata", "1", "-map_chapters", "1", "-c:a", "libmp3lame", "-b:a", "96k", "-id3v2_version", "3", str(uit))
    lijstje = uit.with_name(uit.stem + "-bronnen.md")
    lijstje.write_text(bronnenlijst(titel, hoofdstukken), encoding="utf-8")
    print(f"\nKlaar: {uit} ({lengte(uit) / 60:.1f} min, {'met' if bedbron else 'zonder'} bedje)"
          f"{' — PROEF met computerstem' if args.proef else ''}")
    print(f"Bronnen: {lijstje} (ook als hoofdstukken in het bestand"
          f"{', en uitgesproken aan het eind' if any(h.get('aftiteling') for h in hoofdstukken) else ''})")
    if not bedbron:
        print("Geen bedje gevonden: maak er een met `maak_podcast.py bedje`, of geef een eigen bestand mee met --bedje.")
    for w in waarschuwingen:
        print(f"LET OP: {w}")


def cmd_bedje(args) -> None:
    """Laat ElevenLabs een instrumentaal bedje componeren en bewaart het voor alle volgende afleveringen."""
    sfeer = args.sfeer or SFEER
    print("Bedje laten maken, dat duurt een halve minuut …", file=sys.stderr)
    geluid = roep("elevenlabs", "/v1/music?output_format=mp3_44100_128",
                  {"prompt": sfeer, "music_length_ms": int(args.seconden * 1000)}, zacht=True)
    if geluid is None:  # muziek zit niet in elk abonnement; een geluidseffect dat rondloopt kan wel
        print("Muziek lukt niet met dit account; ik probeer een korter bedje dat rondloopt.", file=sys.stderr)
        geluid = roep("elevenlabs", "/v1/sound-generation", {"text": "Loopable " + sfeer, "duration_seconds": 22,
                                                             "loop": True, "model_id": "eleven_text_to_sound_v2"})
    uit = Path(args.uit).expanduser() if args.uit else MAP / "bedje.mp3"
    uit.parent.mkdir(parents=True, exist_ok=True)
    uit.write_bytes(geluid)
    print(f"Bewaard: {uit} ({lengte(uit):.0f} s). Het loopt voortaan onder de stem; een ander bedje maak je met "
          "--sfeer \"…\" (Engels werkt het best).")


def cmd_sleutel(args) -> None:
    if not sys.stdin.isatty():
        stop("dit moet in een terminal, zodat de sleutel getypt kan worden zonder dat hij ergens in beeld komt.")
    vraag_sleutel(args.dienst or "elevenlabs")


def cmd_stemmen(args) -> None:
    dienst = kies_dienst(args.dienst, voorkeuren().get("dienst"))
    if dienst == "azure":
        nl = [v for v in json.loads(azure_roep("/cognitiveservices/voices/list")) if v.get("Locale", "").startswith("nl-")]
        print("Nederlandse stemmen van Azure:")
        for v in sorted(nl, key=lambda v: (v["Locale"] != "nl-NL", v["ShortName"])):
            print(f"  {v['ShortName']}  ({v.get('Gender', '?')}, {v['Locale']})")
        return
    if dienst == "openai":
        sleutel(dienst)
        print("Stemmen van OpenAI (geen eigen stem mogelijk):\n  " + "\n  ".join(OPENAI_STEMMEN))
        return
    stemmen = json.loads(roep(dienst, "/v1/voices")).get("voices", [])
    eigen = [s for s in stemmen if s.get("category") in ("cloned", "professional", "generated")]
    for kop, groep in (("Eigen stemmen", eigen), ("Overige stemmen", [s for s in stemmen if s not in eigen])):
        if groep:
            print(f"{kop}:")
            for s in groep:
                taal = (s.get("labels") or {}).get("language", "")
                print(f"  {s['voice_id']}  {s['name']}  ({s.get('category', '?')}{', ' + taal if taal else ''})")
    if not eigen:
        print("\nGeen eigen stem gevonden. Een stem klonen doe je op elevenlabs.io (Voices → Add voice); "
              "dat mag alleen met je eigen stem of met toestemming van de eigenaar.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    dienst = argparse.ArgumentParser(add_help=False)
    dienst.add_argument("--dienst", choices=list(DIENSTEN), help="stemdienst; standaard die waar een sleutel van is")
    sub.add_parser("sleutel", parents=[dienst], help="vraag om de sleutel en bewaar hem").set_defaults(f=cmd_sleutel)
    sub.add_parser("stemmen", parents=[dienst], help="de stemmen in het account").set_defaults(f=cmd_stemmen)
    p = sub.add_parser("bedje", help="laat een muziekbedje maken en bewaar het")
    p.add_argument("--sfeer", help="omschrijving van de muziek (Engels werkt het best)")
    p.add_argument("--seconden", type=float, default=90)
    p.add_argument("-o", "--uit", help="waar het bedje komt; standaard in de configuratiemap")
    p.set_defaults(f=cmd_bedje)
    p = sub.add_parser("controleer", help="zoek alle fragmenten op zonder geluid te maken")
    p.add_argument("draaiboek")
    p.set_defaults(f=cmd_controleer)
    p = sub.add_parser("maak", parents=[dienst], help="monteer de podcast")
    p.add_argument("--terugval", choices=list(DIENSTEN), help="stemdienst voor als de eerste geen tegoed of sleutel heeft")
    p.add_argument("draaiboek")
    p.add_argument("-o", "--uit", required=True, help="het mp3-bestand")
    p.add_argument("--stem", help="voice_id van ElevenLabs, of de naam van een OpenAI-stem")
    p.add_argument("--tempo", type=float, help=f"snelheid van de stem; standaard {TEMPO}")
    p.add_argument("--bedje", help="eigen muziekbestand onder de stem")
    p.add_argument("--zonder-bedje", action="store_true", help="geen muziek onder de stem")
    p.add_argument("--proef", action="store_true", help=argparse.SUPPRESS)  # computerstem, alleen om de montage te testen
    p.set_defaults(f=cmd_maak)
    args = ap.parse_args()
    args.f(args)


if __name__ == "__main__":
    main()
