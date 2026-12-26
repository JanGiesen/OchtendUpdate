---
name: gisteren-gehoord
description: Maakt een persoonlijke ochtendbriefing van wat er gisteren op de Nederlandse tv en radio is gezegd, in de talkshows (Eva, RENZE, Pauw & De Wit, Sven op 1, Buitenhof, WNL op Zondag) en in Nieuwsuur, gekozen op de onderwerpen die de gebruiker wil volgen, plus de scherpe, grappige of pijnlijke momenten waar iedereen het bij het koffiezetapparaat over heeft. Kan er een podcast van een minuut of tien van monteren met die momenten als geluidsfragment, aan elkaar gepraat door de eigen ElevenLabs-stem van de gebruiker. Gebruik deze skill bij elke vraag als "wat was er gisteren op tv", "wat heb ik gemist bij de talkshows", "maak mijn ochtendbriefing", "wat zeiden ze bij Eva / Pauw & De Wit / RENZE / Nieuwsuur over …", "wie zat er gisteren aan tafel", "wat was het moment van gisteravond", "maak een podcast / audio-samenvatting van gisteren", of als iemand zijn onderwerpen, programma's of stem wil instellen of dit elke ochtend wil krijgen, ook als het woord briefing niet valt.
compatibility: Python 3.9+ en internettoegang (bubbel.jeroenwollaars.nl). Voor de podcast ook ffmpeg en een sleutel van ElevenLabs (eigen stem) of OpenAI.
---

# Gisteren gehoord

Twee dingen, in deze volgorde: een geschreven briefing van wat er gisteren in de talkshows en in
Nieuwsuur gezegd is, en als de gebruiker dat wil een podcast van een minuut of tien met de hoogtepunten.

De briefing heeft twee lagen, en beide horen erin:

- **de onderwerpen** die de gebruiker volgt: wat is erover gezegd, aan welke tafel, door wie;
- **de momenten**: wat je gezien moet hebben, ongeacht het onderwerp. Zie "Koffiezetapparaat-momenten".

De bron is een openbaar archief van automatisch uitgeschreven uitzendingen. Twee scripts doen het
vaste werk; draai ze vanuit de map van deze skill:

```bash
python3 scripts/gisteren.py gisteren              # welke uitzendingen, met gasten en onderwerpen
python3 scripts/gisteren.py transcript 25656      # één uitzending, met tijden en sprekers
python3 scripts/gisteren.py zoek "Keijzer partij" # waar viel een onderwerp gisteren
python3 scripts/gisteren.py wrijving 25656        # waar schuurt het: vangnet naast het lezen
python3 scripts/maak_podcast.py maak draaiboek.json -o podcast.mp3
```

Alle opdrachten kennen `--help`. `--datum JJJJ-MM-DD` kiest een andere dag, `--programmas a,b` andere
programma's (`gisteren.py programmas` toont wat er is; ook podcasts en partijkanalen).

## Voorkeuren

Ze staan in `~/.config/gisteren-gehoord/voorkeuren.json`. Lees dat bestand eerst. Bestaat het, werk er
dan mee zonder opnieuw te vragen. Bestaat het niet, dan is dit de eerste keer: zie stap 2.

```json
{
  "onderwerpen": ["politiek Den Haag", "economie en ASML", "rechtszaken"],
  "liever_niet": ["sport", "showbizz"],
  "programmas": ["eva", "renze", "pauw-de-wit", "nieuwsuur"],
  "podcast": "vragen",
  "dienst": "elevenlabs",
  "stem": "voice_id",
  "stem_naam": "Mijn stem",
  "tempo": 1.12,
  "bedje": "/eigen/muziek.mp3",
  "minuten": 10
}
```

Alles is optioneel. `podcast` is `altijd`, `vragen` of `nooit`. `tempo` is de snelheid van de stem
(1 is zoals de dienst hem aflevert; 1.12 is de standaard, vlot zonder gejaagd te worden). `bedje` is
alleen nodig voor eigen muziek of om het uit te zetten (`"geen"`). Zonder `programmas` doen de zes
talkshows en Nieuwsuur mee. `liever_niet` geldt voor de onderwerpen, niet voor de momenten: een
moment dat iedereen gezien heeft, wil ook de sporthater weten. Zegt de gebruiker iets blijvends
("voortaan geen sport", "doe ook De Dag"), werk het bestand dan bij en zeg dat in één zin.

