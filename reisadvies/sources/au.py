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


LIVE_DATUM: dict[str, str] = {}  # url -> 'Updated'-datum uit de live landenlijst (alleen deze ronde)
VORIGE: dict[str, dict] = {}  # url -> advies van de vorige ronde (au-cache.json), zie laad_vorige()


EXPORT = BASIS + "/destinations-export"  # officiële export van Smartraveller: alle landen in één JSON
_LABELS = r"(?:Do not travel|Reconsider your need to travel|Exercise a high degree of caution|Exercise normal safety precautions)"


_export_slot = threading.Lock()  # de ronde haalt landen parallel op: de export maar één keer tegelijk


def _export() -> dict[str, dict]:
    with _export_slot:
        return _export_eenmaal()


@lru_cache(maxsize=1)
def _export_eenmaal() -> dict[str, dict]:
    """{landpagina-url: record} uit de export. Eén verzoek voor alle landen, tot 3 pogingen; {} als het niet lukt.
    Rechtstreeks weigert Smartraveller datacenters (en dat duurt minuten); daarom meteen via de leesdienst."""
    reden = ""
    for poging in range(3):
        if poging:
            time.sleep(20 * poging)  # leesdienst even laten afkoelen
        try:
            data = json.loads(http.via_lezer(EXPORT, "text"))
            out = {r["field_url"].rstrip("/"): r for r in data if r.get("field_url")}
        except Exception as e:  # noqa: BLE001 - dan opnieuw, en daarna de landpagina's zelf
            reden = f"{type(e).__name__}: {e}"[:200]
            continue
        if len(out) >= MIN_LANDEN:
            return out
        reden = f"maar {len(out)} landen in de export"
    print(f"[Australië] export niet opgehaald ({reden}); landpagina's afzonderlijk", flush=True)
    return {}


def herkans_export() -> bool:
    """22-12-2026 (afspraak eigenaar): kwam de export aan het begin van de ronde niet binnen, dan aan het eind
    nog één keer proberen (gewoon opnieuw, langs dezelfde weg). True als hij nu binnen is."""
    global _pagina_mislukt
    with _export_slot:
        if _export_eenmaal():
            return False  # was er al: niets te herkansen
        _export_eenmaal.cache_clear()
        _pagina_mislukt = 0
        return bool(_export_eenmaal())


def parse_export(r: dict, iso: str, url: str, bijgewerkt: str | None) -> Advies:
    """Advies uit één record van de export: letterlijk het algemene niveau en per gebied de zin.

    'field_advice_levels' is platte tekst: '<niveau> <zin>, <niveau> <zin>, ...'. De datum is de officiële
    'Updated' uit de live landenlijst ('changed' in de export is een technische datum)."""
    import html as htmllib

    def schoon(t: str) -> str:
        return " ".join(htmllib.unescape(t or "").split())

    adv = Advies("au", iso, Status.OK, url=url)
    adv.gewijzigd_op = bijgewerkt
    adv.gewijzigd_label = "Updated (Smartraveller)"
    overall = _niveau_uit_tekst(schoon(r.get("field_overall_advice_level", "")))
    for deel in re.split(rf",\s+(?={_LABELS}\b)", schoon(r.get("field_advice_levels", ""))):
        m = re.match(rf"({_LABELS})\s+(.*)", deel)
        if not m:
            continue
        n, zin = _niveau_uit_tekst(m.group(1)), m.group(2).strip()
        if not n or not zin:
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


def laad_vorige(pad) -> None:
    """Adviezen van de vorige ronde, om alleen gewijzigde landpagina's opnieuw op te halen."""
    try:
        VORIGE.update(json.loads(Path(pad).read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass


def _index_eenmaal() -> dict[str, str]:
    s = soep(_route.html(WEB))
    out: dict[str, str] = {}
    for a in s.find_all("a", href=True):
        if re.search(r"/destinations/[a-z-]+/[a-z0-9-]+/?$", a["href"]) and tekst(a):
            out.setdefault(tekst(a), urljoin(BASIS, a["href"]))
    # De tabel 'Destination | Region | Overall Advice Level | Updated': per land de wijzigingsdatum.
    for tr in s.select("table tr"):
        tds, a = tr.find_all("td"), tr.find("a", href=True)
        if a and len(tds) >= 4 and (d := datum(tekst(tds[3]))):
            LIVE_DATUM[urljoin(BASIS, a["href"])] = d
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


STOP_NA = 5  # landpagina's die op rij mislukken: dan de rest niet meer proberen
_pagina_mislukt = 0


def ophalen(iso: str) -> Advies:
    _export()  # eerst de export (snel, één verzoek); de live landenlijst is traag en geeft vaak een time-out
    try:
        url = koppel(iso, "en", index())
    except http.OphaalFout:
        return _niet_opgehaald(iso, WEB, "landenlijst niet (volledig) binnengekomen")
    if not url:
        return niet_gevonden("au", iso, WEB)
    # Ongewijzigd volgens de LIVE landenlijst ('Updated' gelijk aan die van het opgeslagen advies): dan is de
    # landpagina dezelfde als bij de vorige ronde en hoeven we hem niet opnieuw op te halen. Is de datum
    # veranderd, onbekend, of kwam de live lijst niet binnen, dan altijd live ophalen (en lukt dat niet:
    # 'niet opgehaald', nooit het oude advies).
    # 1. De officiële export (één verzoek voor alle landen, live) + de live datum uit de landenlijst. Kwam de
    # landenlijst niet binnen (04-12-2026: time-out bij de leesdienst, toen 156 landen 'niet opgehaald'), dan
    # toch de export: het advies is live, alleen de 'Updated'-datum ontbreekt dan.
    if rec := _export().get(url.rstrip("/")):
        return parse_export(rec, iso, url, LIVE_DATUM.get(url))
    # 2. Anders per landpagina (met hergebruik als de live datum niet veranderde).
    vorige = VORIGE.get(url)
    if vorige and LIVE_DATUM.get(url) and vorige.get("gewijzigd_op") == LIVE_DATUM[url] and vorige.get("status") == "ok":
        adv = Advies.from_dict(vorige)
        adv.land = iso
        return adv
    global _pagina_mislukt
    if _pagina_mislukt >= STOP_NA:
        # De leesdienst weigert landpagina's op rij: niet alle ~200 landen blijven proberen (dat duurde 40 minuten).
        return _niet_opgehaald(iso, url, f"leesdienst weigerde {STOP_NA} landpagina's op rij")
    try:
        adv = parse(_route.html(url), iso, url)
    except http.OphaalFout:
        _pagina_mislukt += 1
        return _niet_opgehaald(iso, url)
    _pagina_mislukt = 0
    # Een pagina zonder niveau én zonder datum is geen advies (foutpagina, wachtkamer): niet tonen.
    if adv.landelijk is None and adv.gewijzigd_op is None:
        return _niet_opgehaald(iso, url, "pagina bevatte geen advies")
    return adv


BRON = Bron("au", "Australië", "🇦🇺", "en", WEB, _ophalen=ophalen)
