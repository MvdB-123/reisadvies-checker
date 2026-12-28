"""Dagelijkse melding: wat er de afgelopen 24 uur nieuw is (afspraak eigenaar, 01-12-2026).

Elke ochtend om 8:00 als GitHub-issue (GitHub mailt dat; door te sturen naar Outlook):
1. Wijzigingen in de reisadviezen van de overheden (kleur of gebied), alle landen.
2. Per land: nieuwe rampen-, aardbevings- en uitbraakmeldingen en nieuwe nieuwskoppen.
   Eerst de prioriteitslanden (laag 1 uit de lijst van de eigenaar), daarna alle andere landen.
Geen onderscheid naar kleur. Alleen wat sinds 24 uur voor het eerst gezien is; koppen letterlijk, met link.

Wat al gezien is, staat in geschiedenis.json op de site (meegenomen van ronde naar ronde).
"""

from __future__ import annotations

import json
import re
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from .countries import naam
from html import escape

from .regios import REGIOS, opties as regio_opties, regios_van

# Laag 1: veel Nederlandse reizigers én risico (lijst eigenaar, 'Nieuwsbronnen veiligheidsmonitor', 01-12-2026).
LAAG1 = ["TR", "EG", "MA", "MX", "TH", "ID", "US", "IL", "LB", "JO", "ZA", "KE", "TZ", "CW", "AW", "BQ", "SX", "DO", "AE"]
BEWAAR_DAGEN = 14
VENSTER = timedelta(hours=24)
TERUG_DAGEN = 7  # dagen terug te kijken op het bord (keuzelijst 'Dag')
SITE = "https://mvdb-123.github.io/reisadvies-checker/"
EIGENAAR = "MvdB-123"  # GitHub-account dat de melding per mail krijgt


def _sleutel(s) -> str:
    return f"{s.bron}|{s.url}"


def begin_venster(gezien: dict[str, str], nu: datetime) -> datetime:
    """Begin van de melding: 24 uur terug. Is er rond dat moment (binnen 1 uur) een ronde geweest, dan begint het
    venster ná die ronde: wat die ronde vond, stond al in de melding van gisteren. Zonder dit kwam een kop twee
    dagen achter elkaar, omdat de ronde van vandaag een paar seconden eerder startte (fout gevonden 04-12-2026).
    De rondes zijn af te lezen aan de vondsttijden in 'gezien' (elke ronde schrijft haar eigen starttijd)."""
    grens = nu - VENSTER
    rondes = {datetime.fromisoformat(t) for t in gezien.values()}
    dichtbij = [r for r in rondes if abs(r - grens) <= timedelta(hours=1) and r < nu]
    return min(dichtbij, key=lambda r: abs(r - grens)) if dichtbij else grens - timedelta(microseconds=1)


def werk_bij(vorige: dict, nu: datetime, signalen_per_land: dict[str, dict], gewijzigd: list[dict]) -> dict:
    """Nieuwe geschiedenis: {'gezien': {sleutel: iso-tijd}, 'wijzigingen': [{tijd, iso, naam, regels}]}."""
    grens = nu - timedelta(days=BEWAAR_DAGEN)
    gezien = {k: t for k, t in (vorige.get("gezien") or {}).items() if datetime.fromisoformat(t) >= grens}
    # Allereerste ronde: alles wat er nu staat geldt als al gezien, anders wordt de eerste melding enorm.
    eerst = (nu - timedelta(days=2)).isoformat() if not vorige.get("gezien") else nu.isoformat()
    for sig in signalen_per_land.values():
        for s in [*sig["items"], *sig["nieuws"]]:
            gezien.setdefault(_sleutel(s), eerst)
            for _, url, _ in getattr(s, "ook", []):
                gezien.setdefault(f"{s.bron}|{url}", eerst)
    wijz = [w for w in (vorige.get("wijzigingen") or []) if datetime.fromisoformat(w["tijd"]) >= grens]
    wijz += [{"tijd": nu.isoformat(), **w} for w in gewijzigd]
    return {"gezien": gezien, "wijzigingen": wijz, "meldingen": vorige.get("meldingen") or {}}