## De briefing

**1. Kijk wat er was.** `gisteren.py gisteren`. Geeft per uitzending titel, gasten en een
beschrijving. Is er niets (weekend, vakantie, of het uitschrijven loopt achter), zeg dat en bied de
laatste dag aan waarop wel iets was. Ontbreekt één programma dat je verwacht, noem dat in de briefing.
Op maandagochtend is "gisteren" zondag: dan zijn het Buitenhof, WNL op Zondag en Nieuwsuur.

**2. Laat de gebruiker op onderwerp kiezen.** Maak uit de titels en beschrijvingen een lijst van de
onderwerpen van gisteren, samengevoegd over de programma's heen: "Nieuwe partij van Mona Keijzer (Eva,
RENZE, Pauw & De Wit)", "ASML en de Amerikaanse exportwet (Pauw & De Wit, Sven op 1)". Dat een
onderwerp aan meer tafels lag is zelf nieuws; zet die bovenaan.

- Geen voorkeuren: leg de lijst voor en laat kiezen (met een vraag-tool als die er is, meer keuzes
  tegelijk, plus "alles"). Vraag daarna of dit vaste interesses zijn en bewaar ze dan als brede
  onderwerpen ("politiek Den Haag", niet "Mona Keijzer"), zodat ze morgen ook nog iets betekenen.
- Wel voorkeuren: kies zelf wat erbij past en ga door.
- Noemt de gebruiker in zijn vraag zelf een onderwerp, dan gaat dat voor.

**3. Lees alles, en leg een logboek aan.** De briefing staat of valt met volledigheid: wie haar
leest moet erop kunnen rekenen dat er gisteren niets opvallends gebeurd is dat er niet in staat. Dat
lukt niet door te lezen en te onthouden wat opviel; het lukt door eerst alles op te schrijven en
daarna pas te kiezen.

- Elke uitzending wordt helemaal gelezen, ook de blokken buiten de gekozen onderwerpen. Zijn er
  subagents, geef er dan één per uitzending de opdracht uit `references/lezer.md`; zonder subagents
  volg je die opdracht zelf, uitzending voor uitzending.
- De lezer levert geen selectie maar een **logboek**: elk moment van botsing, ontwijken, nieuws,
  oneliner, gêne, emotie of opmerkelijk feit, met tijd, hitte (1-3) en of de hoofdpersoon zelf aan
  tafel zat. Vraag nooit om "de beste drie": dan valt nummer vier weg, en dat is geregeld een
  nieuwsfeit dat kalm werd uitgesproken naast een luidere ruzie.
- `gisteren.py wrijving ID` is het vangnet: het wijst mechanisch de passages aan met snelle
  wisselingen en woorden als "juridische stappen", "sorry hoor", "dat zijn uw woorden". Elke passage
  daaruit staat in het logboek of heeft een reden waarom niet.

**3b. Kies, en laat niets stil vallen.** Leg de logboeken naast elkaar en geef elk moment een plek:

- **Hitte 3** staat in de briefing, zonder uitzondering, en gaat de podcast in tenzij het geluid
  niet bruikbaar is.
- **Hoofdpersoon aan tafel** gaat voor. Als degene over wie het nieuws gaat ergens zelf zat, dan
  komen álle confrontaties uit dat gesprek in de briefing, niet alleen de hardste: de schermutseling
  over de partijnaam én de ruzie over mensenrechten. Dat weerwoord had geen ander programma.
- **Hitte 2** staat in de briefing: bij zijn onderwerp, bij de momenten, of in "Ook nog".
- **Hitte 1** mag weg, behalve nieuws: een aankondiging of juridische stap staat er altijd in.
- Valt een moment samen met een gekozen onderwerp, dan hoort het bij dat onderwerp én telt het als
  moment; laat het niet tussen wal en schip vallen omdat het "al bij de politiek zit".

Controleer vóór het schrijven: tel de momenten met hitte 2 en 3 in de logboeken, en ga na dat elk
ervan een plek heeft. Controleer na het schrijven nog een keer tegen de logboeken. Wat je bewust
weglaat, laat je weg omdat het niet klopt of niet te plaatsen is wie het zei, niet omdat de briefing
vol was: dan wordt de briefing langer of krijgt "Ook nog" een regel erbij.

