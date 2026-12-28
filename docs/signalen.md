# Signalen (versie 1, 01-12-2026)

Sectie "Signalen" onder de vergelijkingstabel op elke landpagina. Doel: signaleren, niet beoordelen.
De redactie beslist of het reisadvies moet veranderen.

## Criteria (afgesproken met de eigenaar)

1. **Bron**: alleen officiële waarschuwingssystemen, overheden en (versie 2) erkende persbureaus en
   onafhankelijke nationale media van een vaste lijst.
2. **Onderwerp**: veiligheid en rampen: noodtoestand, avondklok, staatsgreep, gewapend conflict,
   aanslag, grote onrust, sluiting luchtruim/grenzen, evacuatie; natuurrampen; uitbraken.
3. **Actueel**: laatste 14 dagen, nieuwste eerst, maximaal 5 per land.
4. **Letterlijk**: kop van de bron met datum en link; niets samengevat.
5. **Geen oordeel**; "geen signalen" is nooit "geen risico"; welke bronnen zijn bekeken staat erbij,
   en een bron die niet kon worden opgehaald staat er als "niet opgehaald".

## Versie 1: bronnen (automatisch, gratis, alle landen)

| Bron | Wat | Filter |
| --- | --- | --- |
| GDACS (VN/EU), `gdacs.org/xml/rss.xml` | aardbevingen, cyclonen, overstromingen, vulkanen, droogte, bosbranden | alleen alarm oranje of rood |
| USGS, `4.5_month.geojson` | aardbevingen | kracht 6 of meer; dezelfde beving als bij GDACS (binnen een uur) één keer |
| WHO Disease Outbreak News (API) | uitbraken | land uit de kop ("Ziekte – Land") |
| Meteoalarm (Europese weerdiensten), `feeds.meteoalarm.org/feeds/meteoalarm-legacy-atom-<land>` | weerwaarschuwingen in 38 Europese landen | alleen code rood; per land, soort weer en dag één signaal, met de gebieden (sinds 22-12-2026) |
| Weerdiensten buiten Europa (WMO-register van alarmerende instanties), CAP-feeds per land | weerwaarschuwingen in 18 landen buiten Europa | alleen de hoogste ernst ('Extreme'); per land, soort weer en dag één signaal (sinds 22-12-2026) |

Afgevallen: de "Security Alert"-feeds van Amerikaanse ambassades (`<land>.usembassy.gov/category/alert/feed/`)
weigeren geautomatiseerde verzoeken (403); die omzeilen we niet.

## Versie 2 (gepland)

Internationale persbureaus (AP, AFP, Reuters e.a.) en per land lokale bronnen uit de lijst
"Nieuwsbronnen veiligheidsmonitor reisadviezen" van de eigenaar. Volledige feeds van Reuters/AP/AFP
zijn betaald; eerst nagaan wat gratis en toegestaan is.

## Versie 2a: nieuws (01-12-2026)

Koppen van AP, Reuters, AFP, France 24, BBC, Al Jazeera en DW via de RSS-zoekfunctie van Google News
(`news.google.com/rss/search`), per land drie zoekopdrachten (AP / Reuters / overige; Google geeft
maximaal 100 berichten per zoekopdracht). Daarna streng gefilterd: alleen deze bronnen, laatste 14
dagen, landnaam én een veiligheidswoord in de kop. Maximaal 5. Selectie op trefwoorden: niet volledig
en niet alles is relevant voor reizigers; dat staat erbij. Google News is geen officiële feed en kan
veranderen. Persbureaus geciteerd door andere media en de lokale bronnen uit de lijst van de eigenaar
volgen later.

## 09-12-2026: lokale bronnen Malediven (besluit eigenaar)

Cycloon Kaani bij de Malediven stond niet op het bord: de vaste internationale media schreven erover als nieuws
over Sri Lanka en India. Toegevoegd: SunOnline International, Edition.mv, Atoll Times en Maldives Independent.
Getest op de laatste 14 dagen: 17 koppen, waarvan 11 over de cycloon (de eerste op 05-12) en 5 minder belangrijk
(arrestaties, gestrande toeristen). Afspraak: in de dagelijkse controle bijhouden of lokale bronnen te vaak
aanslaan op minder belangrijk nieuws. 'male' telt alleen nog als de hoofdstad Malé ('in Male', 'Male area'),
niet in 'male chicks'.