HERKEND = {"letterlijk", "afgeleid", "geen kleur"}
_ERNST = {"groen": 1, "geel": 2, "oranje": 3, "rood": 4}


def controle(vorige_rijen: list[dict], rijen: list[dict], extra: list[str] | None = None) -> list[str]:
    """Automatische controle van de tool zelf (afspraak eigenaar 01-12-2026), als regels voor de melding."""
    from .sources import BRONNEN

    uit: list[str] = list(extra or [])
    oud = {r["iso"]: r for r in vorige_rijen}
    # 1. Een bron die plotseling veel minder landen herkent dan de vorige ronde (site verbouwd?).
    for sleutel, bron in BRONNEN.items():
        nu_n = sum(1 for r in rijen if r["bronnen"].get(sleutel, {}).get("stand") in HERKEND)
        toen = sum(1 for r in vorige_rijen if r["bronnen"].get(sleutel, {}).get("stand") in HERKEND)
        if toen >= 20 and nu_n < 0.8 * toen:
            uit.append(f"⚠ **{bron.naam}**: {nu_n} landen herkend, vorige ronde {toen}. Mogelijk is de site veranderd.")
    # 2. Kleur veranderd terwijl de overheid haar advies niet aanpaste (dan ligt het aan de tool).
    for r in rijen:
        v = oud.get(r["iso"])
        if not v:
            continue
        for sleutel, b in r["bronnen"].items():
            a = v["bronnen"].get(sleutel)
            if (a and a.get("stand") in HERKEND and b.get("stand") in HERKEND and a.get("kleur") != b.get("kleur")
                    and a.get("gewijzigd") == b.get("gewijzigd")):
                uit.append(f"⚠ {r['naam']}, {BRONNEN[sleutel].naam}: kleur {a.get('kleur') or 'geen'} → "
                           f"{b.get('kleur') or 'geen'} zonder wijzigingsdatum van de overheid. Controleren.")
    # 3. Twee of meer kleuren verschil met Nederland (landelijk): eerst de moeite van nakijken waard.
    groot = []
    for r in rijen:
        nl = r.get("nl")
        for sleutel, b in r["bronnen"].items():
            if sleutel != "nl" and nl and b.get("kleur") and abs(_ERNST[b["kleur"]] - _ERNST[nl]) >= 2:
                groot.append(f"{r['naam']} ({BRONNEN[sleutel].kort}: {b['kleur']}, NL: {nl})")
    if groot:
        uit.append("Twee of meer kleuren verschil met Nederland: " + "; ".join(groot) + ".")
    return uit


