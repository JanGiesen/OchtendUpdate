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
- De eerste stemtekst begint altijd met **"Goedemorgen Jan! Dit is je OchtendUpdate van <weekdag> <dag> <maand>. {weer}"** gevolgd door een voorproefje (twee à drie korte teasers). De datum is de dag waarop Jan luistert (vandaag), níet de dag van de uitzendingen. Voorbeeld: "Goedemorgen Jan! Dit is je OchtendUpdate van maandag veertien december. {weer} De hoofdredacteur van de Volkskrant schuift aan nu Defensie zijn krant voor de rechter sleept, Groningen blijkt toch nog in beeld voor een kerncentrale, en Trump krijgt de telefoon niet op de luidspreker."
- **Losse begroeting en afsluiting op bijzondere dagen**: op feestdagen en verjaardagen mag de opening en het slot wat losser. Opening: direct achter "Goedemorgen Jan!" een korte wens, bijvoorbeeld "Fijne kerst!", "Gelukkig nieuwjaar!" of "Gefeliciteerd met je verjaardag!" (de rest van de openingszin blijft zoals hij is). Slot: de vaste slotzin blijft, met er vlak voor een korte wens ("Fijne feestdagen!", "Een mooi begin van het nieuwe jaar!", "Geniet van je verjaardag!"). Eén wens per kant, luchtig en kort, geen opsomming. Bijzondere dagen: eerste en tweede kerstdag, oudejaarsdag, nieuwjaarsdag, Pasen, Koningsdag, en verjaardagen. **Verjaardagen**: de lijst staat bewust NIET in deze publieke repo maar in het projectgeheugen, document `/channel_private/verjaardagen.md` (memory_read). Is er iemand vandaag jarig (dag van luisteren), noem dat kort in opening of slot, met alleen de voornaam (nooit de achternaam) en zonder leeftijd; ook de eigen mijlpalen van Jan en Salina uit dat document (match, eerste date, trouwdag, enz.) mag je kort noemen; Jan en Salina persoonlijk feliciteren (hun data staan in dat document). Noem nooit sterfdagen of trouwdagen van anderen en zet nooit namen of datums van die lijst in de repo, een commit of een bestand. Op gewone dagen blijft alles letterlijk zoals hierboven. Laat de NOS-Wekdienst-regel en het weer zoals ze waren.
- **Leader**: direct na de opening komt `{"geluid": "leader"}` (het bestand `config/leader.mp3`), daarna het eerste onderwerp. Bestaat `config/leader.mp3` nog niet, laat dit deel dan weg.
- **Slotzin**, altijd letterlijk: **"Zo! Nu ben je helemaal bijgepraat en kan je geïnformeerd aan je dag gaan beginnen. Tot morgen!"** (geen uitgesproken bronnenlijst aan het eind: `"aftiteling": false` in de voorkeuren; de bronnen staan wel als hoofdstukken in het bestand en in `podcast-bronnen.md`). `{weer}` letterlijk zo laten staan: de Action vult daar het weer in Huissen van die dag in (temperatuur en of het gaat regenen, via Open-Meteo, `tools/weer.py`).
- Programma's: de zes talkshows, Nieuwsuur, **Bureau Buitenland** en **Boekestijn en De Wijk** (zie `programmas` in de voorkeuren; geef ze mee met `--programmas`). Met het Oog op Morgen zit niet in de bron en doet niet mee.
- **Taal**: Jan verstaat alleen **Nederlands, Engels en een beetje Duits**. Neem geen fragmenten op in een andere taal (Oekraïens, Russisch, Arabisch, Frans, …), en ook geen fragmenten waarin een tolk of vertaalde voice-over over een andere taal heen praat: het origineel is dan vaak goed te horen (zo kwam er eens Poetin via zijn tolk door). Het transcript laat dan vaak alleen de vertaling zien, dus let op wie er spreekt. Duits alleen kort en goed verstaanbaar. `controleer` geeft `LET OP` bij een andere taal en een `OPMERKING` bij Engels: check dan of de spreker zelf Engels spreekt; een opmerking hoeft niet weg als dat zo is.
- Inhoud: de belangrijkste momenten; extra aandacht voor **tv en media, tech en AI**; **geen sport** (een moment dat iedereen gezien heeft mag wel).
- Stem: **ElevenLabs** (voice-id in `stemmen.elevenlabs` in de voorkeuren, een zelf ontworpen Nederlandse stem "OchtendUpdate" (rustige mannenstem), die past in de 3 gratis stemslots; secret `ELEVENLABS_API_KEY`) met **automatische terugval op Azure** (`nl-NL-MaartenNeural`, regio `swedencentral`, gratis F0, 500k tekens/maand; een aflevering ≈ 1.700 tekens). Vóór de montage kijkt `maak_podcast.py` hoeveel ElevenLabs-tegoed er is; te weinig of geen sleutel: de hele aflevering gaat met Azure (zo wisselt de stem niet halverwege). Valt ElevenLabs tóch weg tijdens het inspreken, dan gaat de rest met Azure en staat er een `LET OP` in de log. Alleen standaard neurale Azure-stemmen vallen onder F0, niet de MAI-/HD-stemmen.
- Let op ElevenLabs: Jan heeft het **gratis plan** (10.000 credits per maand, 1 credit per teken ≈ 3 tot 5 afleveringen per maand; de rest van de maand gaat automatisch met Azure). Bibliotheekstemmen via de API vragen een betaald abonnement, daarom is er een eigen ontworpen stem. Jan wil alleen gratis oplossingen: sluit geen betaald plan af. Muziek via de API mag op het gratis plan ook niet.
- Lengte: richtlengte 10–12 minuten; **mag tot 20** als er sterke onderwerpen zijn. Sterke onderwerpen krijgen ruimte (meer en langere fragmenten, tot 120 seconden per fragment, niet meer praatjes); kleine momenten blijven kort.