**4. Schrijf.** Om te lezen bij de koffie: de kop en de momenten in een minuut, de rest voor wie
verder wil. Volledig gaat boven kort; houd de zinnen kort, niet de lijst.

```markdown
# Gisteren gehoord: maandag 7 december

**In het kort:** twee of drie zinnen: wat domineerde, wat viel op.

## Dit moet je gezien hebben
- **Kop van het moment** — wat er gebeurde, in twee of drie zinnen, zo verteld dat je het wilt
  terugluisteren. [RENZE, 8:59](geluidsadres#t=539)
- … (drie tot vijf, het beste eerst)

## Nieuwe partij van Mona Keijzer
Eva · RENZE · Pauw & De Wit

Wat er gezegd is, per tafel of juist tegenover elkaar gezet: wie zei wat, wat was nieuw, waar botste
het. Bij elke uitspraak een luisterlink: [Pauw & De Wit, 9:34](geluidsadres#t=574).

## Volgend onderwerp
…

## Ook nog
- Eén regel per moment dat hierboven geen plek kreeg, met luisterlink. Geen maximum.

**Verder:** één regel over de onderwerpen die buiten de keuze vielen.
```

### Koffiezetapparaat-momenten

Dit is waar mensen de volgende ochtend over beginnen: "heb je dát gezien?" Zoek er in elke uitzending
naar, ook in Nieuwsuur; daar zit bijna altijd iets opmerkelijks in, alleen stiller dan aan een
talkshowtafel. Waar je op let:

- **Botsing.** Twee gasten die elkaar niet laten uitpraten, een gast die de presentator terugpakt, een
  vraag die drie keer gesteld moet worden. In het transcript: korte beurten die snel wisselen, "nee,
  nee, nee", "laat me even uitpraten", "dat is niet wat ik zei".
- **De vraag waar geen antwoord op komt.** Een politicus of bestuurder die draait, stilvalt of iets
  toegeeft wat hij niet van plan was. Juist in een Nieuwsuur-interview.
- **De zin die blijft hangen.** Een oneliner, een onverwachte vergelijking, iets wat morgen in de
  krantenkoppen staat of op sociale media rondgaat.
- **Onbedoeld grappig of pijnlijk.** Een verspreking, een grap die doodslaat, een gast die duidelijk
  niet weet waar het over gaat, de slappe lach.
- **Echt.** Iemand die geraakt is, een persoonlijk verhaal dat de tafel stil krijgt.
- **Het opmerkelijke feit.** Een getal, een detail uit een reportage of een onthulling waar je van
  opkijkt: "wist je dat".

Wat het niet is: het belangrijkste nieuws (dat staat bij de onderwerpen), of een gewone samenvatting
van een gesprek. De toets: zou je dit doorvertellen aan een collega die niet gekeken heeft? En kun je
het in twee zinnen navertellen zonder dat het doodslaat? Vertel het dan ook zo: wat ging eraan
vooraf, wat gebeurde er, hoe reageerde de tafel. Geen moment gevonden in een uitzending? Dan niet;
een verzonnen hoogtepunt is erger dan geen.

### Waar het bij de onderwerpen om gaat

- **Nieuws boven verslag.** Een toezegging, een aankondiging, iemand die van standpunt verandert, een
  onverwachte gast. Niet "er werd gesproken over".
- **Vergelijk de programma's.** Hetzelfde onderwerp aan drie tafels en in Nieuwsuur is de kern: wie
  kreeg het weerwoord, wie niet, waar zat de hoofdpersoon zelf, wat had Nieuwsuur wat de tafels misten.

### Voor alles wat je schrijft

- **Parafraseer, en link.** De tekst is door een computer uitgeschreven en zit vol kleine fouten.
  Geef uitspraken in eigen woorden weer en zet er de luisterlink bij (het geluidsadres uit het
  transcript met `#t=SECONDEN`); een letterlijk citaat tussen aanhalingstekens alleen als het kort is
  en ondubbelzinnig in de tekst staat. Zeg één keer, onderaan, dat het een automatisch transcript is
  en dat naluisteren nodig is voor wie iets wil aanhalen.
- **Wees voorzichtig met wie het zei.** De namen bij de beurten zijn op stemgeluid bepaald en zitten er
  geregeld naast, vooral bij ingestarte reportages en door elkaar praten, dus precies bij de momenten.
  Schrijf een uitspraak alleen aan iemand toe als de inhoud het bevestigt (hij wordt aangesproken, hij
  praat over zijn eigen partij, de beschrijving noemt hem bij dit onderwerp). Anders: "aan tafel bij
  RENZE werd gezegd dat". Bij een pijnlijk moment telt dat dubbel: zet niemand voor schut om iets wat
  een ander zei.
