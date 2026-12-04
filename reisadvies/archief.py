"""Archief van alles wat de tool dagelijks vindt (verzoek eigenaar 04-12-2026), om achteraf te tellen hoe vaak iets
voorkwam: per land, per periode, per thema.

- Elke kop één keer (sleutel bron|url), met het moment waarop de tool hem voor het eerst zag. Testrondes en de knop
  'Ververs' geven dus geen dubbelingen.
- Thema = de categorie van de trefwoorden die in de kop staan (reisadvies/trefwoorden.py, CATEGORIEEN); letterlijk,
  de tool beoordeelt niets.
- Opslag: tak 'archief' van de repository (de workflow zet de bestanden daar neer). Per maand een bestand
  nieuws-JJJJ-MM.jsonl, verder wijzigingen.jsonl en meldingen/JJJJ-MM-DD.md (de mail van 8:00).

python -m reisadvies archief tel <map> [--land TR] [--van 2026-12-01] [--tot 2026-12-31] [--thema Natuur] [--zoek protest]
"""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

from .countries import naam
from .trefwoorden import CATEGORIEEN, _patroon

_THEMA = {cat: _patroon(woorden) for cat, woorden in CATEGORIEEN.items()}


def themas(kop: str) -> list[str]:
    return [cat for cat, p in _THEMA.items() if p.search(kop)]


def records(sig_per_land: dict[str, dict], gezien: dict[str, str], nu: str | None = None,
            alle_nieuws: dict[str, list] | None = None) -> list[dict]:
    """Alle koppen van deze ronde die door het filter kwamen, met het moment dat ze voor het eerst gezien zijn.
    Nieuws: alle voorvallen (alle_nieuws), niet alleen de 5 per land van het bord; die staan niet in 'gezien' en
    krijgen het moment van deze ronde."""
    uit = []
    for iso, sig in sig_per_land.items():
        nieuws = (alle_nieuws or {}).get(iso) or sig.get("nieuws", [])
        for s in [*sig.get("items", []), *nieuws]:
            sleutel = f"{s.bron}|{s.url}"
            nieuws = s.bron == "nieuws"
            uit.append({
                "sleutel": sleutel,
                "eerst_gezien": gezien.get(sleutel) or nu,
                "land": iso,
                "soort": s.bron,
                "medium": s.ernst if nieuws else s.bron.upper(),
                "ernst": "" if nieuws else s.ernst,
                "gepubliceerd": s.datum.isoformat(),
                "kop": s.kop,
                "url": s.url,
                "thema": themas(s.kop),
                "ook": [{"medium": b, "url": u, "kop": k} for b, u, k in getattr(s, "ook", [])],
            })
    return uit


def _bekende_sleutels(map_: Path) -> set[tuple[str, str]]:
    uit = set()
    for f in map_.glob("nieuws-*.jsonl"):
        for regel in f.read_text(encoding="utf-8").splitlines():
            if regel.strip():
                r = json.loads(regel)
                uit.add((r["land"], r["sleutel"]))
    return uit


def bij(map_: Path, ronde: dict, melding: tuple[str, str] | None = None) -> tuple[int, int]:
    """Voegt de nieuwe koppen en wijzigingen van een ronde toe. Geeft (koppen, wijzigingen) erbij."""
    map_.mkdir(parents=True, exist_ok=True)
    bekend = _bekende_sleutels(map_)
    nieuw = 0
    for r in sorted(ronde.get("nieuws", []), key=lambda r: r["eerst_gezien"] or ""):
        if not r.get("eerst_gezien") or (r["land"], r["sleutel"]) in bekend:
            continue
        bekend.add((r["land"], r["sleutel"]))
        with (map_ / f"nieuws-{r['eerst_gezien'][:7]}.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
        nieuw += 1
    pad = map_ / "wijzigingen.jsonl"
    al = set(pad.read_text(encoding="utf-8").splitlines()) if pad.exists() else set()
    wijz = 0
    with pad.open("a", encoding="utf-8") as f:
        for w in ronde.get("wijzigingen", []):
            regel = json.dumps(w, ensure_ascii=False, sort_keys=True)
            if regel not in al:
                f.write(regel + "\n")
                al.add(regel)
                wijz += 1
    if melding:
        dag, md = melding
        (map_ / "meldingen").mkdir(exist_ok=True)
        (map_ / "meldingen" / f"{dag}.md").write_text(md, encoding="utf-8")
    return nieuw, wijz


def lees(map_: Path) -> list[dict]:
    uit = []
    for f in sorted(map_.glob("nieuws-*.jsonl")):
        uit += [json.loads(r) for r in f.read_text(encoding="utf-8").splitlines() if r.strip()]
    return uit


def tel(map_: Path, land: str | None = None, van: str | None = None, tot: str | None = None,
        thema: str | None = None, zoek: str | None = None) -> str:
    """Tabel: aantal koppen per land en per thema in de periode (datum = eerst gezien, tot en met 'tot')."""
    rijen = [r for r in lees(map_)
             if (not land or r["land"] == land)
             and (not van or r["eerst_gezien"][:10] >= van)
             and (not tot or r["eerst_gezien"][:10] <= tot)
             and (not thema or any(thema.lower() in t.lower() for t in r["thema"]))
             and (not zoek or re.search(zoek, r["kop"], re.IGNORECASE))]
    if not rijen:
        return "Geen koppen gevonden."
    dagen = sorted(r["eerst_gezien"][:10] for r in rijen)
    regels = [f"{len(rijen)} koppen, {dagen[0]} t/m {dagen[-1]}", "", "Per land:"]
    regels += [f"  {n:5}  {naam(iso, 'nl')} ({iso})" for iso, n in Counter(r["land"] for r in rijen).most_common()]
    regels += ["", "Per thema (een kop kan bij meer thema's horen):"]
    regels += [f"  {n:5}  {t}" for t, n in Counter(t for r in rijen for t in r["thema"] or ["(geen)"]).most_common()]
    return "\n".join(regels)


def main(argv: list[str]) -> int:
    import argparse

    p = argparse.ArgumentParser(prog="reisadvies archief")
    sub = p.add_subparsers(dest="actie", required=True)
    b = sub.add_parser("bij", help="ronde toevoegen aan het archief")
    b.add_argument("map")
    b.add_argument("--ronde", required=True, help="archief-ronde.json van de site")
    b.add_argument("--melding", help="melding.md (alleen de dagelijkse melding van 8:00)")
    t = sub.add_parser("tel", help="tellen per land en thema")
    t.add_argument("map")
    for a in ("--land", "--van", "--tot", "--thema", "--zoek"):
        t.add_argument(a)
    args = p.parse_args(argv)
    if args.actie == "bij":
        ronde = json.loads(Path(args.ronde).read_text(encoding="utf-8"))
        melding = None
        if args.melding:
            dag = datetime.fromisoformat(ronde["tijd"]).astimezone(__import__("zoneinfo").ZoneInfo("Europe/Amsterdam"))
            melding = (dag.date().isoformat(), Path(args.melding).read_text(encoding="utf-8"))
        n, w = bij(Path(args.map), ronde, melding)
        print(f"Archief: {n} koppen en {w} wijzigingen erbij" + (" en de melding van vandaag" if melding else ""))
        return 0
    from .countries import zoek as zoek_land

    print(tel(Path(args.map), zoek_land(args.land) if args.land else None, args.van, args.tot, args.thema, args.zoek))
    return 0