## Opbouw van een aflevering

1. Opening: "Goedemorgen Jan! Dit is je OchtendUpdate van <weekdag> <dag> <maand van vandaag>. {weer}" + voorproefje.
1b. Leader: `{"geluid": "leader"}`.
2. Jan's onderwerpen, grootste eerst, elk met 2–3 fragmenten van verschillende programma's tegenover elkaar.
3. Overige momenten, kort ingeleid, het lichtste/leukste het laatst.
4. **Vandaag**: het blok "Wat kun je vandaag verwachten?" uit de **NOS Wekdienst van vandaag** (nos.nl, kop "Wekdienst <d>/<m>: …", verschijnt rond 6 uur). Haal het op met WebFetch, vat elk punt samen **in eigen woorden** (niet letterlijk overnemen), laat sport weg, en zet het als één of twee stemteksten aan het eind: "En dan vandaag. …". Geen fragmenten in dit blok. Staat de Wekdienst er nog niet, laat het blok dan weg en meld dat.
5. De vaste slotzin (zie Vaste keuzes; op bijzondere dagen met een korte wens ervoor). Noem de NOS níet als bron in de stemtekst (Jan wil geen bronvermelding horen).

## Dagelijkse run (in de cloud; Mac hoeft niet aan)

De podcast wordt gemonteerd door de GitHub Action `.github/workflows/maak-aflevering.yml`. Die start vanzelf
zodra er een nieuw `archief/<dag>/draaiboek.json` op main staat, spreekt in met Azure (secret
`AZURE_SPEECH_KEY`), monteert, zet de aflevering op gh-pages en bewaart `podcast-bronnen.md` in het archief.
`<dag>` is altijd de dag van de uitzendingen (gisteren), JJJJ-MM-DD. Een `draaiboek-concept.json` start de Action niet.

### Deel 0 — vroege dienst (± 2:30): alleen op dagen dat Jan vroeg moet werken

Jan rijdt bij een vroege dienst al om 4:15 weg; dan moet de aflevering vóór die tijd klaarstaan.

1. Kijk of Jan vandaag een vroege dienst heeft: `ROOSTER_ICS=<adres uit de geplande taak> python3 tools/vroege_dienst.py`
   (een dienst die vóór 7:00 begint; afwezig/weekenddag/vakantie tellen niet). Het adres van de roosterfeed is
   privé en staat alleen in de prompt van de geplande taak: **nooit in de repo, een commit of een bestand zetten.**
2. Print het `NEE`: stop meteen, doe niets en meld niets.
3. Print het `JA`: doe deel 1 en deel 2 in één keer, met deze verschillen: **geen Wekdienst-blok** (sla stap 3 van
   deel 2 over), wel de vaste slotzin, en schrijf in `archief/<dag>/status.md` "Vroege dienst: aflevering om ±2:30
   gemaakt". Late uitzendingen die nog niet zijn uitgeschreven, ontbreken dan; noem ze in de melding. Push
   `draaiboek.json` zo snel mogelijk; de Action heeft ±3 minuten nodig.
4. Meld Jan (pushmelding) dat de aflevering klaarstaat voor in de auto, met één regel per moment.

### Deel 1 — vroeg (± 5 uur): briefing en concept-draaiboek

0. Staat `archief/<dag>/draaiboek.json` er al (vroege dienst, deel 0 heeft het al gedaan): stop meteen, niets melden.

