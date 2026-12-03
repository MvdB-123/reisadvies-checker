"""Een eerdere dagelijkse melding opnieuw maken met de huidige regels (zelfde invoer, nieuwe filters).

    python scripts/herspeel_melding.py melding.md [--uit nieuw.md]

melding.md: de markdown van een melding (uit geschiedenis.json op de site of uit het issue). Elke nieuwskop
gaat opnieuw door de filters (landnaam, uitsluitingen), wordt per land opnieuw samengevoegd en de melding wordt
opnieuw opgebouwd ("zie <land>", gebeurtenisland). De koppen in "Ook bij" kent de melding niet (alleen het medium
en de link); die gaan als bijlage mee. Uitvoer: aantallen vóór en na, en de koppen die wegvallen.
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reisadvies import melding  # noqa: E402
from reisadvies.signalen import Signaal, bundel, noemt_land  # noqa: E402
from reisadvies.trefwoorden import reden_uitgesloten  # noqa: E402

AMS = ZoneInfo("Europe/Amsterdam")
LAND = re.compile(r"- \*\*\[[^\]]+\]\([^)]*landen/([A-Z-]+)\.html\)")
# Verwijzing (vanaf 03-12-2026): "    - 02-12 07:09 · Medium: kop -> Zie [Land](…/landen/XX.html)".
ZIE_REGEL = re.compile(r"    - (?:\*\*)?(🆕 vandaag (\d\d:\d\d)|(\d\d)-(\d\d) (\d\d:\d\d))(?:\*\*)? · ([^:]+): (.*) -> Zie \[")
REGEL = re.compile(r"    - (?:\*\*)?(🆕 vandaag (\d\d:\d\d)|(\d\d)-(\d\d) (\d\d:\d\d))(?:\*\*)? · ([^:]+): \[(.*?)\]\((\S+?)\)(.*)")


def _datum(m: re.Match, nu: datetime) -> datetime:
    if m.group(2):
        uur, minuut = map(int, m.group(2).split(":"))
        return nu.astimezone(AMS).replace(hour=uur, minute=minuut, second=0, microsecond=0)
    uur, minuut = map(int, m.group(5).split(":"))
    return datetime(nu.year, int(m.group(4)), int(m.group(3)), uur, minuut, tzinfo=AMS)


def lees(md: str, nu: datetime) -> tuple[dict[str, list[Signaal]], int, int]:
    """({land: [Signaal]}, aantal nieuwsregels, aantal 'zie'-regels) uit een melding.

    Een "zie"-regel betekent: dit land had het bericht ook. Staat die kop ergens volledig, dan krijgt dit land
    hetzelfde bericht (zelfde link); zo niet (de oude melding toonde dan een andere kop van hetzelfde voorval),
    dan een bericht met alleen de kop (medium 'onbekend', tijd 12 uur voor de melding)."""
    per_land: dict[str, list[Signaal]] = {}
    land, regels, zie = None, 0, 0
    zie_regels: list[tuple[str, str]] = []
    for r in md.split("\n"):
        if m := LAND.match(r):
            land = m.group(1)
            continue
        if (m := ZIE_REGEL.match(r)) and land:
            zie += 1
            bron = m.group(6).replace("**", "").strip()
            per_land.setdefault(land, []).append(
                Signaal("nieuws", land, _datum(m, nu), m.group(7), f"zie:{land}:{abs(hash(m.group(7)))}", bron))
            continue
        if r.startswith("    - zie "):
            zie += 1
            if land:
                zie_regels.append((land, r.split("): ", 1)[1]))
            continue
        m = REGEL.match(r)
        if not (m and land):
            continue
        regels += 1
        datum = _datum(m, nu)
        rest = m.group(9)
        ook = re.findall(r"\[([^\]]+)\]\((\S+?)\)", rest.split("Ook bij:", 1)[1]) if "Ook bij:" in rest else []
        bron = m.group(6).replace("**", "").strip()
        s = Signaal("nieuws", land, datum, m.group(7), m.group(8), bron, ook=[(b, u, "") for b, u in ook])
        per_land.setdefault(land, []).append(s)
    volledig = {s.kop: s for lijst in per_land.values() for s in lijst}
    for iso, kop in zie_regels:
        if (s := volledig.get(kop)):
            kopie = Signaal("nieuws", iso, s.datum, s.kop, s.url, s.ernst, ook=list(s.ook))
        else:
            kopie = Signaal("nieuws", iso, nu - timedelta(hours=12), kop, f"zie:{iso}:{abs(hash(kop))}", "onbekend")
        if all(x.url != kopie.url for x in per_land.get(iso, [])):
            per_land.setdefault(iso, []).append(kopie)
    return per_land, regels, zie


def herspeel(md: str, nu: datetime) -> dict:
    per_land, voor, voor_zie = lees(md, nu)
    weg, sig = [], {}
    # Een bericht dat bij meer landen stond (zelfde link), is al eens bij het gebeurtenisland gezet en hoeft
    # daar het land niet te noemen ('Kenyan man found dead in Alabama' bij de VS).
    landen_per_url: dict[str, set[str]] = {}
    for iso, lijst in per_land.items():
        for s in lijst:
            landen_per_url.setdefault(s.url, set()).add(iso)
    for iso, lijst in per_land.items():
        houd = []
        for s in lijst:
            gedeeld = len(landen_per_url[s.url]) > 1
            reden = "" if gedeeld or noemt_land(iso, s.kop) else "naam betekent hier iets anders"
            reden = reden or reden_uitgesloten(s.kop, s.datum.year)
            (weg if reden else houd).append((iso, reden, s) if reden else s)
        oud_ook = {id(s): list(s.ook) for s in houd}
        gebundeld = bundel(sorted(houd, key=lambda s: s.datum, reverse=True))
        for s in gebundeld:
            leden = [s, *(x for x in houd if x.url in {u for _, u, _ in s.ook})]
            s.ook = [*s.ook, *(o for x in leden for o in oud_ook[id(x)])]
        sig[iso] = {"items": [], "nieuws": gebundeld}
    gezien = {f"nieuws|{u}": nu.isoformat() for v in sig.values() for s in v["nieuws"]
              for u in [s.url, *(o[1] for o in s.ook)]}
    _, nieuw_md, aantal = melding.tekst({"gezien": gezien, "wijzigingen": []}, nu, sig)
    # Waar is elk oorspronkelijk bericht gebleven? Volledig (bij welk land), in "Ook bij" van welke kop, of "zie".
    waar: list[tuple[str, str, str]] = []
    blokken = _blokken(nieuw_md)
    for iso, lijst in per_land.items():
        for s in lijst:
            if any(x is s for _, _, x in weg):
                continue
            plek = next((f"volledig bij {l}" for l, kop, url, _ in blokken if url == s.url and l == iso), None)
            plek = plek or next((f"volledig bij {l} (verplaatst)" for l, kop, url, _ in blokken if url == s.url), None)
            plek = plek or next((f"Ook bij onder {l}: {kop[:60]}" for l, kop, _, ook in blokken if s.url in ook), None)
            plek = plek or next((f"zie {l}" for l, kop, url, _ in blokken if url == "zie" and kop == s.kop), None)
            waar.append((iso, plek or "?", f"{s.ernst}: {s.kop}"))
    return {"md": nieuw_md, "voor": voor, "voor_zie": voor_zie, "na": aantal,
            "na_zie": nieuw_md.count(melding.ZIE), "weg": weg, "waar": waar}


def _blokken(md: str) -> list[tuple[str, str, str, str]]:
    """(land, kop, url of 'zie', rest van de regel) per regel van een melding."""
    uit, land = [], None
    for r in md.split("\n"):
        if m := LAND.match(r):
            land = m.group(1)
        elif r.startswith("    - zie ") and land:
            uit.append((land, r.split("): ", 1)[1], "zie", ""))
        elif (m := ZIE_REGEL.match(r)) and land:
            uit.append((land, m.group(7), "zie", ""))
        elif (m := REGEL.match(r)) and land:
            uit.append((land, m.group(7), m.group(8), m.group(9)))
    return uit


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("melding")
    p.add_argument("--uit")
    p.add_argument("--nu", help="tijdstip van de melding (ISO), standaard nu")
    a = p.parse_args()
    nu = datetime.fromisoformat(a.nu) if a.nu else datetime.now(AMS)
    r = herspeel(Path(a.melding).read_text(encoding="utf-8"), nu)
    print(f"Vóór: {r['voor']} regels + {r['voor_zie']} 'zie'. Na: {r['na']} regels + {r['na_zie']} 'zie'.")
    print(f"Weggefilterd: {len(r['weg'])}")
    for iso, reden, s in r["weg"]:
        print(f"  {iso} | {reden} | {s.ernst}: {s.kop}")
    print("Samengevoegd of verplaatst:")
    for iso, plek, kop in r["waar"]:
        if plek != f"volledig bij {iso}":
            print(f"  {iso} | {plek} | {kop}")
    if a.uit:
        Path(a.uit).write_text(r["md"], encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