def tekst(geschiedenis: dict, nu: datetime, signalen_per_land: dict[str, dict], vertaal=None,
          controle_regels: list[str] | None = None, sinds: datetime | None = None) -> tuple[str, str, int]:
    """(titel, markdown, aantal) van de melding over de laatste 24 uur (of vanaf `sinds`, zie na_de_mail)."""
    from .signalen import _vermelding, noemt_land

    gezien = geschiedenis["gezien"]
    sinds = sinds or begin_venster(gezien, nu)

    def nieuw(s) -> bool:
        # Voor het eerst gezien in de laatste 24 uur én zelf niet ouder dan 2 dagen: een oud bericht dat
        # pas nu opduikt (bv. een nieuwe bron), hoort niet in de melding van vandaag.
        # Een samengevoegd bericht (zelfde voorval bij meerdere media) is alleen nieuw als geen van de
        # versies al eerder gezien was; anders komt een oud verhaal terug zodra één medium er later over schrijft.
        sleutels = [_sleutel(s), *(f"{s.bron}|{url}" for _, url, _ in getattr(s, "ook", []))]
        tijden = [gezien.get(k) for k in sleutels]
        return (all(t is not None and datetime.fromisoformat(t) > sinds for t in tijden)
                and s.datum >= nu - timedelta(days=2))

    lokaal = nu.astimezone(ZoneInfo("Europe/Amsterdam"))
    titel = f"Signalen reisadviezen {lokaal:%d-%m-%Y}"
    regels: list[str] = [
        f"**Bekijk het actuele overzicht op de site:** {SITE}melding.html",
        "",
        # 'Gevonden': het moment dat de tool het bericht zag; de tijd bij een kop is de publicatietijd (03-12-2026).
        f"Gevonden sinds {sinds.astimezone(ZoneInfo('Europe/Amsterdam')):%d-%m-%Y %H:%M}. "
        f"De tijd bij een kop is het moment van publicatie. "
        f"Koppen letterlijk uit de bron, met Nederlandse machinevertaling (🇳🇱); de tool beoordeelt niets. "
        f"Overzicht: {SITE}",
        "",
    ]
    aantal = 0

    wijz = [w for w in geschiedenis["wijzigingen"] if datetime.fromisoformat(w["tijd"]) > sinds]
    regels.append("## Wijzigingen in reisadviezen van andere overheden")
    if wijz:
        for w in wijz:
            aantal += 1
            regels.append(f"- **[{w['naam']}]({SITE}landen/{w['iso']}.html)**: " + "; ".join(w["regels"]))
    else:
        regels.append("- Geen.")
    regels.append("")

    vertaal = vertaal or (lambda taal, t: None)

    def nl(s) -> str:
        """Nederlandse vertaling (DeepL, vooraf gemaakt) van kop en korte tekst, achter de regel."""
        uit = ""
        if (v := vertaal(getattr(s, "taal", "en"), s.kop)):
            uit += f"<br>🇳🇱 _{v}_"
        if s.tekst:
            v = vertaal("en", s.tekst)
            uit += f"<br>_{v}_" if v else f"<br>_“{s.tekst}”_"
        return uit

    vandaag = lokaal.date()

    def wanneer(s) -> str:
        d = s.datum.astimezone(ZoneInfo("Europe/Amsterdam"))
        return f"**🆕 vandaag {d:%H:%M}**" if d.date() == vandaag else f"{d:%d-%m %H:%M}"

    # Hetzelfde bericht bij meerdere landen (03-12-2026, ronde 2): één keer volledig, bij het gebeurtenisland
    # (ook als dat land het bericht zelf niet had, bv. 'detained in Congo'); bij de andere landen één korte regel
    # "zie <land>" die niet meetelt. Zelfde bericht = zelfde URL (ook in "Ook bij") of dezelfde onderscheidende
    # woorden (zie signalen.bundel).
    zie, verhuisd, extra_ook, verborgen = verdeel(
        {iso: [s for s in sig["nieuws"] if nieuw(s)] for iso, sig in signalen_per_land.items()})

    def nieuws_regel(s) -> str:
        ook = ", ".join(f"[{b}]({u})" for b, u, _ in s.ook_media())
        return f"    - {wanneer(s)} · {s.ernst}: [{s.kop}]({s.url})" + nl(s) + (f"<br>Ook bij: {ook}" if ook else "")

    def land_blok(iso: str) -> list[str]:
        sig = signalen_per_land.get(iso)
        if not sig:
            return []
        uit = []
        for s in sig["items"]:
            if nieuw(s):
                uit.append(f"    - {wanneer(s)} · "
                           f"{ {'gdacs': 'GDACS', 'usgs': 'USGS', 'who': 'WHO', 'meteoalarm': 'Meteoalarm', 'weerdienst': 'Weerdienst'}[s.bron] }"
                           f"{' · ' + s.ernst if s.ernst else ''}: [{s.kop}]({s.url})" + nl(s))
        volledig, verwijzing = [], {}
        for s in sig["nieuws"]:
            if (iso, s.url) in zie:
                # Eén verwijzing per voorval (de nieuwste eigen kop): tijd, medium en kop van dit land, met
                # "-> Zie <land>" naar waar het voorval volledig staat (verzoek eigenaar 03-12-2026).
                ander, kop = zie[(iso, s.url)]
                if not (noemt_land(iso, s.kop, afkorting=True) or _vermelding(iso, s.kop)[0]):
                    continue  # ronde 4: alleen een verwijzing als de eigen kop dit land noemt
                regel = (f"    - {wanneer(s)} · {s.ernst}: {s.kop} -> Zie "
                         f"[{naam(ander, 'nl')}]({SITE}landen/{ander}.html)")
                if (ander, kop) not in verwijzing or s.datum > verwijzing[(ander, kop)][0]:
                    verwijzing[(ander, kop)] = (s.datum, regel)
            elif (iso, s.url) in verborgen:
                continue  # zelfde voorval als een andere kop van dit land: staat daar onder "Ook bij"
            elif nieuw(s):
                if (iso, s.url) in extra_ook:
                    s = replace(s, ook=[*s.ook, *extra_ook[(iso, s.url)]])
                volledig.append((s.datum, nieuws_regel(s)))
        # De eigen berichten zijn al maximaal 5 voorvallen (signalen.MAX_NIEUWS). Berichten die hierheen verplaatst
        # zijn (gebeurtenisland), komen erbij: anders zou een verplaatst bericht nergens meer volledig staan.
        volledig += [(s.datum, nieuws_regel(s)) for s in verhuisd.get(iso, [])]
        uit += [r for _, r in sorted(volledig + list(verwijzing.values()), key=lambda x: x[0], reverse=True)]
        if not uit:
            return []
        return [f"- **[{naam(iso, 'nl')}]({SITE}landen/{iso}.html)**", *uit]

    # Prioriteitslanden apart, daarna de overige landen per regio (zelfde indeling als op de startpagina).
    regels.append("## Prio-landen")
    blokken = [b for iso in LAAG1 if iso in signalen_per_land for b in land_blok(iso)]
    aantal += sum(map(_telt, blokken))
    regels += blokken or ["- Geen nieuwe meldingen of nieuws."]
    regels.append("")
    regels.append("## Overige landen, per regio")
    overig = [i for i in signalen_per_land if i not in LAAG1]
    iets = False
    for sleutel, (regio_naam, _) in REGIOS.items():
        landen = sorted((i for i in overig if regios_van(i)[0] == sleutel), key=lambda i: naam(i, "nl"))
        blokken = [b for iso in landen for b in land_blok(iso)]
        if blokken:
            iets = True
            aantal += sum(map(_telt, blokken))
            regels += [f"### {regio_naam}", *blokken, ""]
    rest = sorted((i for i in overig if regios_van(i)[0] == "overig"), key=lambda i: naam(i, "nl"))
    blokken = [b for iso in rest for b in land_blok(iso)]
    if blokken:
        iets = True
        aantal += sum(map(_telt, blokken))
        regels += ["### Overig", *blokken, ""]
    if not iets:
        regels += ["- Geen nieuwe meldingen of nieuws.", ""]
    if controle_regels is not None:
        regels.append("## Controle van de tool")
        regels += [f"- {c}" for c in controle_regels] or ["- Geen bijzonderheden."]
        regels.append("")
    regels.append("_Waarop de selectie is gebaseerd (bronnen, trefwoorden en landnamen): "
                  "https://github.com/MvdB-123/reisadvies-checker/blob/main/docs/trefwoorden.md_")
    regels.append("")
    regels.append("_Selectie automatisch op bron en trefwoord: er kan ruis in staan en iets ontbreken. "
                  "Geen melding betekent niet \"geen risico\"._")
    return titel, "\n".join(regels), aantal


