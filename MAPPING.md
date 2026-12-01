# Mappingtabel

_Gegenereerd uit `reisadvies/mapping.py` met `python -m reisadvies mapping`. Niet met de hand bewerken._

Elke overheid heeft haar eigen niveaus. Deze tabel legt vast welke kleur van het Nederlandse reisadvies we eraan koppelen, en hoe zeker dat is:

- **letterlijk**: de overheid kent een niveau met dezelfde betekenis.
- **afgeleid**: de overheid kent een niveau, maar de criteria wijken af. Nalezen bij twijfel.
- **bestaat niet**: de overheid maakt dit onderscheid niet. We tonen dan géén kleur.

## Nederland

| Bronniveau | Vertaling | Kleur | Soort | Toelichting |
|---|---|---|---|---|
| Groen | Geen bijzondere veiligheidsrisico's | groen | letterlijk | Referentie. |
| Geel | Let op, veiligheidsrisico's | geel | letterlijk | Referentie. |
| Oranje | Alleen noodzakelijke reizen | oranje | letterlijk | Referentie. |
| Rood | Niet reizen | rood | letterlijk | Referentie. |

## Verenigd Koninkrijk

| Bronniveau | Vertaling | Kleur | Soort | Toelichting |
|---|---|---|---|---|
| Groen op de officiële kaart van de FCDO | Rest van het land groen in de kaartlegenda | groen | afgeleid | Afgelezen van de kaart bij het Britse reisadvies: het land is (buiten de afwijkende gebieden) groen, de legendakleur die de FCDO gebruikt voor 'See our travel advice before travelling'. Het VK maakt geen onderscheid tussen groen en geel; bekijk de kaart via de bronlink. |
| FCDO advises against all travel | Ontraadt alle reizen | rood | letterlijk |  |
| FCDO advises against all but essential travel | Ontraadt alle niet-noodzakelijke reizen | oranje | letterlijk |  |
| Geen waarschuwing of afraden voor het hele land vermeld |  | — | bestaat niet | Het VK (FCDO) noemt alleen waar het waarschuwt of afraadt. Er staat geen niveau en geen kleur op de pagina; dat er niet wordt gewaarschuwd of afgeraden volgt alleen uit het ontbreken daarvan. Lees de bron via de link. |

## Frankrijk

| Bronniveau | Vertaling | Kleur | Soort | Toelichting |
|---|---|---|---|---|
| Vigilance normale | Normale waakzaamheid | groen | letterlijk |  |
| Vigilance renforcée | Verhoogde waakzaamheid | geel | letterlijk |  |
| Déconseillé sauf raison impérative | Afgeraden tenzij dringende reden | oranje | letterlijk |  |
| Formellement déconseillé | Uitdrukkelijk afgeraden | rood | letterlijk |  |

## Duitsland

| Bronniveau | Vertaling | Kleur | Soort | Toelichting |
|---|---|---|---|---|
| Reisewarnung | Reiswaarschuwing | rood | letterlijk |  |
| Teilreisewarnung | Reiswaarschuwing voor een deel van het land | rood | letterlijk |  |
| Von Reisen ... wird dringend abgeraten | Van reizen wordt dringend afgeraden | rood | afgeleid | Het AA raadt álle reizen dringend af, maar zonder formele Reisewarnung. Inhoudelijk ligt dat bij ons rood ('niet reizen'); daarom rood, als afgeleid gemarkeerd (besluit eigenaar 01-12-2026). |
| Von Reisen ... wird abgeraten | Van reizen wordt afgeraden | oranje | afgeleid | Het AA raadt reizen af zonder formele waarschuwing. Ligt het dichtst bij oranje. |
| Von nicht notwendigen Reisen ... wird abgeraten | Van niet-noodzakelijke reizen wordt afgeraden | oranje | letterlijk |  |
| Geen waarschuwing of afraden voor het hele land vermeld |  | — | bestaat niet | Duitsland noemt alleen waar het waarschuwt of afraadt. Er staat geen niveau en geen kleur op de pagina; dat er niet wordt gewaarschuwd of afgeraden volgt alleen uit het ontbreken daarvan. Lees de bron via de link. |

## Denemarken

