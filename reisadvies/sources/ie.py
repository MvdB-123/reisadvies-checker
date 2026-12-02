"""Ierland – ireland.ie (Department of Foreign Affairs).

- Index: /en/dfa/overseas-travel/advice/ -> één link per land: /en/dfa/overseas-travel/advice/<slug>/
- Land:  div.accordion_travel draagt het niveau als CSS-klasse en als koptekst
         (Normal Precautions / High Degree of Caution / Avoid Non-Essential Travel / Do Not Travel).
         'Updated on: <datum>' is de echte wijzigingsdatum; 'Still current at' verspringt ook
         zonder inhoudelijke wijziging en gebruiken we dus niet.
         De gebieden staan als zinnen onder 'Travel Alert' / 'General Travel Advice'.

ireland.ie weigert verzoeken uit datacenters (HTTP 403). Vanaf een kantoornetwerk werkt het wel;
vanuit de cloud tonen we 'handmatig nalopen' met link in plaats van een fout.
"""

from __future__ import annotations

import json
import re
import threading
import time
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from urllib.parse import urljoin

from .. import http
from ..countries import koppel
from ..mapping import niveau
from ..model import Advies, Gebied, Soort, Status
from .base import Bron, LeesRoute, datum, niet_gevonden, soep, tekst

BASIS = "https://www.ireland.ie"
WEB = BASIS + "/en/dfa/overseas-travel/advice/"
# Dezelfde pagina's staan ook op api.ireland.ie (tip eigenaar, 02-12-2026). Die weigert verzoeken uit
# datacenters niet, dus daar halen we rechtstreeks op, zonder leesdienst. De links op de site blijven www.
API = "https://api.ireland.ie"


_api_slot = threading.Lock()
_api_laatste = 0.0


def _html(url: str) -> str:
    """Eerst rechtstreeks via api.ireland.ie (rustig: hooguit 2 verzoeken per seconde); lukt dat niet, dan zoals
    voorheen (www, zo nodig leesdienst)."""
    global _api_laatste
    with _api_slot:
        wacht = 0.5 - (time.monotonic() - _api_laatste)
        if wacht > 0:
            time.sleep(wacht)
        _api_laatste = time.monotonic()
    try:
        return http.text(url.replace(BASIS, API, 1))
    except http.OphaalFout:
        return _route.html(url)

_KLASSEN = {
    "do-not-travel": "all",
    "avoid-non-essential-travel": "non_essential",
    "high-degree-of-caution": "high",
    "normal-precautions": "normal",
}
_KOPPEN = ("travel alert", "general travel advice")
_ADVIES = [
    (re.compile(r"advises? against all but essential travel\s+(?:to\s+)?(.+)", re.I), "non_essential", False),
    (re.compile(r"advises? against all travel\s+(?:to\s+)?(.+)", re.I), "all", False),
    # 'strongly advised not to travel to ...' is geen officieel niveau: rood, maar afgeleid.
    (re.compile(r"strongly advised not to travel\s+(?:to\s+)?(.+)", re.I), "all", True),
]
_RELEVANT = re.compile(r"advis|caution|do not travel|should leave", re.I)


def _sleutel_uit_tekst(t: str) -> str | None:
    l = t.lower()
    for woorden, sl in (
        ("do not travel", "all"),
        ("non-essential", "non_essential"),
        ("high degree of caution", "high"),
        ("normal precautions", "normal"),
    ):
        if woorden in l:
            return sl
    return None


def _landnamen(h1: str) -> list[str]:
    # 'Türkiye (Turkey)' -> ['Türkiye', 'Turkey']
    return [n.strip() for n in re.split(r"[()]", h1) if n.strip()]