## 06-12-2026: prio-landen (verzoek eigenaar: "niet allemaal relevant")

- Weg: achtergrondverhalen ("The bizarre/strange/secret ..."), beeldspraak ("toward disaster"), vragen na een
  puntkomma ("What's next for Lebanon; could ...?"), "national identity", bezoeken van koningshuis en paus
  ("king meets"), akkoorden ("reaches deal") en sport ("teammates").
- Land van het voorval in plaats van het land dat reageert: "Israel condemns attack on Greek church" staat bij
  Griekenland, niet bij Israël (ook bij condemns, welcomes, mourns e.d.). "Elephant attack at Indian temple"
  staat bij India ("Indian" na een voorzetsel telt als plaats).
- Melding van 06-12 opnieuw gefilterd: 73 regels en 17 verwijzingen werden 60 en 13.

## 05-12-2026: gemist volgens Teletekst

De eigenaar vergeleek met NOS Teletekst 101. Niet in het overzicht:
- **F-16 neergestort bij de Straat van Hormuz.** Geen trefwoord ('downed', 'jet crashes') en vaak geen landnaam
  ('…Crashes Into Strait of Hormuz'). Nu: trefwoorden 'shot down', 'shoots down', 'downed' en luchtvaartongelukken
  ('plane crash', 'jet crashes', 'helicopter crash', 'emergency landing' …); 'Strait of Hormuz' telt als naam bij
  Iran en Oman (ook in de zoekopdracht), 'Musandam' bij Oman.
- **CIA en FBI gehackt door China.** Geen trefwoord ('hackers', 'hacked'), en 'U.S.' met puntjes werd niet als de VS
  herkend. Nu: 'hackers', 'hacked', 'hacking', 'cyber attack', 'data breach' (niet 'hack' los: 'travel hack'), en
  'U.S.' telt als naam van de VS ('us' als voornaamwoord niet).
- **Migranten omgekomen bij Tunesië** stond er wel in.
- **25 jaar voor 'Dexter'-moord in VK** blijft bewust weg: een rechtszaak ('jailed', 'sentenced') is geen
  actueel veiligheidsnieuws voor reizigers.

## Archief en terugkijken (04-12-2026, verzoek eigenaar)

**Archief.** Alles wat de tool vindt, blijft bewaard op de tak `archief` van de repository, om achteraf te tellen
hoe vaak iets voorkwam: per land, per periode, per thema.
- Elke kop die door het filter komt één keer (sleutel medium + link), met het moment dat de tool hem voor het
  eerst zag. Alle voorvallen per land, niet alleen de 5 die het bord toont. Losse rondes en de knop "Ververs" geven dus geen dubbelingen.
- Per kop: land, medium, publicatietijd, kop, link, "Ook bij" en het thema. Thema = de categorie van de
  trefwoorden in de kop (`CATEGORIEEN` in `reisadvies/trefwoorden.py`); letterlijk, de tool beoordeelt niets.
- Verder: de wijzigingen in reisadviezen (`wijzigingen.jsonl`) en de mail van 8:00 (`meldingen/JJJJ-MM-DD.md`).
- Tellen: `python -m reisadvies archief tel <map> --land Turkije --van 2026-12-01 --tot 2026-12-31 --thema Natuur --zoek protest`.

**Terugkijken op het bord.** Naast "Regio" staat de keuzelijst "Dag" met de meldingen van de laatste 7 dagen
(bv. op maandag het weekend). Per dag staat de melding van 8:00 er, gelijk aan de mail.

**Na de mail (28-12-2026, akkoord eigenaar).** Een ronde later op de dag zet bovenaan het bord het blok "Na de mail
(bijgewerkt om …)", met wat er sinds de mail gevonden is. De mail en de melding van de ochtend veranderen niet.
Aanleiding: de aanval op Cuba kwam een uur na de mail en stond daardoor niet op het bord.

## Wijzigingen in reisadviezen: betrouwbaarder (04-12-2026, besluit eigenaar)

"Liever een melding te veel dan te weinig." Een wijziging = andere landelijke kleur, ander strengste gebied of
ander aantal gebieden bij een overheid.