ZIE = " -> Zie ["


def _telt(regel: str) -> bool:
    """Telt deze regel mee als bericht? Verwijzingen ('-> Zie <land>') niet."""
    return regel.startswith("    - ") and ZIE not in regel


# Ronde 3: soorten ramp (signalen.RAMP_SOORTEN) die fysiek meerdere landen raken.
_FYSIEK = ("weer", "beving", "vulkaan", "brand")
_VERZAMELKOP = re.compile(r"\btop \d+ (news|stories|headlines)\b|\bnews (roundup|round-up|digest|wrap)\b"
                          r"|\b(morning|evening|daily) (briefing|recap)\b", re.IGNORECASE)


def verdeel(nieuw_per_land: dict[str, list]) -> tuple[dict, dict[str, list], dict, set]:
    """Berichten die over hetzelfde gaan maar bij meerdere landen staan (zelfde URL, ook in "Ook bij", of de
    woordregel uit signalen.bundel), en berichten die bij een ander land horen dan waar ze staan.

    Geeft ({(land, url): (gebeurtenisland, getoonde kop)} voor de "zie"-regels, {gebeurtenisland: [berichten]}
    voor berichten die volledig getoond worden bij een land dat ze zelf niet had, en {(land, url): [(medium,
    url, kop)]}: koppen van andere landen die onder "Ook bij" van de getoonde kop komen), en de berichten die
    verborgen worden omdat een andere kop van hetzelfde land en voorval al volledig staat."""
    from .signalen import (MIN_ONDERSCHEIDEND_LANDEN, _vermelding, _voeg_samen_op_woorden, alle_landwoorden,
                           _RAMP_PATROON, gebeurtenisland, kies_hoofd, onderscheidend, trefwoord_stammen)

    leden = [(iso, s) for iso, lijst in nieuw_per_land.items() for s in lijst]
    # Groepen: eerst op URL, daarna op onderscheidende woorden (zonder land- en bijvoeglijke namen, minstens 3).
    ouder = list(range(len(leden)))

    def wortel(x: int) -> int:
        while ouder[x] != x:
            ouder[x] = ouder[ouder[x]]
            x = ouder[x]
        return x

    eerst: dict[str, int] = {}
    # 14-12-2026: dezelfde kop (artikel opnieuw geplaatst onder een andere URL) telt als dezelfde URL; zo stond
    # 'Six Colombian soldiers killed in attack near Venezuelan border' 2 keer bij Colombia (ook via Venezuela).
    from .countries import normaliseer
    for n, (_, s) in enumerate(leden):
        for u in {s.url, *(u for _, u, _ in getattr(s, "ook", [])), "kop:" + normaliseer(s.kop),
                  *("kop:" + normaliseer(k) for _, _, k in getattr(s, "ook", []))}:
            if u in eerst:
                ouder[wortel(n)] = wortel(eerst[u])
            else:
                eerst[u] = n
    per_wortel: dict[int, list[int]] = {}
    for n in range(len(leden)):
        per_wortel.setdefault(wortel(n), []).append(n)
    # Per kop van een bericht (ook die onder "Ook bij") de onderscheidende woorden, zonder land- en bijvoeglijke
    # namen en zonder trefwoorden ('storm', 'floods': de storm in Gaza is niet die in Californië).
    landwoorden = alle_landwoorden() | trefwoord_stammen()
    kern = [[onderscheidend(k, landwoorden) for k in [s.kop, *(x[2] for x in s.ook)] if k] for _, s in leden]
    groepen = _voeg_samen_op_woorden(list(per_wortel.values()), [s for _, s in leden], kern, MIN_ONDERSCHEIDEND_LANDEN)

    zie: dict[tuple[str, str], tuple[str, str]] = {}
    verhuisd: dict[str, list] = {}
    extra_ook: dict[tuple[str, str], list] = {}
    verborgen: set[tuple[str, str]] = set()
    alle_landen = list(nieuw_per_land)
    for g in groepen:
        houders = list(dict.fromkeys(leden[n][0] for n in g))
        koppen = list(dict.fromkeys(k for n in g for k in [leden[n][1].kop, *(x[2] for x in leden[n][1].ook)]))
        genoemd = [i for i in alle_landen if i not in houders and any(_vermelding(i, k)[0] for k in koppen)]
        hoofd = gebeurtenisland(koppen, houders, genoemd)
        # Ronde 3: een storm, overstroming, aardbeving e.d. die in meer landen huishoudt, staat volledig bij elk
        # land dat als plaats in een kop staat (niet alleen als 'from <land>' of bijvoeglijk).
        fysiek = any(_RAMP_PATROON[k].search(kop) for kop in koppen for k in _FYSIEK)
        ook_volledig = {i for i in houders if fysiek and max(_vermelding(i, k)[0] for k in koppen) >= 2}
        # 15-12-2026 (verzoek eigenaar): een nieuwsoverzicht ('Today's Top 3 News: Serbia Factory Explosions, Bali
        # Braces for Extreme Weather') gaat over meer voorvallen: volledig bij elk land dat erin genoemd wordt.
        verzameling = any(_VERZAMELKOP.search(k) for k in koppen)
        if verzameling:
            ook_volledig |= {i for i in houders if any(_vermelding(i, k)[0] >= 2 for k in koppen)}
        bij_hoofd = [leden[n][1] for n in g if leden[n][0] == hoofd]
        getoond = kies_hoofd(bij_hoofd or [leden[n][1] for n in g])
        # De koppen van de andere landen komen onder "Ook bij" van de getoonde kop (met hun medium), zodat
        # een "zie"-regel altijd naar iets zichtbaars wijst.
        erbij = [(s.ernst, s.url, s.kop) for n in g for s in [leden[n][1]]
                 if s is not getoond and leden[n][0] != hoofd and leden[n][0] not in ook_volledig]
        # 14-12-2026: een tweede kop van hetzelfde voorval bij het gebeurtenisland zelf komt ook onder "Ook bij".
        for n in g:
            iso, s = leden[n]
            if iso == hoofd and s is not getoond and hoofd in houders:
                verborgen.add((iso, s.url))
                erbij.append((s.ernst, s.url, s.kop))
        if verzameling:
            for i in genoemd:
                if i != hoofd and any(_vermelding(i, k)[0] >= 2 for k in koppen):
                    verhuisd.setdefault(i, []).append(getoond)
        if hoofd not in houders:
            verhuisd.setdefault(hoofd, []).append(replace(getoond, ook=[*getoond.ook, *erbij]))
        elif erbij:
            extra_ook[(hoofd, getoond.url)] = erbij
        for n in g:
            iso, s = leden[n]
            if iso != hoofd and iso not in ook_volledig:
                zie[(iso, s.url)] = (hoofd, getoond.kop)
    return zie, verhuisd, extra_ook, verborgen