- **Noem de bron bij alles.** Elke uitspraak en elk moment draagt zijn bron: programma en tijd in de
  luisterlink, en onderaan de briefing een regel "Bronnen" met per uitzending programma, omroep en
  datum (`Eva, AVROTROS, 7 december 2026`). Niets staat er zonder dat te zien is waar het vandaan komt.
- **Herstel namen.** "Keizer", "Jesselgus", "vooruit CVN": schrijf de naam zoals hij hoort, met de
  beschrijving van de uitzending als houvast.

Geef de briefing in het gesprek. Bewaar haar ook als `briefing.md` in een map per dag (de werkmap als
die er is, anders `~/Documents/Gisteren gehoord/JJJJ-MM-DD/`), dan staat de podcast er straks naast.

## De podcast

Maak hem als de gebruiker erom vraagt of als `podcast` op `altijd` staat; staat het op `vragen` of is
er niets ingesteld, bied hem na de briefing in één zin aan.

### Stem en sleutel

De tussenteksten worden uitgesproken door een stemdienst. Er zijn er twee:

- **ElevenLabs** (`--dienst elevenlabs`, de standaard): de eigen, gekloonde stem van de gebruiker, of
  een andere stem uit het account.
- **OpenAI** (`--dienst openai`): voor wie geen ElevenLabs heeft. Goede stemmen, geen eigen stem.

Het script vraagt zelf om de sleutel, controleert hem en bewaart hem (alleen voor de gebruiker
leesbaar) in `~/.config/gisteren-gehoord/`. Dat vragen kan alleen waar een toetsenbord aan zit. Is er
nog geen sleutel, geef de gebruiker dan deze opdracht om in een eigen terminal te draaien, met het
volledige pad van deze skill ingevuld, en wacht tot hij zegt dat het gelukt is:

```bash
python3 /pad/naar/gisteren-gehoord/scripts/maak_podcast.py sleutel --dienst elevenlabs
```

De sleutel wordt daar onzichtbaar getypt en komt zo niet in het gesprek terecht. Vraag er daarom niet
om in de chat en lees de sleutelbestanden niet uit; plakt de gebruiker hem toch in het gesprek,
verwijs dan naar de opdracht hierboven. Een sleutel in `ELEVENLABS_API_KEY` of `OPENAI_API_KEY` werkt
ook, net als die regel in een `.env` in de instellingenmap of de werkmap (lees die `.env` niet zelf).

Draai je ergens waar je niet bij `~/.config/gisteren-gehoord/` kunt (de Claude-app), dan staan sleutel,
voorkeuren en bedje in de map van `TALKSHOW_MAP`. Is die niet gezet en meldt het script dat er geen
sleutel is, leg dan uit dat de gebruiker `sleutel` in Terminal draait met `TALKSHOW_MAP` op een map die
hij met jou deelt, en geef die variabele daarna zelf bij elke aanroep mee. Weigert het netwerk een
adres, verwijs dan naar de lijst met toegestane adressen in de README.

Daarna: `python3 scripts/maak_podcast.py stemmen` toont de stemmen, eigen stemmen eerst. Laat de
gebruiker één keer kiezen en bewaar `dienst`, `stem` en `stem_naam` in de voorkeuren. Maak geen
podcast met een computerstem als noodoplossing: zonder sleutel is er de geschreven briefing, en de
opdracht hierboven.

### Bedje

Onder de stem loopt muziek; de fragmenten blijven kaal. Het bedje komt even alleen op aan het begin,
zakt weg zodra de stem begint, vult de adempauze voor en na elk fragment en klinkt aan het eind uit.
Het script regelt dat zelf zodra er een bedje is:

```bash
python3 scripts/maak_podcast.py bedje        # laat ElevenLabs er één componeren en bewaart het
python3 scripts/maak_podcast.py bedje --sfeer "Warm lo-fi beat, mellow keys, 90 bpm, instrumental, background"
```