- **Vergeleken met het laatst opgehaalde advies** van die overheid, niet met de vorige ronde. Was een bron een
  ronde "niet opgehaald" (Australië op 04-12 bij 156 landen), dan wordt een wijziging uit die tijd de volgende
  keer alsnog gemeld. Het geheugen staat in `geschiedenis.json` (`laatst_bekend`).
- **Ook zonder datum.** Alleen bij een gelijke wijzigingsdatum van de overheid wordt niet vergeleken (dan komt
  een verschil van de tool zelf). Geeft de overheid geen datum (Zweden bij 160 van de 226 landen, Frankrijk bij
  36), dan wordt nu wél vergeleken; eerder kwam een Zweedse wijziging nooit in de melding.
- **Getest op echte gegevens**: de rondes van 04-12 10:22 en 11:55 vergeleken zonder datumregel, 1984 adviezen:
  0 verschillen. De herkenning geeft bij dezelfde pagina dus hetzelfde; vals alarm wordt niet verwacht.

## 04-12-2026: geen opinie en commentaar, geen kop twee dagen achter elkaar

Verzoek eigenaar: geen commentaar en opinie in het overzicht.

- **Opinie en commentaar** gaan altijd weg, ook met 'killed' of een ander hard woord erin. Dat geldt als het
  medium er zelf een label voor of achter zet: Opinion, Commentary, Comment, Editorial, Op-ed, Column, Analysis,
  Perspective of Viewpoint, gevolgd door `|`, `:` of een streepje (bv. "Opinion | Israel killed two of my
  colleagues in Gaza. Where was the Board of Peace?", "COMMENTARY: Gulf energy giants …").
- **Een vraag na de dubbele punt** is een beschouwing en gaat ook altijd weg: "New Ebola vaccine now being
  tested in DRC: Is it a silver bullet?", "Salvadoran soldiers in Haiti: A PR coup for President Bukele or real
  progress on the ground?". Een vraag zonder dubbele punt ervoor blijft ("Is Kyiv safe? Russian strike kills 5").
- **Blijft wel staan**, liever te veel dan te weinig: een kop die met een citaat-vraag begint en over onrust gaat
  ("'What's the purpose?': Hezbollah protests divide Shiite base").
- **Terugblik**: ook "… years later" (Pearl Harbor-telegram "Recovered 85 Years Later").

**Herkansing nieuws begrensd.** Een ronde zonder mail op 04-12 mislukte helemaal: Google News gaf bij alle
226 landen HTTP 503 en de herkansing probeerde elk land één voor één opnieuw, langer dan de 90 minuten die een
ronde mag duren. Nu stopt de herkansing na 3 mislukte pogingen op rij; de overige landen staan onderaan de
melding als "niet opgehaald".

**Geen kop twee dagen achter elkaar.** De melding toont wat in de laatste 24 uur voor het eerst is gezien. De
ronde van 04-12 startte 17 seconden eerder dan die van 03-12; wat de ronde van 03-12 vond, viel daardoor nog net
binnen het venster en stond twee dagen achter elkaar in de mail (17 koppen, o.a. Erdoğan/Daily Sabah). Nu begint
het venster ná de ronde van ongeveer 24 uur geleden (binnen 1 uur): wat die ronde vond, stond al in de melding
van gisteren. Is er rond dat moment geen ronde geweest, dan blijft het gewoon 24 uur. Hetzelfde geldt voor de
wijzigingen in reisadviezen. Een losse ronde later op de dag (zonder mail) verandert hier niets aan: wat die vond,
komt de volgende ochtend wel in de mail.

## 03-12-2026: minder ruis, minder dubbel

Aanleiding: de melding van 03-12-2026 had 182 regels, waarvan 154 uniek en ongeveer 1/3 ruis. Uitgangspunt
blijft: liever een minder relevant bericht dan belangrijk nieuws missen. Alleen uitlegbare regels, geen AI,
geen extra kosten; koppen blijven letterlijk.

- **Ruis**: meer uitgesloten woorden (sport, economie, vonnissen en uitleveringen, achtergrond) en
  zinsdelen ('strike … deal', 'Georgia Tech'), en terugblikken (een eerder jaartal, 'anniversary',
  'years ago'). Een kop met een **hard veiligheidswoord** (missile, coup, earthquake, ebola, embassy,
  toeristen, 'at least 100 dead' …) blijft altijd staan, behalve bij een terugblik op een eerder jaar.
  Alle lijsten: [trefwoorden.md](trefwoorden.md).
- **Logboek**: elke weggefilterde kop staat met de reden in `uitgefilterd.json` op de site (per ronde
  overschreven), voor steekproeven. Niet in het overzicht.
- **Landnamen met een andere betekenis**: 'Congo' zonder toevoeging telt alleen voor DR Congo; 'Anglo
  American', 'Georgia Tech', 'South Sudan', 'Niger Delta' en 'Indian Ocean' tellen niet voor VS, Georgië,
  Soedan, Niger en India.
- **Samenvoegen over media heen**: naast rampen nu ook grenssluitingen (border + close/shut/seal) en
  scheepsrampen (boat/ship/vessel/tanker + capsize/sink) in hetzelfde land binnen 72 uur.
- **Hetzelfde bericht bij meerdere landen** (zelfde URL, ook in "Ook bij"): in de dagelijkse melding één
  keer volledig, bij het gebeurtenisland; bij de andere landen een verwijzing ("<kop> -> Zie <land>", zie ronde 3) die niet
  meetelt. Gebeurtenisland: een naam met in/near/off/at/across/outside ervoor weegt het zwaarst, dan een
  gewone land- of plaatsnaam, dan een bijvoeglijk naamwoord (Russian); bij gelijkspel het land dat het eerst
  in de kop staat. Op de landpagina's staat het bericht gewoon bij elk land.
- **Trefwoorden erbij**: consulair (consulate, foreigners, stranded), infrastructuur (blackout, internet
  shutdown, gps jamming), transport (flights grounded, ferry), looting, fuel shortage, meer ziekten
  (polio, meningitis …) en weer (blizzard, avalanche, monsoon …).

De regels zijn getest op de koppen van één dag. Ze worden na een paar dagen bijgesteld.

### Ronde 2 (03-12-2026)

Getest door de melding van 02-12-2026 11:48 opnieuw te maken met de nieuwe regels
(`scripts/herspeel_melding.py`): 138 regels + 17 'zie' werden 106 regels + 16 'zie'.

- **Gebeurtenisland**: steden en gebieden tellen als het land (Kyiv → Oekraïne, Alabama → VS; lijst in
  [trefwoorden.md](trefwoorden.md)). Een naam na een aanvalswoord ('strike on Kyiv') weegt zwaarder dan een
  gewone naam. Een naam vlak voor embassy, ambassador, envoy of nationals bepaalt het land niet ('German
  embassy in Kyiv' → Oekraïne). Alle koppen van een bericht tellen mee, ook die onder "Ook bij". Een bericht
  dat zo naar een ander land gaat, staat daar volledig, ook als dat land het zelf niet had; het komt dan
  bovenop de maximaal 5 van dat land (anders zou "zie <land>" naar niets wijzen).
- **Samenvoegen op onderscheidende woorden**: twee groepen binnen 36 uur worden één voorval als de helft
  van de koppenparen minstens 2 onderscheidende woorden deelt (namen, aantallen, vaste termen; zonder
  stopwoorden, gewone trefwoorden en woorden die in veel koppen van dat land staan). Tussen landen moeten 2
  losse koppen (niet alle koppen van een bericht samen) 3 woorden delen, en tellen land- en bijvoeglijke
  namen en trefwoorden niet mee (de storm in Gaza is niet die in Californië).
- **Ruis in lagen**: een paar zinsdelen gaan altijd weg (modernisering, verbouwing van een landingsbaan,
  'launches … programme'); sport gaat weg, ook met 'storm' of 'drought' erin; daarna pas de harde woorden.
  Nieuw: stakingen buiten het vervoer, parlementsnieuws zonder onrust, 'trade war', dagelijkse
  verliescijfers ('loses 2,367 troops'), 'envoy … discusses', 'one of the country's worst'. Zie
  [trefwoorden.md](trefwoorden.md).

### Ronde 3 (03-12-2026)

Getest door de melding van 03-12-2026 13:13 ('Nieuw sinds 02-12-2026 13:13') opnieuw te maken:
116 regels + 31 'zie' werden 100 regels + 30 'zie'.

- **Getoonde kop**: bij een samengevoegd bericht staat de ernstigste kop vooraan (slachtoffers, gestolen,
  explosie, evacuatie of sluiting > ander hard woord; daarbinnen het hoogste aantal: '17 killed' vóór
  'death toll rises to 10'), anders de nieuwste. Nooit een staatsgebonden bron vooraan als er een andere bij zit.
  Dit kiest alleen welke letterlijke kop vooraan staat; er wordt niets beoordeeld of samengevat.
- **Gebeurtenisland**: 'from <land>', '<land> border', 'ambassador to <land>' en een land vóór 'embassy'
  tellen niet ('Thai troops … gunfire from Myanmar' → Thailand). Een storm, overstroming, aardbeving, vulkaan
  of bosbrand die meerdere landen raakt, staat volledig bij elk land dat als plaats in een kop staat (Mexico
  en de VS); "zie" alleen als het in één land gebeurt.
- **"Zie"**: bij een land dat het voorval ook had, staat zijn eigen kop met tijd en medium, gevolgd door
  "-> Zie <land>" (vorm op verzoek van de eigenaar): "02-12 07:09 · Hürriyet Daily News: Türkiye condemns
  attacks on West Bank churches -> Zie Palestijnse gebieden". Eén regel per voorval (de nieuwste eigen kop);
  telt niet mee. Bij het gebeurtenisland staat die kop onder "Ook bij", met het medium.
- **Ruis**: 'where to watch', drone shows (altijd weg); 'military releases footage' (sinds ronde 4 niet vóór een hard woord); turf war … Senate,
  lecturer … drug lab, busiest airport, 'retains … title', '(3)'/'part 2'/series, naamswijzigingen,
  nieuwsbriefkoppen, fireworks, parades, defence industry. Steden erbij: Novoshakhtinsk, Belgorod, Kursk
  (Rusland); Donetsk, Dnipro, Cherson/Kherson, Zaporizja (Oekraïne).
- **Bewust niet**: geen labels als 'incident/ontwikkeling' of 'onbevestigd' en geen prioriteitsniveaus (besluit
  eigenaar: niets inklappen, geen labels). De melding 'Australië niet opgehaald' blijft (besluit 03-12-2026).

### Ronde 4 (03-12-2026)

Getest door de melding van issue 118 ('Nieuw sinds 02-12-2026 13:51') opnieuw te maken: 99 regels + 27
verwijzingen werden 85 regels + 23 verwijzingen.

- **Nieuws niet opgehaald**: na de hele ronde wordt elk land waarvan het nieuws niet is opgehaald, na 30
  seconden één keer opnieuw geprobeerd, langs dezelfde weg (geen andere route of User-Agent). De foutmelding
  per land staat in het log. Lukt het weer niet, dan blijft de regel 'Nieuws: bij … niet opgehaald' onderaan.
- **Gebeurtenisland**: een groep (Houthi, Hezbollah, Hamas, Taliban) en een bezitsvorm ('Syria's') wegen als
  een bijvoeglijke vorm, dus 'in Saudi Arabia' wint ('killed in Houthi attack in Saudi Arabia' →
  Saoedi-Arabië). 'Saudi military exercise' telt als plaats.
- **Verwijzing** alleen als de eigen kop van dat land het land noemt.
- **Ruis**: 'ambassador … responds/says/condemns', 'OSCE meets', 'documented in AP photos', 'name stripped' / 'renamed … airport', 'regional ECO group'.
- **Drones blijven** (besluit eigenaar 03-12-2026): bij een aanval of in een militaire of veiligheidscontext
  gaat 'drones' als hard woord vóór 'defence industry' en 'military releases footage'. Alleen 'drone shows'
  (lichtshow) gaat altijd weg.

### Bovenaan de melding (03-12-2026)

"Gevonden sinds <tijd>. De tijd bij een kop is het moment van publicatie." (eerder "Nieuw sinds"). Een bericht
staat in de melding als de tool het in de afgelopen 24 uur voor het eerst vond; sommige media komen via Google
News later binnen, dus de publicatietijd kan van gisteren of eergisteren zijn (maximaal 2 dagen).

## Zelfde bericht bij meerdere media (02-12-2026)

Schrijven meerdere media over hetzelfde voorval (bv. de aanval op het busstation in Charkiv bij AP,
Reuters, Al Jazeera en Kyiv Independent), dan staat de nieuwste kop er één keer, met daaronder
"Ook bij: Reuters, Al Jazeera, …" (links naar die artikelen). De maximaal 5 per land tellen dan per voorval.
Hoe: twee koppen gaan over hetzelfde als ze binnen 36 uur vallen en een groot deel van hun woorden delen
(`ZELFDE_DREMPEL` in `reisadvies/signalen.py`). Woorden die in bijna alle koppen van dat land staan (de
landnaam, "attack", "war") tellen weinig; zeldzame woorden (een stad, een aantal doden) tellen zwaar. Het
is een benadering. Voor rampen geldt daarnaast: dezelfde soort ramp (storm/overstroming, aardbeving, vulkaan,
bosbrand, hitte, of dezelfde ziekte) op dezelfde plek (een stad of streek uit de lijst extra namen) binnen
72 uur is één voorval, ook als de woorden verschillen (de storm in Zuid-Californië: zeventien koppen werden
één bericht). Ook dit is een benadering: soms blijven twee versies los staan, een enkele keer belandt een verwant bericht in
dezelfde groep. In de dagelijkse melding staat een samengevoegd bericht alleen als nieuw als geen van de
versies eerder gezien was.

Op de pagina "Signalen van vandaag" (melding.html) kun je filteren op land en regio, net als op de startpagina.

## Versie 2b: RNZ, ABC en lokale bronnen (01-12-2026)

- RNZ en ABC (Australië) toegevoegd aan de internationale lijst (Fiji: 'state of disaster' werd gemist).
- Extra veiligheidswoorden: state of (national) disaster, disaster, drought, wildfire. Woordgrenzen,
  zodat bv. 'deadlock' niet als 'dead' telt.
- Lokale bronnen per land uit de lijst van de eigenaar (`reisadvies/data_nieuwsbronnen.json`, 32 landen,
  109 bronnen): alleen bronnen met Engels als taal, want de trefwoorden zijn Engels (44 overgeslagen).
  Eén extra zoekopdracht per land; ook hier moeten landnaam en veiligheidswoord in de kop staan.
  Staatsgebonden bronnen staan er met "(staatsgebonden)" achter.

## Euronews (22-12-2026)

- Euronews toegevoegd aan de internationale lijst, op akkoord van de eigenaar. Aanleiding: storm Diane in
  Noord-Spanje (Gijón) werd gemist. Geen van de andere media had een Engelse kop met Spanje en een
  veiligheidswoord; Euronews wel ("Storm Diane batters western Europe as Spain braces for 12-metre waves",
  19-12). Net als bij de andere media moeten landnaam en veiligheidswoord in de kop staan.

## Meteoalarm (22-12-2026)

- De officiële weerwaarschuwingen van de nationale weerdiensten in Europa (zoals AEMET in Spanje), op akkoord
  van de eigenaar. Alleen code rood, zodat het bord rustig blijft: op 22-12 stonden er in de 38 feeds 159
  gebieden op oranje en geen op rood. Code rood per land, soort weer en dag is één signaal; de kop is die van
  het eerste gebied, letterlijk, met de andere gebieden in de tekst. Een feed die niet opgehaald wordt, staat
  als 'niet opgehaald' met de namen van de landen.

## Weerdiensten buiten Europa (22-12-2026)

- Op akkoord van de eigenaar: de officiële waarschuwingen (CAP) van weerdiensten buiten Europa die in het
  WMO-register een feed hebben: Argentinië, Chili, Costa Rica, Ecuador, Egypte, India, Indonesië, Jordanië,
  Kenia, Malediven, Mauritius, Nieuw-Zeeland, Seychellen, Sri Lanka, Tanzania, Thailand, Tunesië en Zuid-Korea.
- Alleen de hoogste ernst ('Extreme', vergelijkbaar met code rood). Per land, soort weer en dag één signaal; de
  kop is die van de eerste waarschuwing, letterlijk (soms Spaans), met de gebieden in de tekst. Alleen
  berichten van de laatste 3 dagen worden geopend, hoogstens 60 per land.
- Niet opgenomen: de VS (de nationale weerdienst geeft 'Extreme' ook voor lokale sneeuwstormen en tornado's;
  orkanen komen via GDACS). Zuid-Afrika, de Filipijnen, Brazilië en China gaven bij het testen geen antwoord.
  Geen feed in het register: o.a. Turkije, Marokko, Japan, Maleisië, Suriname.
- Een land dat niet opgehaald is, staat als 'niet opgehaald' bij dat land en in 'Controle van de tool'.
