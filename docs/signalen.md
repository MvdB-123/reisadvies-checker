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