Dat hoeft maar één keer: het bedje wordt bewaard en is daarna het vaste geluid van de podcast. Is er
nog geen bedje en gebruikt de gebruiker ElevenLabs, maak er dan ongevraagd één voor de eerste
aflevering en zeg dat erbij; wil hij een andere sfeer, maak een nieuw met `--sfeer` (Engels werkt het
best; altijd instrumentaal en rustig genoeg om onder een stem te liggen). Een eigen muziekbestand kan
via `bedje` in de voorkeuren; daar moet de gebruiker zelf de rechten van hebben. `--zonder-bedje`
slaat het over.

### Draaiboek

Schrijf `draaiboek.json` in de map van die dag: tussenteksten en fragmenten om en om.

```json
{"titel": "Gisteren gehoord: maandag 7 december",
 "delen": [
  {"stem": "Goedemorgen. Aan drie tafels ging het gisteren over de nieuwe partij van Mona Keijzer. Bij Eva schatte Wouter de Winther haar kansen in."},
  {"fragment": {"aflevering": 25656, "van": "Nou, ik denk dat er echt wel kans is",
                "tot": "bij kiezers die iets anders willen.", "rond": "4:01"}},
  {"stem": "Bij Pauw en De Wit kreeg Keijzer zelf de vraag of haar mensen blijven als het tegenzit."}
 ]}
```

Een fragment wijs je aan met de eerste en laatste woorden **zoals ze in het transcript staan**, ook
als daar een naam verkeerd gespeld is; het script zoekt er de tijden bij, op het woord nauwkeurig, en
zet het geluid gelijk bij uitgevers die wisselende reclame invoegen. `rond` (de tijd uit het
transcript) is nodig als dezelfde woorden vaker vallen.

**Opbouw.** Richtlengte: wat in de voorkeuren staat, anders een minuut of tien, met twaalf tot
achttien fragmenten. Twee derde of meer is fragment: de luisteraar komt voor de stemmen van gisteren,
de verteller brengt hem er alleen naartoe.