def lees(pad: Path | None) -> dict:
    if pad and pad.exists():
        try:
            return json.loads(pad.read_text(encoding="utf-8"))
        except ValueError:
            pass
    return {}


MAX_TEKENS = 60_000  # een GitHub-issue mag ruim 65.000 tekens


def paginas(uit: Path, geschiedenis: dict) -> None:
    """melding.html: de nieuwste melding op een vast adres, in de stijl van de tool."""
    import markdown

    from .report import _env

    lijst = sorted((geschiedenis.get("meldingen") or {}).items(), reverse=True)
    if not lijst:
        return
    sjabloon = _env().get_template("melding.html")

    def html_van(m: dict) -> str:
        t = "\n".join(r for r in m["md"].split("\n") if not r.startswith("**Bekijk het actuele overzicht op de site:**"))
        t = t.replace(f" Overzicht: {SITE}", "")  # op de site zelf overbodig (kruimelpad en wereldbol)
        html = markdown.markdown(t.replace("cc @" + EIGENAAR, ""))
        html = _zie_op_deze_pagina(_met_filtergegevens(html))
        if m.get("na"):
            # Eigen ankers (na-land-XX): een land kan ook in de melding van de ochtend staan.
            na = _zie_op_deze_pagina(_met_filtergegevens(markdown.markdown(m["na"])))
            na = na.replace(' id="land-', ' id="na-land-').replace('href="#land-', 'href="#na-land-')
            html = html.replace("<h2>", na + "\n<h2>", 1) if "<h2>" in html else na + html
        # Windows toont de vlag-emoji als 'NL': op de site een klein vlaggetje van CSS, vertaling subtiel eronder.
        return html.replace("🇳🇱", '<span class="vlag-nl" title="Nederlandse machinevertaling"></span>')

    # Terugkijken (verzoek eigenaar 04-12-2026, bv. op maandag na het weekend): keuzelijst 'Dag' met de meldingen
    # van de laatste 7 dagen. Per dag de dagelijkse melding van 8:00 (zie schrijf); vandaag op melding.html.
    dagen = lijst[:TERUG_DAGEN]
    weekdag = ["ma", "di", "wo", "do", "vr", "za", "zo"]

    def label(d: str) -> str:
        dt = datetime.fromisoformat(d)
        return f"{weekdag[dt.weekday()]} {dt:%d-%m}" + (" (nieuwste)" if d == dagen[0][0] else "")

    (uit / "meldingen").mkdir(parents=True, exist_ok=True)
    for i, (d, m) in enumerate(dagen):
        hier = "" if i == 0 else "../"
        keuze = [(label(x), f"{hier}melding.html" if j == 0 else f"{'' if i else 'meldingen/'}{x}.html", j == i)
                 for j, (x, _) in enumerate(dagen)]
        pagina = sjabloon.render(titel=m["titel"], inhoud=html_van(m), thuis=hier or "./", fonts=f"{hier}fonts/",
                                 dagen=keuze, regio_opties=regio_opties())
        (uit / ("melding.html" if i == 0 else f"meldingen/{d}.html")).write_text(pagina, encoding="utf-8")


