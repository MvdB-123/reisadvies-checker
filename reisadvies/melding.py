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
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from .countries import naam
from .regios import REGIOS, regios_van

# Laag 1: veel Nederlandse reizigers én risico (lijst eigenaar, 'Nieuwsbronnen veiligheidsmonitor', 01-12-2026).
LAAG1 = ["TR", "EG", "MA", "MX", "TH", "ID", "US", "IL", "LB", "JO", "ZA", "KE", "TZ", "CW", "AW", "BQ", "SX", "DO", "AE"]
BEWAAR_DAGEN = 14
VENSTER = timedelta(hours=24)
SITE = "https://mvdb-123.github.io/reisadvies-checker/"
EIGENAAR = "MvdB-123"  # GitHub-account dat de melding per mail krijgt


def _sleutel(s) -> str:
    return f"{s.bron}|{s.url}"


def werk_bij(vorige: dict, nu: datetime, signalen_per_land: dict[str, dict], gewijzigd: list[dict]) -> dict:
    """Nieuwe geschiedenis: {'gezien': {sleutel: iso-tijd}, 'wijzigingen': [{tijd, iso, naam, regels}]}."""
    grens = nu - timedelta(days=BEWAAR_DAGEN)
    gezien = {k: t for k, t in (vorige.get("gezien") or {}).items() if datetime.fromisoformat(t) >= grens}
    # Allereerste ronde: alles wat er nu staat geldt als al gezien, anders wordt de eerste melding enorm.
    eerst = (nu - timedelta(days=2)).isoformat() if not vorige.get("gezien") else nu.isoformat()
    for sig in signalen_per_land.values():
        for s in [*sig["items"], *sig["nieuws"]]:
            gezien.setdefault(_sleutel(s), eerst)
    wijz = [w for w in (vorige.get("wijzigingen") or []) if datetime.fromisoformat(w["tijd"]) >= grens]
    wijz += [{"tijd": nu.isoformat(), **w} for w in gewijzigd]
    return {"gezien": gezien, "wijzigingen": wijz}


def tekst(geschiedenis: dict, nu: datetime, signalen_per_land: dict[str, dict], vertaal=None) -> tuple[str, str, int]:
    """(titel, markdown, aantal) van de melding over de laatste 24 uur."""
    sinds = nu - VENSTER
    gezien = geschiedenis["gezien"]

    def nieuw(s) -> bool:
        t = gezien.get(_sleutel(s))
        return t is not None and datetime.fromisoformat(t) >= sinds

    lokaal = nu.astimezone(ZoneInfo("Europe/Amsterdam"))
    titel = f"Signalen reisadviezen {lokaal:%d-%m-%Y}"
    regels: list[str] = [
        f"Nieuw sinds {sinds.astimezone(ZoneInfo('Europe/Amsterdam')):%d-%m-%Y %H:%M}. "
        f"Koppen letterlijk uit de bron, met Nederlandse machinevertaling (🇳🇱); de tool beoordeelt niets. "
        f"Overzicht: {SITE}",
        "",
    ]
    aantal = 0

    wijz = [w for w in geschiedenis["wijzigingen"] if datetime.fromisoformat(w["tijd"]) >= sinds]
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
        if (v := vertaal("en", s.kop)):
            uit += f"<br>🇳🇱 _{v}_"
        if s.tekst:
            v = vertaal("en", s.tekst)
            uit += f"<br>_{v}_" if v else f"<br>_“{s.tekst}”_"
        return uit

    def land_blok(iso: str) -> list[str]:
        sig = signalen_per_land.get(iso)
        if not sig:
            return []
        uit = []
        for s in sig["items"]:
            if nieuw(s):
                uit.append(f"    - {s.datum.astimezone(ZoneInfo('Europe/Amsterdam')):%d-%m %H:%M} · "
                           f"{ {'gdacs': 'GDACS', 'usgs': 'USGS', 'who': 'WHO'}[s.bron] }"
                           f"{' · ' + s.ernst if s.ernst else ''}: [{s.kop}]({s.url})" + nl(s))
        for s in sig["nieuws"]:
            if nieuw(s):
                uit.append(f"    - {s.datum.astimezone(ZoneInfo('Europe/Amsterdam')):%d-%m %H:%M} · {s.ernst}: [{s.kop}]({s.url})" + nl(s))
        if not uit:
            return []
        return [f"- **[{naam(iso, 'nl')}]({SITE}landen/{iso}.html)**", *uit]

    # Prioriteitslanden apart, daarna de overige landen per regio (zelfde indeling als op de startpagina).
    regels.append("## Prio-landen")
    blokken = [b for iso in LAAG1 if iso in signalen_per_land for b in land_blok(iso)]
    aantal += sum(1 for b in blokken if b.startswith("    - "))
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
            aantal += sum(1 for b in blokken if b.startswith("    - "))
            regels += [f"### {regio_naam}", *blokken, ""]
    rest = sorted((i for i in overig if regios_van(i)[0] == "overig"), key=lambda i: naam(i, "nl"))
    blokken = [b for iso in rest for b in land_blok(iso)]
    if blokken:
        iets = True
        aantal += sum(1 for b in blokken if b.startswith("    - "))
        regels += ["### Overig", *blokken, ""]
    if not iets:
        regels += ["- Geen nieuwe meldingen of nieuws.", ""]
    regels.append("_Selectie automatisch op bron en trefwoord: er kan ruis in staan en iets ontbreken. "
                  "Geen melding betekent niet \"geen risico\"._")
    # De eigenaar noemen, zodat GitHub de melding altijd mailt (ongeacht de volginstelling van de repo).
    regels.append("")
    regels.append(f"cc @{EIGENAAR}")
    return titel, "\n".join(regels), aantal


def lees(pad: Path | None) -> dict:
    if pad and pad.exists():
        try:
            return json.loads(pad.read_text(encoding="utf-8"))
        except ValueError:
            pass
    return {}


MAX_TEKENS = 60_000  # een GitHub-issue mag ruim 65.000 tekens


def schrijf(uit: Path, geschiedenis: dict, titel: str, md: str) -> None:
    if len(md) > MAX_TEKENS:
        md = md[:MAX_TEKENS].rsplit("\n", 1)[0] + f"\n\n_… ingekort; zie de landpagina's op {SITE}_"
    (uit / "geschiedenis.json").write_text(json.dumps(geschiedenis, ensure_ascii=False), encoding="utf-8")
    (uit / "melding.md").write_text(md, encoding="utf-8")
    (uit / "melding-titel.txt").write_text(titel, encoding="utf-8")


__all__ = ["LAAG1", "werk_bij", "tekst", "lees", "schrijf", "UTC"]
