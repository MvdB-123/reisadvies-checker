"""Signalen: actuele meldingen over veiligheid en rampen per land (versie 1).

Criteria (afgesproken met de eigenaar, 01-12-2026):
- Bron: officiële waarschuwingssystemen. Versie 1: GDACS (VN/EU, rampen), USGS (aardbevingen),
  WHO Disease Outbreak News (uitbraken). Versie 2: persbureaus en lokale bronnen.
- Onderwerp: GDACS alleen alarm oranje of rood; USGS alleen aardbevingen vanaf kracht 6; WHO alle
  uitbraakmeldingen voor het land.
- Actueel: laatste 14 dagen, nieuwste eerst, maximaal 5 per land.
- Letterlijk: de kop van de bron, met datum en link. Niets samengevat, geen oordeel.
- Een bron die niet kon worden opgehaald, staat er als "niet opgehaald"; geen signalen is nooit
  "geen risico".

Alles wordt één keer per ronde opgehaald (drie verzoeken in totaal) en daarna per land gefilterd.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from functools import lru_cache

from bs4 import BeautifulSoup

from . import http
from .countries import koppel

DAGEN = 14
MAX_PER_LAND = 5
MIN_KRACHT = 6.0

GDACS = "https://www.gdacs.org/xml/rss.xml"
USGS = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_month.geojson"
WHO = (
    "https://www.who.int/api/news/diseaseoutbreaknews"
    "?$orderby=PublicationDate%20desc&$top=60"
)
WHO_ITEM = "https://www.who.int/emergencies/disease-outbreak-news/item/"

BRONNEN = {
    "gdacs": ("GDACS (VN/EU)", "https://www.gdacs.org", "natuurrampen met alarm oranje of rood"),
    "usgs": ("USGS", "https://earthquake.usgs.gov", "aardbevingen vanaf kracht 6"),
    "who": ("WHO", "https://www.who.int/emergencies/disease-outbreak-news", "uitbraken van ziekten"),
}


@dataclass
class Signaal:
    bron: str  # sleutel uit BRONNEN
    land: str  # landnaam zoals de bron hem schrijft (om te koppelen)
    datum: datetime
    kop: str  # letterlijk
    url: str
    ernst: str = ""  # bv. 'oranje', 'rood', 'M 6.4'
    tekst: str = ""  # korte letterlijke tekst uit de bron (intro), Engels


def _gdacs() -> list[Signaal]:
    s = BeautifulSoup(http.text(GDACS), "xml")
    uit = []
    for it in s.find_all("item"):
        niveau = (it.find("alertlevel") or it.find("gdacs:alertlevel"))
        niveau = niveau.get_text(strip=True) if niveau else ""
        if niveau not in ("Orange", "Red"):
            continue
        land = it.find("country")
        datum = it.find("pubDate")
        if not land or not datum:
            continue
        for naam in re.split(r",\s*", land.get_text(strip=True)):
            uit.append(
                Signaal(
                    "gdacs",
                    naam,
                    parsedate_to_datetime(datum.get_text(strip=True)),
                    it.find("title").get_text(strip=True),
                    it.find("link").get_text(strip=True).replace("http://", "https://"),
                    {"Orange": "oranje", "Red": "rood"}[niveau],
                    _kort((it.find("description").get_text(" ", strip=True) if it.find("description") else "")),
                )
            )
    return uit


def _usgs() -> list[Signaal]:
    uit = []
    for f in http.json(USGS).get("features", []):
        p = f.get("properties", {})
        if (p.get("mag") or 0) < MIN_KRACHT or not p.get("place"):
            continue
        land = p["place"].rsplit(",", 1)[-1].strip()
        uit.append(
            Signaal(
                "usgs",
                land,
                datetime.fromtimestamp(p["time"] / 1000, UTC),
                p.get("title") or f"M {p['mag']} - {p['place']}",
                p.get("url", ""),
                f"M {p['mag']:.1f}",
                " ".join(
                    x for x in (
                        f"PAGER alert level: {p['alert']}." if p.get("alert") else "",
                        f"Felt reports: {p['felt']}." if p.get("felt") else "",
                    ) if x
                ),
            )
        )
    return uit


def _who() -> list[Signaal]:
    uit = []
    for v in http.json(WHO).get("value", []):
        kop = (v.get("OverrideTitle") or v.get("Title") or "").strip()
        # 'Ziekte – Land' of 'Ziekte- Land'; een streepje zonder spatie (Guinea-Bissau) splitst niet.
        delen = re.split(r"\s*[–-]\s+|\s+[–-]\s*", kop)
        if len(delen) < 2 or not v.get("PublicationDate"):
            continue
        for naam in re.split(r",|\band\b", delen[-1]):
            uit.append(
                Signaal(
                    "who",
                    naam.strip(),
                    datetime.fromisoformat(v["PublicationDate"].replace("Z", "+00:00")),
                    kop,
                    WHO_ITEM + v.get("UrlName", ""),
                    tekst=_kort(BeautifulSoup(v.get("Summary") or v.get("Overview") or "", "lxml").get_text(" ", strip=True)),
                )
            )
    return uit


def _kort(tekst: str, lengte: int = 320) -> str:
    """De eerste zinnen letterlijk; alleen aan het eind ingekort, met ' …'."""
    t = " ".join(tekst.split())
    if len(t) <= lengte:
        return t
    zinnen, uit = re.split(r"(?<=[.!?])\s+", t), ""
    for z in zinnen:
        if len(uit) + len(z) + 1 > lengte:
            break
        uit = (uit + " " + z).strip()
    return (uit or t[:lengte].rsplit(" ", 1)[0]) + " …"


def teksten(iso: str, nu: datetime | None = None) -> list[tuple[str, str]]:
    """(taal, tekst) om vooraf te vertalen: kop en intro van elk signaal."""
    uit = []
    for s in voor_land(iso, nu)["items"]:
        uit.append(("en", s.kop))
        if s.tekst:
            uit.append(("en", s.tekst))
    return uit


@lru_cache(maxsize=1)
def alle() -> tuple[dict[str, list[Signaal]], dict[str, str]]:
    """({bron: signalen}, {bron: foutmelding}). Eén keer per ronde."""
    signalen, fouten = {}, {}
    for sleutel, functie in (("gdacs", _gdacs), ("usgs", _usgs), ("who", _who)):
        try:
            signalen[sleutel] = functie()
        except Exception as e:  # noqa: BLE001 - een bron die faalt, tonen we als 'niet opgehaald'
            signalen[sleutel] = []
            fouten[sleutel] = f"{type(e).__name__}"
    return signalen, fouten


def voor_land(iso: str, nu: datetime | None = None) -> dict:
    """Signalen voor één land: {'items': [...], 'bronnen': [...], 'fouten': {...}}."""
    nu = nu or datetime.now(UTC)
    grens = nu - timedelta(days=DAGEN)
    signalen, fouten = alle()
    items: list[Signaal] = []
    for lijst in signalen.values():
        per_naam: dict[str, list[Signaal]] = {}
        for s in lijst:
            per_naam.setdefault(s.land, []).append(s)
        for naam, groep in per_naam.items():
            if koppel(iso, "en", {naam: True}):
                items += [s for s in groep if s.datum >= grens]
    # Dezelfde aardbeving bij GDACS en USGS: één keer tonen (GDACS heeft het alarmniveau).
    gdacs_tijden = [s.datum for s in items if s.bron == "gdacs" and "earthquake" in s.kop.lower()]
    items = [
        s for s in items
        if not (s.bron == "usgs" and any(abs((s.datum - t).total_seconds()) < 3600 for t in gdacs_tijden))
    ]
    uniek = {(s.bron, s.url): s for s in items}
    items = sorted(uniek.values(), key=lambda s: s.datum, reverse=True)[:MAX_PER_LAND]
    return {
        "items": items,
        "bronnen": [{"sleutel": k, "naam": n, "url": u, "wat": w} for k, (n, u, w) in BRONNEN.items()],
        "fouten": {BRONNEN[k][0]: v for k, v in fouten.items()},
        "dagen": DAGEN,
        "alles": "\n\n".join(f"{s.kop}\n{s.tekst}".strip() for s in items),
    }