def _met_filtergegevens(html: str) -> str:
    """Elk landblok (<li> met een link naar de landpagina) krijgt regio en zoeknamen, voor het filter."""
    import re

    def vervang(m: re.Match) -> str:
        iso = m.group(1)
        zoek = " ".join(dict.fromkeys([naam(iso, "nl"), naam(iso, "en"), iso])).lower()
        return f'<li data-regio="{" ".join(regios_van(iso))}" data-zoek="{escape(zoek)}">'

    return re.sub(r'<li>(?=\s*<strong><a href="[^"]*landen/([A-Z-]+)\.html")', vervang, html)


def _zie_op_deze_pagina(html: str) -> str:
    """'-> Zie <land>' springt naar dat land op deze pagina; daar staat het voorval, niet op de landpagina
    (verzoek eigenaar 07-12-2026). Het land krijgt een anker op zijn laatste blok (het nieuws; wijzigingen staan
    erboven). Staat het land niet op de pagina, dan blijft de link naar de landpagina."""
    import re

    blokken = list(re.finditer(r'<li( data-regio="[^"]*" data-zoek="[^"]*")?>(?=\s*<strong><a href="[^"]*landen/([A-Z-]+)\.html")',
                               html))
    laatste = {m.group(2): m for m in blokken}
    for iso, m in sorted(laatste.items(), key=lambda x: -x[1].start()):
        html = html[:m.start()] + m.group(0)[:-1] + f' id="land-{iso}">' + html[m.end():]
    return re.sub(r'(-&gt; Zie <a href=")[^"]*landen/([A-Z-]+)\.html"',
                  lambda z: f'{z.group(1)}#land-{z.group(2)}"' if z.group(2) in laatste else z.group(0), html)


