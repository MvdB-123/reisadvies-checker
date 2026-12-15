"""Verenigde Staten – travel.state.gov RSS-feed (officieel, alle landen in één keer).

Per <item>: titel 'Land - Level N: ...', categorie Threat-Level, Country-Tag (LET OP: dat is
een FIPS-code, geen ISO: 'AU' = Oostenrijk, 'GM' = Duitsland; we koppelen daarom op naam),
pubDate, en de volledige onderbouwing in <description> (HTML).

De gewone landenpagina's weigeren geautomatiseerd ophalen; de feed niet.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from functools import lru_cache

from .. import http
from ..countries import koppel
from ..mapping import niveau
from ..model import Advies, Gebied, Status
from .base import Bron, datum, niet_gevonden, soep, tekst

FEED = "https://travel.state.gov/_res/rss/TAsTWs.xml"
WEB = "https://travel.state.gov/content/travel/en/traveladvisories/traveladvisories.html"

_GEBIED = re.compile(
    r"^(Do not travel|Reconsider travel|Exercise increased caution)\s+(?:to|in)\s+(.+?)(?:\s+due to\b.*)?\.?$",
    re.IGNORECASE,
)
# Kopzin met de gebieden eronder: 'Do not travel to:', 'Do Not Travel To These Areas for Any Reason:',
# 'Americans should reconsider travel to:'. Het niveau staat in de zin, de gebieden in de lijst of alinea's erna.
_KOPZIN = re.compile(r"(do not travel|reconsider travel|exercise increased caution)\b[^.]*:\s*$", re.IGNORECASE)
_REDEN = re.compile(r"\s+(?:due to|for any reason|because of)\b.*$", re.IGNORECASE)
_NIVEAU_VAN_ZIN = {"do not travel": "4", "reconsider travel": "3", "exercise increased caution": "2"}
# De feed laat het werkwoord soms weg ('in Cambodia due to crime'); wij vullen het zichtbaar aan.
_ZINSBEGIN = {"1": "Exercise normal precautions", "2": "Exercise increased caution", "3": "Reconsider travel", "4": "Do not travel"}


def _gebieden_onder(kop) -> list:
    """De gebieden onder een kopzin: de items van de lijst eronder, of de alinea's die het gebied noemen,
    tot de volgende kopzin of tot iets dat geen gebied is."""
    uit = []
    for sib in kop.find_next_siblings():
        if sib.name == "ul":
            uit.extend(sib.find_all("li", recursive=False))
            continue
        t = tekst(sib)
        if sib.name != "p" or not t or _KOPZIN.search(t):
            break
        if re.search(r"\bdue to\b|^within\b", t, re.IGNORECASE):
            uit.append(sib)
        else:
            break
    return uit


def _naam(titel: str) -> str:
    return re.sub(r"\s+Travel Advisory$", "", titel.split(" - Level")[0]).strip()


@lru_cache(maxsize=1)
def index() -> dict[str, ET.Element]:
    root = ET.fromstring(http.get(FEED).content)
    return {_naam(it.findtext("title", "")): it for it in root.iter("item")}


def parse(item: ET.Element, iso: str) -> Advies:
    adv = Advies("us", iso, Status.OK, url=item.findtext("link") or WEB)
    pub = item.findtext("pubDate")
    if pub:
        try:
            adv.gewijzigd_op = parsedate_to_datetime(pub).date().isoformat()
        except (TypeError, ValueError):
            # de feed laat de tijd weg: 'Fri, 28 Aug 2026'
            adv.gewijzigd_op = datum(pub)
        adv.gewijzigd_label = "pubDate (State Department-feed)"

    niveau_txt = next(
        (c.text or "" for c in item.findall("category") if c.get("domain") == "Threat-Level"),
        item.findtext("title", ""),
    )
    m = re.search(r"Level (\d)", niveau_txt)
    landelijk_sleutel = m.group(1) if m else None
    if m:
        adv.landelijk = niveau("us", m.group(1))
    else:
        adv.melding = f"Niveau niet herkend in '{niveau_txt}'."

    s = soep(item.findtext("description", ""))
    eerste = s.find("p")
    adv.brontekst = tekst(eerste) if eerste else ""
    if re.match(r"(?:in|to)\b", adv.brontekst) and landelijk_sleutel in _ZINSBEGIN:
        adv.brontekst = f"[{_ZINSBEGIN[landelijk_sleutel]}] {adv.brontekst}"  # [ ] = aanvulling van ons
    verwerkt: set[int] = set()
    for el in s.find_all(["p", "li"]):
        if el is eerste or id(el) in verwerkt:
            continue
        zin = tekst(el)
        kop = _KOPZIN.search(zin) if el.name == "p" else None
        if kop:
            sleutel = _NIVEAU_VAN_ZIN[kop.group(1).lower()]
            for gebied_el in _gebieden_onder(el):
                verwerkt.add(id(gebied_el))
                if sleutel == landelijk_sleutel:
                    continue  # zelfde niveau als het hele land: geen afwijking
                tekst_ = tekst(gebied_el)
                naam_ = _REDEN.sub("", tekst_).strip(" .:")
                if naam_:
                    adv.gebieden.append(Gebied(naam_, niveau("us", sleutel), brontekst=f"{zin} {tekst_}"))
            continue
        # Een opsomming onder een risicokop ('Crime', 'Landmines') geeft tips, geen gebiedsadvies ('Do not travel
        # to areas that are off the beaten path', Koeweit): een lijst direct onder zo'n kop slaan we over.
        if el.name == "li" and el.parent is not None and (v := el.parent.find_previous_sibling()) is not None \
                and v.name in ("h2", "h3", "h4", "h5", "h6"):
            continue
        g = _GEBIED.match(zin)
        if g and g.group(2).lower() not in ("the country", "this country"):
            sleutel = _NIVEAU_VAN_ZIN[g.group(1).lower()]
            if sleutel == landelijk_sleutel:
                continue  # zelfde niveau als landelijk: geen afwijking
            adv.gebieden.append(Gebied(g.group(2).strip(), niveau("us", sleutel), brontekst=zin))
    if not adv.gebieden and "some areas have increased risk" in adv.brontekst.lower():
        adv.melding = (
            "De VS melden dat sommige gebieden een hoger risico hebben, maar de feed noemt ze "
            "niet. Zie de volledige pagina via de link."
        )
    return adv


def ophalen(iso: str) -> Advies:
    item = koppel(iso, "en", index())
    if item is None:
        return niet_gevonden("us", iso, WEB)
    return parse(item, iso)


BRON = Bron("us", "Verenigde Staten", "🇺🇸", "en", WEB, _ophalen=ophalen)