1. Opening: dag, en in één adem het sterkste moment als voorproefje ("…en bij RENZE liep het uit de
   hand over een klomp").
2. De onderwerpen van de gebruiker, het grootste eerst, elk met twee of drie fragmenten van
   verschillende programma's tegenover elkaar. Zat de hoofdpersoon zelf ergens aan tafel, dan krijgt
   dat gesprek de ruimte: elke confrontatie een eigen fragment.
3. De momenten die nog niet langskwamen, kort ingeleid, het beste voor het laatst.
4. Eén slotzin.

Elk moment met hitte 3 zit in de podcast. Past het niet in de richtlengte, dan wordt de podcast
langer of sneuvelt er een fragment met lagere hitte; niet andersom. Wat de podcast niet haalt, staat
wel in de briefing.

**Een goed fragment**

- is iets om te **horen**: een stellige uitspraak, een botsing, een grap, een stilte, emotie. Wat
  alleen informatie is, vertelt de stem sneller.
- duurt 10 tot 45 seconden; een woordenwisseling of een sterk moment mag langer (tot ±2 minuten, alleen de sterkste), want die leeft van het heen-en-weer (het
  script weigert boven de 120; knip dan in tweeën met één zin van de stem ertussen).
- begint aan het begin van een zin en eindigt op een punt. Bij een moment hoort de aanloop erbij: de
  vraag vóór het antwoord, de zin vóór de lach.
- knipt niemand zo af dat de strekking verandert. Zit het voorbehoud in de zin erna, neem die dan mee
  of zeg het in de tussentekst.

**De stem**

De luisteraar volgt het nieuws. Hij weet wie Keijzer is, wat ASML maakt en dat er in Overasselt
geschoten is; leg dat niet uit. Schrijf zoals een goede radiopresentator een collega bijpraat: snel,
droog, met een beetje plezier.

- **Kort.** Een inleiding is één of twee zinnen, zelden meer dan vijfentwintig woorden. Halve zinnen
  mogen: "Zelfde tafel.", "Dan Overasselt.", "Tom Egbers, bij RENZE." Alleen de opening mag langer.
- **Scherp.** Begin bij wat er op het spel staat of wat er schuurt, niet bij de aankondiging. "Stefan
  de Vries ontploft" in plaats van "en toen reageerde journalist Stefan de Vries daarop". Wie alleen
  de inleiding hoort, wil het fragment horen; verklap de clou niet.
- **Voor ingewijden.** Naam en programma volstaan; een functie alleen als de luisteraar die nodig heeft
  om het fragment te begrijpen. Liever een detail dat de liefhebber waardeert (de stemming is half
  december, het was dezelfde zaal als Omtzigt) dan achtergrond die hij al kent.
- **Wie hoor je.** Elk fragment krijgt een naam en een programma mee, want de luisteraar ziet niets.
  Is niet zeker wie het is, zeg dan alleen het programma.
- **Geen oordeel.** Het is de eigen stem van de gebruiker: scherp over wat er gebeurde, niet over wie
  er gelijk had. "Ontploft" mag, "slaat de plank mis" niet.
- **Om te horen.** Getallen en afkortingen zoals je ze uitspreekt ("zeven december", "A S M L"), namen
  goed gespeld. Begin een tekst niet met een onbeklemtoond lettergreepje als "'s Avonds": dat valt bij
  het strak afknippen weg.

Voorbeeld van de toon:

> A S M L. De Match Act ligt half december in het Congres. F M E-voorzitter Theo Henrar wil bij Sven op
> één een Europese tarievenmuur. Anders is dit het vooruitzicht.

### Bronvermelding

Elk fragment krijgt zijn bron mee; dat is niet optioneel, want het is andermans werk dat je laat
horen. Het hoeft niet op de voorgrond, en het meeste doet het script zelf:

- **In de inleiding** noemt de stem het programma ("bij Eva", "zelfde tafel bij RENZE"). Dat schrijf
  jij; `controleer` meldt met "LET OP" elk fragment waarvan de tekst ervoor het programma niet noemt.
  Los die allemaal op.
- **Aan het eind** spreekt de stem één zin uit met elk programma, de omroep en de dag. Die zin maakt
  het script en zet hem vóór de afscheidszin; schrijf hem niet zelf in het draaiboek.
- **In het bestand** staat elk fragment als hoofdstuk (programma, omroep, datum, tijd in de
  uitzending); podcast-apps tonen dat terwijl het fragment speelt.
- **Ernaast** schrijft het script `podcast-bronnen.md`: per fragment de plek in de podcast, de
  uitzending en een link naar het moment in het oorspronkelijke geluid. Geef dat bestand mee met de
  podcast.

### Monteren

```bash
python3 scripts/maak_podcast.py controleer draaiboek.json   # zoekt elk fragment op, maakt nog niets
python3 scripts/maak_podcast.py maak draaiboek.json -o podcast.mp3
```

`controleer` kost niets en zegt per fragment wat er mis is (woorden niet gevonden, valt vaker, te
lang); herstel het draaiboek tot het schoon doorloopt, en monteer dan pas, want inspreken kost tegoed
bij de stemdienst (`controleer` toont het aantal tekens). Een tekst die al eens is ingesproken wordt
twee weken bewaard: na een kleine wijziging opnieuw monteren kost alleen de gewijzigde teksten.
`--tempo 1.2` maakt de stem voor één keer sneller, `--tempo 1` trager. Bij uitgevers met wisselende
reclame (omny.fm, o.a. RENZE) zoekt `maak` elk fragment op het geluid terug, zo nodig met meer geluid
eromheen. Meldt het daarna "LET OP" bij een fragment, dan zijn er twee gevallen. Staat er "verschuiving
overgenomen van een ander fragment uit dezelfde uitzending", dan is het fragment zelf niet gevonden
maar zit het vrijwel zeker goed: luister het na of geef de melding door. Staat er "het kan verschoven
zijn", dan is in die uitzending geen enkel fragment gevonden en is op de transcripttijd geknipt:
luister het na en haal het eruit als het niet klopt.

Geef de gebruiker het mp3-bestand en de bronnenlijst (met een bestandstool als die er is) en de lengte. De podcast is
bedoeld om zelf te beluisteren. Wil de gebruiker hem publiceren of doorsturen, zeg dan één keer dat de
fragmenten van de omroepen zijn en dat hij daarvoor zelf de rechten moet regelen.

## Elke ochtend

Vraagt de gebruiker hier dagelijks om, plan dan met de planner van deze omgeving (geplande taak of
cron) een run met de opdracht "maak mijn gisteren gehoord", niet eerder dan een uur of zeven: de late
uitzendingen staan er meestal vroeg in de ochtend in, niet direct na afloop. Zo'n run kan niets
vragen, dus hij werkt alleen met ingevulde voorkeuren en een bewaarde sleutel; zet `podcast` dan op
`altijd` of `nooit`.
