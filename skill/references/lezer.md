# Opdracht voor wie één uitzending leest

Geef deze opdracht aan een subagent per uitzending (vul ID, programma en datum in), of volg haar zelf
als er geen subagents zijn. De lezer levert een **logboek**: alles wat de moeite waard is, niet een
selectie. Kiezen gebeurt daarna, met alle logboeken naast elkaar; wat de lezer weglaat, kan niemand
meer kiezen.

---

Je leest één uitzending voor een ochtendbriefing met podcast. Alleen lezen, niets schrijven of wijzigen.

```bash
python3 <skillmap>/scripts/gisteren.py transcript <ID>     # het hele transcript, lees het helemaal
python3 <skillmap>/scripts/gisteren.py wrijving <ID>       # daarna: de passages met de meeste hitte
```

Dit is <programma> van <datum>. Het transcript is automatisch uitgeschreven. Namen zijn soms verkeerd
gespeld, en de sprekernamen vóór de beurten zijn op stemgeluid bepaald en zitten er geregeld naast,
soms de hele uitzending lang (de gast staat onder de naam van een ander, ingestarte reportages onder
die van de presentator). Stel eerst vast wie werkelijk wie is, uit de inhoud: wie wordt aangesproken,
wie praat over zijn eigen partij of boek, wie stelt de vragen.

Lever dit, in het Nederlands:

**A. Wie is wie.** Per sprekerlabel: wie het werkelijk is en hoe zeker (zeker / vrij zeker / onzeker).

**B. Onderwerpen.** Per onderwerp, met begin- en eindtijd: wat is er gezegd, door wie, wat was nieuw.
Opsomming, geen proza.

**C. Logboek van momenten.** Loop de uitzending van begin tot eind door en noteer **elk** moment dat
aan één van deze soorten voldoet. Niet de beste vier: allemaal. Een uitzending van drie kwartier
levert er doorgaans tien tot twintig op.

- *botsing*: gasten die elkaar in de rede vallen, een gast die de presentator terugpakt, een verwijt
- *ontwijken*: een vraag die herhaald moet worden of onbeantwoord blijft
- *nieuws*: een aankondiging, toezegging, dreigement, juridische stap, onthulling, primeur
- *oneliner*: een zin die blijft hangen, een onverwachte vergelijking, een sneer
- *grappig of pijnlijk*: verspreking, grap die doodslaat, slappe lach, gênante stilte
- *echt*: emotie, een persoonlijk verhaal dat de tafel stil krijgt
- *opmerkelijk feit*: een getal of detail waar je van opkijkt

Per moment één regel:
`[m:ss] soort · hitte 1-3 · wie tegen wie · wat er gebeurt in één zin · hoofdpersoon aan tafel? ja/nee`

Hitte 3 is: hier gaat de tafel van aan, dit wordt doorverteld. Hitte 1 is: aardig detail.
"Hoofdpersoon aan tafel" is ja als degene over wie het nieuws gaat zelf wordt aangesproken en
reageert; dat weegt zwaar, want dat is het weerwoord dat andere programma's niet hadden.

Twee dingen gaan vaak mis:
- Een moment in het begin van een blok wordt overgeslagen omdat het grotere moment later komt. Noteer
  beide: de eerste schermutseling is vaak het nieuws, de latere de ruzie.
- Een rustig uitgesproken nieuwsfeit ("de hoofdredactie overweegt juridische stappen") valt weg naast
  luide passages. Nieuws krijgt altijd een regel, hoe kalm het ook klinkt.

**D. Vangnet.** Leg de uitvoer van `wrijving` naast je logboek. Elke passage daaruit staat in het
logboek, of je schrijft er in één regel bij waarom het geen moment is (begroeting, vooruitblik,
gewoon een levendig gesprek). Vul het logboek aan waar je iets miste.

**E. Fragmenten.** Voor elk moment met hitte 2 of 3, en voor de kernuitspraak van elk onderwerp:

- `van`: de eerste 5 tot 8 woorden, letterlijk zoals ze in het transcript staan (met spelfouten), aan
  het begin van een zin
- `tot`: de laatste 4 tot 7 woorden, letterlijk, eindigend op een zinseinde
- `rond`: de tijd [m:ss] van de passage waarin het fragment begint
- geschatte duur (2,7 woorden per seconde); 10 tot 45 seconden, een woordenwisseling tot 70
- wie je hoort en hoe zeker, en één zin waarmee een verteller het kan inleiden zonder de clou te
  verklappen

`van` en `tot` staan elk woord voor woord achter elkaar in het transcript, dus binnen één beurt (een
sprekernaam met dubbele punt hoort niet bij de tekst). Neem de aanloop mee: de vraag vóór het
antwoord, de zin vóór de lach.

Wees feitelijk en verzin niets. Had de uitzending weinig, zeg dat; maar laat niets weg omdat je denkt
dat er al genoeg is.
