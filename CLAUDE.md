# OchtendUpdate — werkinstructie

Jan's persoonlijke ochtendpodcast: elke ochtend de belangrijkste momenten uit de talkshows en Nieuwsuur van
gisteren, als briefing én als podcast van ~10 minuten in Overcast. Gebouwd op de skill "Gisteren gehoord" van
Jeroen Wollaars (MIT, zie `skill/LICENSE`), met eigen aanpassingen.

Communiceer met Jan in het Nederlands, kort en informeel.

## Waar staat wat

| Wat | Waar |
|---|---|
| Skill (met aanpassingen) | `skill/` in deze repo (main) |
| Voorkeuren, bedje | `config/voorkeuren.json`, `config/bedje.mp3` |
| Feed-scripts, cover | `tools/` |
| Briefings, draaiboeken, bronnen | `archief/JJJJ-MM-DD/` |
| Online feed (alleen laatste 7 mp3's) | tak `gh-pages` → https://jangiesen.github.io/OchtendUpdate/feed.xml |
| Azure-sleutel | GitHub-secret `AZURE_SPEECH_KEY` (voor de Action) en op Jan's Mac |
| Werkmap op de Mac (noodroute; sleutels, uitzendingen-cache) | `/Users/jangiesen/Vibecoding/GisterenGehoord/` (in device_bash: `$HOME/mnt/GisterenGehoord`) |

**Nooit sleutels in deze repo zetten** (de repo is publiek). Lees de sleutelbestanden ook niet uit.

## Vaste keuzes van Jan

- Naam van de podcast: **OchtendUpdate**. Titel van een aflevering (het veld `titel` in het draaiboek): **`<Weekdag> <d> <Maand> (#<n>)`**, met hoofdletters, waarbij de datum de dag is waarop Jan luistert, dus de dag ná de uitzendingen (de dag waarop de aflevering verschijnt). Voorbeeld: de aflevering over de uitzendingen van zondag 13 december heet "Maandag 14 December (#1)". `<n>` = het aantal bestaande mappen in `archief/` met een `draaiboek.json` vóór deze (de proef is #0, de eerste echte aflevering, maandag 14 december, is #1). De mapnaam in `archief/` blijft de dag van de uitzendingen.
- De eerste stemtekst begint altijd met **"Goedemorgen Jan! Dit is de OchtendUpdate, over <weekdag> <dag> <maand>."** gevolgd door een voorproefje.
- Programma's: de zes talkshows, Nieuwsuur, **Bureau Buitenland** en **Boekestijn en De Wijk** (zie `programmas` in de voorkeuren; geef ze mee met `--programmas`). Met het Oog op Morgen zit niet in de bron en doet niet mee.
- Inhoud: de belangrijkste momenten; extra aandacht voor **tv en media, tech en AI**; **geen sport** (een moment dat iedereen gezien heeft mag wel).
- Lengte: richtlengte 10–12 minuten; **mag tot 15** als er genoeg sterke fragmenten zijn (meer fragmenten, niet meer praatjes).

## Opbouw van een aflevering

1. Opening: "Goedemorgen Jan! Dit is de OchtendUpdate, over <weekdag> <dag> <maand>." + voorproefje van het sterkste moment.
2. Jan's onderwerpen, grootste eerst, elk met 2–3 fragmenten van verschillende programma's tegenover elkaar.
3. Overige momenten, kort ingeleid, het lichtste/leukste het laatst.
4. **Vandaag**: het blok "Wat kun je vandaag verwachten?" uit de **NOS Wekdienst van vandaag** (nos.nl, kop "Wekdienst <d>/<m>: …", verschijnt rond 6 uur). Haal het op met WebFetch, vat elk punt samen **in eigen woorden** (niet letterlijk overnemen), laat sport weg, en zet het als één of twee stemteksten aan het eind: "En dan vandaag. …". Geen fragmenten in dit blok. Staat de Wekdienst er nog niet, laat het blok dan weg en meld dat.
5. Eén slotzin (de bronzin zet het script er zelf vóór). Noem de NOS als bron van het vandaag-blok in de slotzin of in dat blok.
- Stem: **Azure, `nl-NL-MaartenNeural`**, regio `swedencentral` (gratis F0, 500k tekens/maand; een aflevering ≈ 1.700). Alleen standaard neurale stemmen vallen onder F0, niet de MAI-/HD-stemmen.
- ElevenLabs (gratis plan) werkt niet voor de podcast: bibliotheekstemmen en muziek mogen daar niet via de API.

## Dagelijkse run (in de cloud, Mac hoeft niet aan)

De podcast wordt gemonteerd door de GitHub Action `.github/workflows/maak-aflevering.yml`. Die start vanzelf
zodra er een nieuw `archief/<dag>/draaiboek.json` op main staat, spreekt in met Azure (secret
`AZURE_SPEECH_KEY`), monteert, zet de aflevering op gh-pages en bewaart `podcast-bronnen.md` in het archief.
De dagelijkse taak hoeft dus alleen de briefing en het draaiboek te maken:

1. **Ophalen.** Zorg dat de repo JanGiesen/OchtendUpdate in de sessie zit (add_repo, push) en clone main.
2. **Briefing** volgens `skill/SKILL.md` (stappen 1–4), met `config/voorkeuren.json` als voorkeuren:
   `python3 -I skill/scripts/gisteren.py gisteren --programmas <de slugs uit config/voorkeuren.json, met komma's>` (zonder die optie doen Bureau Buitenland en Boekestijn en De Wijk niet mee). Op maandag is "gisteren" zondag. Lees elke uitzending
   helemaal, logboek per uitzending, `wrijving` als vangnet. Is er gisteren niets uitgezonden, stop dan en meld dat.
3. **Draaiboek** volgens SKILL.md ("De podcast") en de opbouw hierboven, inclusief het vandaag-blok uit de Wekdienst. Elke stemtekst vóór een
   fragment noemt het programma zoals het script het herkent: "Renze", "Nieuwsuur", "Sven op één" (Café
   Kockelmann valt onder Sven op 1), "Eva", "Pauw en De Wit", "Buitenhof", "WNL op Zondag", "Bureau Buitenland",
   "Boekestijn en De Wijk".
4. **Controleren** (kost niets, kan in de cloud):
   `TALKSHOW_MAP=config python3 -I skill/scripts/maak_podcast.py controleer archief/<dag>/draaiboek.json`
   tot er geen `LET OP` en geen fout meer staat.
5. **Pushen.** Commit `archief/<dag>/briefing.md` en `archief/<dag>/draaiboek.json` naar main en push. De Action
   doet de rest (±5–10 min). `<dag>` is de dag waar de aflevering over gaat (JJJJ-MM-DD).
6. **Melden** aan Jan (pushmelding): één regel per moment uit "Dit moet je gezien hebben", en dat de
   aflevering zo in Overcast staat.

Opnieuw maken van een dag: Actions → "Maak aflevering" → Run workflow → datum.
Monteert de Action niet (bijv. Azure weigert), dan kan het ook op Jan's Mac: zie "Noodroute".

## Noodroute: monteren op de Mac

Alleen als de Action niet werkt. Op de Mac staat een kopie van skill en sleutels in
`/Users/jangiesen/Vibecoding/GisterenGehoord/` (in device_bash: `$HOME/mnt/GisterenGehoord`). Werk eerst
`skill/scripts/*.py`, `tools/haal_uitzendingen.py`, `config/voorkeuren.json` en `config/bedje.mp3` daar bij.
Dan, in de dagmap, met `TALKSHOW_MAP=$HOME/mnt/GisterenGehoord`: `haal_uitzendingen.py draaiboek.json` (herhalen
tot KLAAR), `maak_podcast.py controleer`, `timeout 170 maak_podcast.py maak draaiboek.json -o podcast.mp3`
(bij timeout opnieuw). Een device_bash-stap duurt max ~3 min, achtergrondprocessen overleven de stap niet en
`rm` mag niet in die map. Daarna `tools/bouw_feed.py --site <gh-pages-checkout> ...` en `tools/publiceer.sh`.

## Aanpassingen aan de skill t.o.v. het origineel

- `maak_podcast.py`: stemdienst **azure** erbij (`--dienst azure`, sleutel via `sleutel --dienst azure`, regio uit `azure_regio` in de voorkeuren of `AZURE_SPEECH_REGION`).
- `maak_podcast.py`: opgehaalde uitzendingen worden 3 dagen bewaard in `$TALKSHOW_MAP/uitzendingen/`.
- `tools/haal_uitzendingen.py`: haalt uitzendingen in stukken op (hervat, behalve bij uitgevers met wisselende reclame).
- `.github/workflows/maak-aflevering.yml`: monteert en publiceert in GitHub Actions.
