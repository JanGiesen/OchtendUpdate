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
| API-sleutels (Azure, ElevenLabs) | **alleen** op Jan's Mac: `/Users/jangiesen/Vibecoding/GisterenGehoord/` |
| Werkmap op de Mac (sleutels, uitzendingen-cache, dagmappen) | `/Users/jangiesen/Vibecoding/GisterenGehoord/` (in device_bash: `$HOME/mnt/GisterenGehoord`) |

**Nooit sleutels in deze repo zetten** (de repo is publiek). Lees de sleutelbestanden ook niet uit.

## Vaste keuzes van Jan

- Naam: **OchtendUpdate**. Afleveringtitel: `OchtendUpdate: <weekdag> <d> <maand>` (bijv. "OchtendUpdate: vrijdag 11 december").
- De eerste stemtekst begint altijd met **"Goedemorgen Jan! Dit is de OchtendUpdate, over <weekdag> <dag> <maand>."** gevolgd door een voorproefje.
- Inhoud: de belangrijkste momenten; extra aandacht voor **tv en media, tech en AI**; **geen sport** (een moment dat iedereen gezien heeft mag wel).
- Stem: **Azure, `nl-NL-MaartenNeural`**, regio `swedencentral` (gratis F0, 500k tekens/maand; een aflevering ≈ 1.700). Alleen standaard neurale stemmen vallen onder F0, niet de MAI-/HD-stemmen.
- ElevenLabs (gratis plan) werkt niet voor de podcast: bibliotheekstemmen en muziek mogen daar niet via de API.

## Dagelijkse run

1. **Ophalen.** Clone main (`--depth 1`) en de tak gh-pages naar een aparte map (`git clone --depth 1 -b gh-pages <url> ../site`).
2. **Mac bijwerken** (alleen als het verschilt): `skill/scripts/*.py` en `tools/haal_uitzendingen.py` → Mac `skill/scripts/`; `config/voorkeuren.json` en `config/bedje.mp3` → Mac-werkmap (root). Via `/mnt/user-data/outputs` + `device_commit_files`.
3. **Briefing** volgens `skill/SKILL.md` (stappen 1–4): `python3 -I skill/scripts/gisteren.py gisteren` (kan in de cloud). Op maandag is "gisteren" zondag. Lees elke uitzending helemaal, logboek per uitzending, `wrijving` als vangnet. Schrijf `briefing.md`.
4. **Draaiboek** volgens SKILL.md ("De podcast"), met de vaste opening hierboven. Elke stemtekst vóór een fragment noemt het programma zoals het script het herkent: "Renze", "Nieuwsuur", "Sven op één" (Café Kockelmann valt onder Sven op 1), "Eva", "Pauw en De Wit", "Buitenhof", "WNL op Zondag". Controleer van/tot letterlijk tegen het transcript.
5. **Op de Mac** (`device_bash`, altijd `TALKSHOW_MAP=$HOME/mnt/GisterenGehoord`), in de dagmap `$HOME/mnt/GisterenGehoord/JJJJ-MM-DD/`:
   - `python3 -I ../skill/scripts/haal_uitzendingen.py draaiboek.json` — herhalen tot `KLAAR` (Nieuwsuur is een mp4 van ~270 MB).
   - `python3 -I ../skill/scripts/maak_podcast.py controleer draaiboek.json` — tot er geen `LET OP` meer staat.
   - `timeout 170 python3 -I ../skill/scripts/maak_podcast.py maak draaiboek.json -o podcast.mp3` — bij een timeout gewoon opnieuw: ingesproken teksten en uitzendingen worden hergebruikt.
   - Let op: een device_bash-stap duurt max ~3 min en achtergrondprocessen overleven de stap niet. Verwijderen (`rm`) mag niet in de Mac-map.
6. **Publiceren.** Stage `podcast.mp3`, dan vanuit main:
   `python3 tools/bouw_feed.py --site ../site --datum <dag> --mp3 <pad> --titel "OchtendUpdate: ..." --notities archief/<dag>/briefing.md && tools/publiceer.sh ../site`
7. **Archiveren.** `briefing.md`, `draaiboek.json`, `podcast-bronnen.md` naar `archief/<dag>/`, commit en push naar main.
8. **Melden** aan Jan: één regel per moment uit "Dit moet je gezien hebben", plus de lengte, en eventuele `LET OP`-meldingen over RENZE-fragmenten (wisselende reclame).

## Aanpassingen aan de skill t.o.v. het origineel

- `maak_podcast.py`: stemdienst **azure** erbij (`--dienst azure`, sleutel via `sleutel --dienst azure`, regio uit `azure_regio` in de voorkeuren of `AZURE_SPEECH_REGION`).
- `maak_podcast.py`: opgehaalde uitzendingen worden 3 dagen bewaard in `$TALKSHOW_MAP/uitzendingen/`.
- `tools/haal_uitzendingen.py`: haalt uitzendingen in stukken op (hervat, behalve bij uitgevers met wisselende reclame).