1. **Ophalen.** Zorg dat de repo JanGiesen/OchtendUpdate in de sessie zit (add_repo, push) en clone main.
2. **Briefing** volgens `skill/SKILL.md` (stappen 1–4), met `config/voorkeuren.json` als voorkeuren:
   `python3 -I skill/scripts/gisteren.py gisteren --programmas <de slugs uit config/voorkeuren.json, met komma's>`.
   Op maandag is "gisteren" zondag. Lees elke uitzending helemaal, logboek per uitzending, `wrijving` als vangnet.
   Is er gisteren niets uitgezonden, stop dan (geen aflevering) en schrijf dat in `archief/<dag>/status.md`.
   Ontbreekt een programma dat je wel verwacht (late uitzendingen worden soms pas later uitgeschreven), noteer dat
   in `archief/<dag>/status.md` onder "Ontbrak om 5 uur: <slugs>".
3. **Concept-draaiboek** volgens SKILL.md ("De podcast") en de opbouw hierboven, **zonder** het vandaag-blok:
   eindig met de momenten; zet geen slotzin. Elke stemtekst vóór een fragment noemt het programma zoals het
   script het herkent, behalve als het vorige fragment uit hetzelfde programma kwam (dan hoeft het niet; liever
   iets als "Zelfde tafel." of meteen de spreker): "Renze", "Nieuwsuur", "Sven op één" (Café Kockelmann valt onder Sven op 1), "Eva",
   "Pauw en De Wit", "Buitenhof", "WNL op Zondag", "Bureau Buitenland", "Boekestijn en De Wijk".
4. **Controleren** (kost niets):
   `TALKSHOW_MAP=config python3 -I skill/scripts/maak_podcast.py controleer archief/<dag>/draaiboek-concept.json`
   tot er geen `LET OP` en geen fout meer staat.
5. **Pushen**: `archief/<dag>/briefing.md`, `archief/<dag>/draaiboek-concept.json` (en eventueel `status.md`)
   naar main. Geen pushmelding.

### Deel 2 — rond 7 uur: Wekdienst erbij en afmaken

0. Staat `archief/<dag>/draaiboek.json` er al (vroege dienst, deel 0 heeft het al gedaan): stop meteen, niets melden.

1. **Ophalen** zoals in deel 1. Zoek `archief/<dag>/draaiboek-concept.json`. Ontbreekt het (deel 1 mislukt), doe
   dan eerst deel 1 helemaal en ga daarna verder.
2. **Nagekomen uitzendingen.** Staat er in `status.md` "Ontbrak om 5 uur", draai `gisteren.py gisteren` opnieuw.
   Is een ontbrekend programma er nu wel, lees alleen dat (helemaal, met `wrijving`), vul de briefing aan en zet
   de beste momenten op een passende plek in het draaiboek.
3. **Wekdienst.** Haal de NOS Wekdienst van vandaag op (WebFetch/WebSearch, kop "Wekdienst <d>/<m>: …", nos.nl)
   en vat het blok "Wat kun je vandaag verwachten?" samen **in eigen woorden**, zonder sport, als één of twee
   stemteksten aan het eind: "En dan vandaag. …", zonder de NOS als bron te noemen. Staat de Wekdienst er nog niet, laat het
   blok weg en meld dat. Zet het blok ook onderaan de briefing onder "## Vandaag".
4. **Afmaken**: de vaste slotzin, titel `<Weekdag> <d> <Maand> (#<n>)` (zie Vaste keuzes), opslaan als
   `archief/<dag>/draaiboek.json`, `controleer` draaien tot schoon, briefing en draaiboek committen en pushen.
   De Action maakt de aflevering (±5–10 min).
5. **Melden** aan Jan (pushmelding): één regel per moment uit "Dit moet je gezien hebben", en dat de
   aflevering zo in Overcast staat.

Opnieuw maken van een dag: Actions → "Maak aflevering" → Run workflow → datum.
Monteert de Action niet (bijv. Azure weigert), dan kan het ook op Jan's Mac: zie "Noodroute".

## Noodroute: monteren op de Mac