def _blok(s) -> list[str]:
    """Alinea's en opsommingen onder 'Travel Alert' / 'General Travel Advice' in het overzicht."""
    rt = s.select_one("#answer-1 .rich-text") or s.select_one(".rich-text")
    if rt is None:
        return []
    uit, actief = [], False
    for el in rt.find_all(["h3", "p", "li"]):
        if el.name == "h3":
            actief = tekst(el).lower().rstrip(": ") in _KOPPEN
            continue
        if actief and not (el.name == "p" and el.find_parent("li")):
            t = tekst(el)
            if t:
                uit.append(t)
    return uit


def parse(html: str, iso: str, url: str) -> Advies:
    s = soep(html)
    adv = Advies("ie", iso, Status.OK, url=url)
    for el in s.select(".update-text"):
        m = re.search(r"Updated on:\s*(.+)", tekst(el))
        if m:
            adv.gewijzigd_op = datum(m.group(1))
            adv.gewijzigd_label = "Updated on (ireland.ie)"

    acc = s.select_one("div.accordion_travel")
    sl = None
    if acc is not None:
        sl = next((v for k, v in _KLASSEN.items() if k in acc.get("class", [])), None)
        sl = sl or _sleutel_uit_tekst(tekst(acc.select_one(".accordion_travel__header")))
    if sl:
        adv.landelijk = niveau("ie", sl)
    else:
        adv.melding = "Landelijk niveau niet herkend; zie bron."

    namen = _landnamen(tekst(s.find("h1")))
    regels = _blok(s)
    adv.brontekst = " ".join(r for r in regels if _RELEVANT.search(r))
    for regel in regels:
        for zin in re.split(r"(?<=\.)\s+", regel):
            for patroon, gsl, afgeleid in _ADVIES:
                m = patroon.search(zin)
                if not m:
                    continue
                wat = m.group(1).strip().rstrip(".")
                if any(re.match(rf"(?:the )?{re.escape(n)}(?![\w-])", wat, re.I) for n in namen):
                    break  # het hele land: dat is het landelijke niveau, geen gebied
                nv = niveau("ie", gsl)
                if afgeleid:
                    nv = replace(
                        nv,
                        soort=Soort.AFGELEID,
                        toelichting="Ierland schrijft 'strongly advised not to travel', geen officieel niveau.",
                    )
                if not (adv.landelijk and adv.landelijk.kleur == nv.kleur):
                    adv.gebieden.append(Gebied(wat, nv, brontekst=zin))
                break
    return adv


def _index_eenmaal() -> dict[str, str]:
    s = soep(_html(WEB))
    out: dict[str, str] = {}
    for a in s.find_all("a", href=True):
        m = re.search(r"/en/dfa/overseas-travel/advice/([a-z0-9-]+)/?$", a["href"])
        naam = tekst(a)
        if m and naam:
            for n in _landnamen(naam):
                out.setdefault(n, urljoin(BASIS, a["href"]))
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


NIET_OPGEHAALD = "Het advies van Ierland kon deze ronde niet worden opgehaald. Controleer het reisadvies handmatig."

_route = LeesRoute()


def _niet_opgehaald(iso: str, url: str, reden: str = "") -> Advies:
    return Advies("ie", iso, Status.HANDMATIG, url=url, melding=NIET_OPGEHAALD + (f" ({reden})" if reden else ""))


def ophalen(iso: str) -> Advies:
    try:
        url = koppel(iso, "en", index())
    except http.OphaalFout:
        return _niet_opgehaald(iso, WEB, "landenlijst niet (volledig) binnengekomen")
    if not url:
        return niet_gevonden("ie", iso, WEB)
    try:
        adv = parse(_html(url), iso, url)
    except http.OphaalFout:
        return _niet_opgehaald(iso, url)
    # Een pagina zonder niveau én zonder datum is geen advies (foutpagina, wachtkamer): niet tonen.
    if adv.landelijk is None and adv.gewijzigd_op is None:
        return _niet_opgehaald(iso, url, "pagina bevatte geen advies")
    return adv


BRON = Bron("ie", "Ierland", "🇮🇪", "en", WEB, _ophalen=ophalen)