| Bronniveau | Vertaling | Kleur | Soort | Toelichting |
|---|---|---|---|---|
| Vær opmærksom | Wees alert | groen | letterlijk | Groene balk. |
| Vær ekstra forsigtig | Wees extra voorzichtig | geel | letterlijk | Gele balk. |
| Vi fraråder alle ikke-nødvendige rejser | Wij ontraden alle niet-noodzakelijke reizen | oranje | letterlijk | Oranje balk. |
| Vi fraråder alle rejser | Wij ontraden alle reizen | rood | letterlijk | Rode balk. |

## Oostenrijk

| Bronniveau | Vertaling | Kleur | Soort | Toelichting |
|---|---|---|---|---|
| Sicherheitsstufe 1 – Guter Sicherheitsstandard | Goede veiligheid | groen | letterlijk |  |
| Sicherheitsstufe 2 – Sicherheitsrisiko | Veiligheidsrisico | geel | letterlijk |  |
| Sicherheitsstufe 3 – Hohes Sicherheitsrisiko | Hoog veiligheidsrisico; afgeraden tenzij noodzakelijk | oranje | letterlijk |  |
| Sicherheitsstufe 4 – Reisewarnung | Reiswaarschuwing | rood | letterlijk |  |

## Zweden

| Bronniveau | Vertaling | Kleur | Soort | Toelichting |
|---|---|---|---|---|
| UD avråder från alla resor och uppmanar svenskar att lämna landet | Ontraadt alle reizen en roept op het land te verlaten | rood | letterlijk |  |
| UD avråder från alla resor | Ontraadt alle reizen | rood | letterlijk |  |
| UD avråder från icke nödvändiga resor | Ontraadt niet-noodzakelijke reizen | oranje | letterlijk |  |
| Geen waarschuwing of afraden voor het hele land vermeld |  | — | bestaat niet | Zweden (UD) noemt alleen waar het waarschuwt of afraadt. Er staat geen niveau en geen kleur op de lijst van het UD; dat er niet wordt gewaarschuwd of afgeraden volgt alleen uit het ontbreken daarvan. Lees de bron via de link. |

## Verenigde Staten

| Bronniveau | Vertaling | Kleur | Soort | Toelichting |
|---|---|---|---|---|
| Level 1: Exercise Normal Precautions | Normale voorzorg | groen | letterlijk |  |
| Level 2: Exercise Increased Caution | Verhoogde voorzichtigheid | geel | letterlijk |  |
| Level 3: Reconsider Travel | Heroverweeg de reis | oranje | afgeleid | 'Reconsider travel' is zachter geformuleerd dan 'alleen noodzakelijke reizen', maar is het op één na hoogste niveau. |
| Level 4: Do Not Travel | Niet reizen | rood | letterlijk |  |

## Canada

| Bronniveau | Vertaling | Kleur | Soort | Toelichting |
|---|---|---|---|---|
| Take normal security precautions | Normale voorzorgsmaatregelen | groen | letterlijk |  |
| Exercise a high degree of caution | Wees zeer voorzichtig | geel | letterlijk |  |
| Avoid non-essential travel | Vermijd niet-noodzakelijke reizen | oranje | letterlijk |  |
| Avoid all travel | Vermijd alle reizen | rood | letterlijk |  |

## Australië

| Bronniveau | Vertaling | Kleur | Soort | Toelichting |
|---|---|---|---|---|
| Exercise normal safety precautions | Normale voorzorg | groen | letterlijk |  |
| Exercise a high degree of caution | Wees zeer voorzichtig | geel | letterlijk |  |
| Reconsider your need to travel | Heroverweeg of de reis nodig is | oranje | afgeleid | Zachter geformuleerd dan 'alleen noodzakelijke reizen'. |
| Do not travel | Niet reizen | rood | letterlijk |  |

## Ierland

| Bronniveau | Vertaling | Kleur | Soort | Toelichting |
|---|---|---|---|---|
| Normal precautions | Normale voorzorg | groen | letterlijk |  |
| High degree of caution | Wees zeer voorzichtig | geel | letterlijk |  |
| Avoid non-essential travel | Vermijd niet-noodzakelijke reizen | oranje | letterlijk |  |
| Do not travel | Niet reizen | rood | letterlijk |  |