Alleen als de Action niet werkt. Jan mocht de werkmap op zijn Mac weggooien; bestaat hij niet meer, vraag dan toegang tot een nieuwe map, zet daar `skill/`, `config/voorkeuren.json` en `config/bedje.mp3` neer en laat Jan in zijn eigen Terminal `TALKSHOW_MAP=<map> python3 <map>/skill/scripts/maak_podcast.py sleutel --dienst azure` draaien (Key 1 uit de Azure-portal, resource Gehoord-gisteren). Op de Mac stond een kopie van skill en sleutels in
`/Users/jangiesen/Vibecoding/GisterenGehoord/` (in device_bash: `$HOME/mnt/GisterenGehoord`). Werk eerst
`skill/scripts/*.py`, `tools/haal_uitzendingen.py`, `config/voorkeuren.json` en `config/bedje.mp3` daar bij.
Dan, in de dagmap, met `TALKSHOW_MAP=$HOME/mnt/GisterenGehoord`: `haal_uitzendingen.py draaiboek.json` (herhalen
tot KLAAR), `maak_podcast.py controleer`, `timeout 170 maak_podcast.py maak draaiboek.json -o podcast.mp3`
(bij timeout opnieuw). Een device_bash-stap duurt max ~3 min, achtergrondprocessen overleven de stap niet en
`rm` mag niet in die map. Daarna `tools/bouw_feed.py --site <gh-pages-checkout> ...` en `tools/publiceer.sh`.

## Update van Jeroen overnemen

`skill/` is een kopie van https://github.com/jeroenwollaars/gisteren-gehoord, op de versie in
`config/upstream.json`. De Action "Check update Gisteren gehoord" kijkt elke maandag of er een nieuwe versie is en
maakt dan een issue. Overnemen (alleen als Jan erom vraagt):

1. Clone Jeroens repo en bekijk `git diff <commit uit upstream.json>..HEAD`.
2. Neem de wijzigingen over in `skill/`. `SKILL.md`, `README.md`, `LICENSE`, `references/` en `scripts/gisteren.py`
   zijn bij ons ongewijzigd en kunnen zo mee. In `scripts/maak_podcast.py` zitten onze aanpassingen (zie hieronder):
   voeg zijn wijzigingen samen en houd die van ons heel. Raakt een wijziging `controleer`/`maak` of de voorkeuren,
   test dan met `controleer` op een bestaand draaiboek in `archief/`.
3. Zet de nieuwe commit en datum in `config/upstream.json`, commit, push, en sluit het issue met een korte uitleg.

## Aanpassingen aan de skill t.o.v. het origineel

- `maak_podcast.py`: `MAX_FRAGMENT_S` is 120 (origineel 75), zodat sterke fragmenten langer mogen.

- `maak_podcast.py`: stemdienst met terugval (`dienst`, `dienst_terugval`, `stemmen` in de voorkeuren, of `--terugval`); `kies_stemdienst` controleert het ElevenLabs-tegoed vooraf.
- `maak_podcast.py`: stemdienst **azure** erbij (`--dienst azure`, sleutel via `sleutel --dienst azure`, regio uit `azure_regio` in de voorkeuren of `AZURE_SPEECH_REGION`).
- `maak_podcast.py`: opgehaalde uitzendingen worden 3 dagen bewaard in `$TALKSHOW_MAP/uitzendingen/`.
- `tools/haal_uitzendingen.py`: haalt uitzendingen in stukken op (hervat, behalve bij uitgevers met wisselende reclame).
- `.github/workflows/maak-aflevering.yml`: monteert en publiceert in GitHub Actions.
- `tools/weer.py`: vult `{weer}` in het draaiboek met het weer in Huissen (Open-Meteo); mislukt het, dan valt de zin weg.
- `.github/workflows/check-update.yml`: wekelijkse check op een nieuwe versie van Jeroens skill (maakt een issue).
- `maak_podcast.py`: draaiboekdeel `{"geluid": "leader"}` speelt `$TALKSHOW_MAP/leader.mp3` af; een tweede fragment uit hetzelfde programma hoeft het programma niet te noemen; de bronzin komt vóór een slotzin tot 200 tekens. Met `"aftiteling": false` in de voorkeuren (zo staat het nu) wordt de bronzin helemaal niet uitgesproken.
- `.github/workflows/maak-leader.yml`: laat ElevenLabs leader-varianten maken (secret `ELEVENLABS_API_KEY`) in `config/leader-kandidaten/`.
- `tools/vroege_dienst.py`: kijkt in Jan's roosterfeed (iCal, adres via `ROOSTER_ICS`) of er vandaag een dienst vóór 7:00 begint.
- `maak_podcast.py`: is een fragment bij een uitgever met wisselende reclame (Boekestijn en De Wijk, RENZE) niet terug te vinden, dan haalt hij het geluid tot twee keer opnieuw op en meet hij opnieuw; lukt het dan nog niet en is er geen ander fragment uit die uitzending om de verschuiving van te lenen, dan slaat hij het fragment (en de inleiding direct ervoor) over in plaats van op de oude tijd te knippen (dat gaf reclame of een verkeerd stuk in de podcast).
- `tools/bouw_feed.py`: cover-adres krijgt een versie (`?v=`), zodat podcast-apps een nieuwe cover ophalen.
