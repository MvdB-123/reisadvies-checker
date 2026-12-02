"""Australië – smartraveller.gov.au (DFAT).

- Index: /destinations -> links /destinations/<regio>/<slug>
- Land:  'Overall: <niveau>' (.views-field-field-overall-advice-level)
         'Updated: <datum>' (.views-field-changed). Bewust niet 'Still current at': die verspringt
         ook bij een controle zonder inhoudelijke wijziging.
         Blok 'Advice levels': per .paragraph--type--advice-level het niveau (link #level1-4) en
         een letterlijke zin met gebied en reden. Het blok met het 'Overall'-niveau is het land.

Smartraveller weigert verzoeken uit datacenters; dan halen we live op via de leesdienst (http.via_lezer).
"""

from __future__ import annotations

import json
import re
import threading
import time
from functools import lru_cache
from pathlib import Path
from urllib.parse import urljoin

from .. import http
from ..countries import koppel
from ..mapping import niveau
from ..model import Advies, Gebied, Status
from .base import Bron, LeesRoute, datum, niet_gevonden, soep, tekst

BASIS = "https://www.smartraveller.gov.au"
WEB = BASIS + "/destinations"


def _niveau_uit_tekst(t: str) -> str | None:
    l = t.lower()
    for woorden, n in (
        ("do not travel", "4"),
        ("reconsider your need to travel", "3"),
        ("high degree of caution", "2"),
        ("normal safety precautions", "1"),
    ):
        if woorden in l:
            return n
    return None


def parse(html: str, iso: str, url: str) -> Advies:
    s = soep(html)
    adv = Advies("au", iso, Status.OK, url=url)
    bijgewerkt = s.select_one(".views-field-changed .right")
    if bijgewerkt:
        adv.gewijzigd_op = datum(tekst(bijgewerkt))
        adv.gewijzigd_label = "Updated (Smartraveller)"

    overall = _niveau_uit_tekst(tekst(s.select_one(".views-field-field-overall-advice-level")))
    for p in s.select(".paragraph--type--advice-level"):
        # Eerst de letterlijke tekst van het niveau ('Do not travel'); het linknummer (#level1-4) alleen als
        # die ontbreekt. Smartraveller linkt soms naar het verkeerde niveau (Libanon: 'Do not travel' -> #level3).
        loc = p.select_one(".field--name-field-location")
        a = p.select_one(".field--name-field-location a[href*='#level']")
        n = _niveau_uit_tekst(tekst(loc)) if loc else None
        n = n or (a["href"].rsplit("#level", 1)[-1].strip() if a else _niveau_uit_tekst(tekst(p)))
        zin = tekst(p.select_one(".field--name-field-description"))
        if n not in ("1", "2", "3", "4") or not zin:
            continue
        if adv.landelijk is None and n == overall:
            adv.landelijk = niveau("au", n)
            adv.brontekst = zin
        else:
            adv.gebieden.append(Gebied(zin, niveau("au", n), brontekst=zin))
    if adv.landelijk is None and overall:
        adv.landelijk = niveau("au", overall)
    if adv.landelijk is None:
        adv.melding = "Landelijk niveau niet herkend; zie bron."
    return adv


def _index_eenmaal() -> dict[str, str]:
    s = soep(_route.html(WEB))
    out: dict[str, str] = {}
    for a in s.find_all("a", href=True):
        if re.search(r"/destinations/[a-z-]+/[a-z0-9-]+/?$", a["href"]) and tekst(a):
            out.setdefault(tekst(a), urljoin(BASIS, a["href"]))
    return out


MIN_LANDEN = 100  # minder landen in de lijst = onvolledig binnengekomen (bv. via de leesdienst)
_index_mislukt = False
_index_slot = threading.Lock()  # de ronde haalt landen parallel op: de lijst maar één keer tegelijk


def index() -> dict[str, str]:
    with _index_slot:
        return _index()


@lru_cache(maxsize=1)
def _index() -> dict[str, str]:
    """De landenlijst; tot drie pogingen. Blijft hij onvolledig, dan is deze bron deze ronde 'niet opgehaald'
    (en niet 'geen advies voor dit land')."""
    global _index_mislukt
    if _index_mislukt:
        raise http.OphaalFout("landenlijst eerder onvolledig")
    reden = ""
    for poging in range(3):
        if poging:
            time.sleep(30 * poging)  # leesdienst even laten afkoelen
        try:
            out = _index_eenmaal()
        except http.OphaalFout as e:
            reden = str(e)
            continue
        if len(out) >= MIN_LANDEN:
            return out
        reden = f"maar {len(out)} landen in de lijst"
    # Reservekopie van de landenlijst (alleen de adressen van de landpagina's; die veranderen zelden).
    # De landpagina's zelf worden daarna gewoon live opgehaald, dus het advies blijft actueel.
    reserve = Path(__file__).resolve().parent.parent / f"data_index_{BRON.sleutel}.json"
    if reserve.exists():
        print(f"[{BRON.naam}] landenlijst live niet opgehaald ({reden}); reservekopie van de adressen gebruikt", flush=True)
        return json.loads(reserve.read_text(encoding="utf-8"))
    _index_mislukt = True
    print(f"[{BRON.naam}] landenlijst niet opgehaald: {reden}", flush=True)
    raise http.OphaalFout("landenlijst onvolledig")


NIET_OPGEHAALD = "Het advies van Australië kon deze ronde niet worden opgehaald. Controleer het reisadvies handmatig."

_route = LeesRoute()


def _niet_opgehaald(iso: str, url: str, reden: str = "") -> Advies:
    return Advies("au", iso, Status.HANDMATIG, url=url, melding=NIET_OPGEHAALD + (f" ({reden})" if reden else ""))


def ophalen(iso: str) -> Advies:
    try:
        url = koppel(iso, "en", index())
    except http.OphaalFout:
        return _niet_opgehaald(iso, WEB, "landenlijst niet (volledig) binnengekomen")
    if not url:
        return niet_gevonden("au", iso, WEB)
    try:
        adv = parse(_route.html(url), iso, url)
    except http.OphaalFout:
        return _niet_opgehaald(iso, url)
    # Een pagina zonder niveau én zonder datum is geen advies (foutpagina, wachtkamer): niet tonen.
    if adv.landelijk is None and adv.gewijzigd_op is None:
        return _niet_opgehaald(iso, url, "pagina bevatte geen advies")
    return adv


BRON = Bron("au", "Australië", "🇦🇺", "en", WEB, _ophalen=ophalen)
