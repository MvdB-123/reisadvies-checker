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
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reisadvies import melding  # noqa: E402
from reisadvies.signalen import Signaal, bundel, noemt_land  # noqa: E402
from reisadvies.trefwoorden import reden_uitgesloten  # noqa: E402

AMS = ZoneInfo("Europe/Amsterdam")
LAND = re.compile(r"- \*\*\[[^\]]+\]\([^)]*landen/([A-Z-]+)\.html\)")
REGEL = re.compile(r"    - (?:\*\*)?(🆕 vandaag (\d\d:\d\d)|(\d\d)-(\d\d) (\d\d:\d\d))(?:\*\*)? · ([^:]+): \[(.*?)\]\((\S+?)\)(.*)")


def lees(md: str, nu: datetime) -> tuple[dict[str, list[Signaal]], int, int]:
    """({land: [Signaal]}, aantal nieuwsregels, aantal 'zie'-regels) uit een melding."""
    per_land: dict[str, list[Signaal]] = {}
    land, regels, zie = None, 0, 0
    for r in md.split("\n"):
        if m := LAND.match(r):
            land = m.group(1)
            continue
        if r.startswith("    - zie "):
            zie += 1
            continue
        m = REGEL.match(r)
        if not (m and land):
            continue
        regels += 1
        if m.group(2):
            uur, minuut = map(int, m.group(2).split(":"))
            datum = nu.astimezone(AMS).replace(hour=uur, minute=minuut, second=0, microsecond=0)
        else:
            uur, minuut = map(int, m.group(5).split(":"))
            datum = datetime(nu.year, int(m.group(4)), int(m.group(3)), uur, minuut, tzinfo=AMS)
        rest = m.group(9)
        ook = re.findall(r"\[([^\]]+)\]\((\S+?)\)", rest.split("Ook bij:", 1)[1]) if "Ook bij:" in rest else []
        bron = m.group(6).replace("**", "").strip()
        s = Signaal("nieuws", land, datum, m.group(7), m.group(8), bron, ook=[(b, u, "") for b, u in ook])
        per_land.setdefault(land, []).append(s)
    return per_land, regels, zie


def herspeel(md: str, nu: datetime) -> dict:
    per_land, voor, voor_zie = lees(md, nu)
    weg, sig = [], {}
    for iso, lijst in per_land.items():
        houd = []
        for s in lijst:
            reden = "" if noemt_land(iso, s.kop) else "naam betekent hier iets anders"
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
            "na_zie": nieuw_md.count("\n    - zie "), "weg": weg, "waar": waar}


def _blokken(md: str) -> list[tuple[str, str, str, str]]:
    """(land, kop, url of 'zie', rest van de regel) per regel van een melding."""
    uit, land = [], None
    for r in md.split("\n"):
        if m := LAND.match(r):
            land = m.group(1)
        elif r.startswith("    - zie ") and land:
            uit.append((land, r.split("): ", 1)[1], "zie", ""))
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