def voor_mail(md: str) -> str:
    """Versie voor de GitHub-issue (max. ~65.000 tekens). Te lang? Stap voor stap korter, en het blok
    'Controle van de tool' blijft altijd staan:
    1. de (lange) Google-links wijzen naar de pagina 'Signalen van vandaag', waar de directe link staat;
    2. 'Ook bij' zonder links (alleen de namen van de media);
    3. pas dan de laatste landen weglaten, met verwijzing naar de pagina."""
    import re

    if len(md) <= MAX_TEKENS:
        return md
    md = re.sub(r"\(https://news\.google\.com/[^)\s]+\)", f"({SITE}melding.html)", md)
    if len(md) > MAX_TEKENS:
        md = re.sub(r"<br>Ook bij: [^\n]*", lambda m: re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", m.group(0)), md)
    if len(md) > MAX_TEKENS:  # uiterste noodgreep: landen weglaten, de controle onderaan blijft staan
        kop = "\n## Controle van de tool"
        romp, staart = (md.split(kop, 1) + [""])[:2] if kop in md else (md, None)
        staart = kop + staart if staart is not None else ""
        noot = f"\n\n_… de rest staat op {SITE}melding.html_\n"
        romp = romp[: MAX_TEKENS - len(staart) - len(noot)].rsplit("\n", 1)[0]
        md = romp + noot + staart
    return md


def _kop_van(regel: str) -> str:
    """De kop met de tekens eromheen, uit een nieuwsregel: ': [kop](' of ': kop -> Zie ['."""
    if ZIE in regel:
        return regel.split(ZIE)[0].split(": ", 1)[-1]
    return regel.split(": [", 1)[-1].split("](", 1)[0]


def na_de_mail(geschiedenis: dict, nu: datetime, signalen_per_land: dict[str, dict], vertaal=None) -> str | None:
    """Markdown voor het blok 'Na de mail' op het bord: wat er sinds de mail van vandaag gevonden is.
    None als er vandaag nog geen mail was. Op akkoord van de eigenaar (28-12-2026, de aanval op Cuba kwam een
    uur na de mail). De mail en de rest van het bord veranderen niet."""
    lokaal = nu.astimezone(ZoneInfo("Europe/Amsterdam"))
    mail = (geschiedenis.get("meldingen") or {}).get(lokaal.date().isoformat())
    if not mail or not mail.get("dagelijks"):
        return None
    sinds = (datetime.fromisoformat(mail["tijd"]) if mail.get("tijd")
             else lokaal.replace(hour=8, minute=0, second=0, microsecond=0))
    _, md, _ = tekst(geschiedenis, nu, signalen_per_land, vertaal, sinds=sinds)
    wijzigingen, nieuws = [], []
    doel = None
    for r in md.split("\n"):
        if r.startswith("## "):
            doel = wijzigingen if r.startswith("## Wijzigingen") else nieuws
        elif doel is not None and (r.startswith("- **[") or r.startswith("    - ")):
            # Dezelfde kop kan met een andere link terugkomen (Google-link of directe link): stond hij al in de
            # mail, dan niet nog eens.
            if r.startswith("    - ") and _kop_van(r) in mail["md"]:
                continue
            doel.append(r)
    nieuws = [r for i, r in enumerate(nieuws) if r.startswith("    - ") or nieuws[i + 1:i + 2] and nieuws[i + 1].startswith("    - ")]
    regels = [f"## Na de mail (bijgewerkt om {lokaal:%H:%M})"]
    if wijzigingen:
        regels += ["### Wijzigingen in reisadviezen", *wijzigingen, ""]
    if nieuws:
        regels += ["### Meldingen en nieuws", *nieuws, ""]
    if not (wijzigingen or nieuws):
        regels += ["- Niets nieuws gevonden sinds de mail.", ""]
    regels.append("_Hieronder staat de melding van de ochtend, gelijk aan de mail._")
    return "\n".join(regels)


def schrijf(uit: Path, geschiedenis: dict, titel: str, md: str, nu: datetime | None = None,
            dagelijks: bool = False, na: str | None = None) -> None:
    nu = nu or datetime.now(UTC)
    dag = nu.astimezone(ZoneInfo("Europe/Amsterdam")).date()
    grens = (dag - timedelta(days=BEWAAR_DAGEN)).isoformat()
    meldingen = {d: m for d, m in (geschiedenis.get("meldingen") or {}).items() if d >= grens}
    # Per dag blijft de dagelijkse melding (8:00) staan; een losse ronde later die dag overschrijft hem niet,
    # zodat het bord van die dag gelijk is aan de mail. Zonder dagelijkse melding: de laatste ronde.
    if dagelijks or not meldingen.get(dag.isoformat(), {}).get("dagelijks"):
        meldingen[dag.isoformat()] = {"titel": titel, "md": md, "dagelijks": dagelijks, "tijd": nu.isoformat()}
    elif na:
        # Een latere ronde: het bord houdt de mail en krijgt daarboven het blok 'Na de mail'.
        meldingen[dag.isoformat()] = {**meldingen[dag.isoformat()], "na": na}
    geschiedenis["meldingen"] = meldingen
    paginas(uit, geschiedenis)
    (uit / "geschiedenis.json").write_text(json.dumps(geschiedenis, ensure_ascii=False), encoding="utf-8")
    (uit / "melding.md").write_text(voor_mail(md), encoding="utf-8")
    (uit / "melding-titel.txt").write_text(titel, encoding="utf-8")


__all__ = ["LAAG1", "werk_bij", "tekst", "lees", "schrijf", "UTC"]
