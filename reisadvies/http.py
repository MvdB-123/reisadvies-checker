"""Eén plek voor HTTP: vaste, eerlijke User-Agent, time-outs en een korte cache in het geheugen."""

from __future__ import annotations

import time

import requests

USER_AGENT = "reisadvies-checker/0.1 (prototype; vergelijking reisadviezen)"
TIMEOUT = 30
CACHE_SECONDEN = 15 * 60
POGINGEN = 3  # bij verbindingsfouten
# 15-12-2026: een tijdelijke weigering (429, 5xx) wordt één keer herhaald na een korte pauze, langs dezelfde weg.
# Op 15-12 gaven Frankrijk en Denemarken in de ronde met mail 0 landen, in de rondes ervoor en erna alles.
TIJDELIJK = (429, 500, 502, 503, 504)
PAUZE_TIJDELIJK = 10
# Een URL die net is mislukt, wordt een paar minuten niet opnieuw gevraagd (de index van een bron wordt per land
# opgevraagd: anders 225 keer dezelfde fout en pauze).
FOUT_SECONDEN = 5 * 60
_fouten: dict[str, tuple[float, "OphaalFout"]] = {}

_sessie = requests.Session()
_sessie.headers.update({"User-Agent": USER_AGENT})
_cache: dict[str, tuple[float, requests.Response]] = {}



class OphaalFout(Exception):
    def __init__(self, bericht: str, status: int | None = None):
        super().__init__(bericht)
        self.status = status


def get(url: str, *, cache: bool = True) -> requests.Response:
    nu = time.monotonic()
    if cache and url in _cache and nu - _cache[url][0] < CACHE_SECONDEN:
        return _cache[url][1]
    # Google Nieuws niet: daar regelt signalen.herkans_nieuws de herkansing (na de hele ronde).
    overheid = "news.google.com" not in url
    if overheid and cache and url in _fouten and nu - _fouten[url][0] < FOUT_SECONDEN:
        raise _fouten[url][1]
    try:
        r = _haal(url)
        if overheid and r.status_code in TIJDELIJK:
            time.sleep(PAUZE_TIJDELIJK)
            r = _haal(url)
        if r.status_code != 200:
            raise OphaalFout(f"{url}: HTTP {r.status_code}", r.status_code)
    except OphaalFout as e:
        if overheid and cache:
            _fouten[url] = (nu, e)
        raise
    r.encoding = r.encoding or "utf-8"
    if cache:
        _cache[url] = (nu, r)
    return r


def _haal(url: str) -> requests.Response:
    for poging in range(POGINGEN):
        try:
            return _sessie.get(url, timeout=TIMEOUT)
        except requests.RequestException as e:
            if poging == POGINGEN - 1:
                raise OphaalFout(f"{url}: {type(e).__name__}: {e}") from e
            time.sleep(2 * (poging + 1))
    raise AssertionError("onbereikbaar")


def text(url: str) -> str:
    r = get(url)
    # Sommige servers geven geen charset mee; de pagina's zijn allemaal UTF-8.
    return r.content.decode("utf-8", errors="replace")


def json(url: str):
    return get(url).json()


# --- Leesdienst voor bronnen die datacenters weigeren (Australië, Ierland) -----------------------
# Besluit van de eigenaar (30-11-2026): Smartraveller en ireland.ie mogen via de openbare leesdienst
# r.jina.ai worden opgehaald. Altijd zonder opgeslagen versie (X-No-Cache), zodat we de pagina
# krijgen zoals die op dat moment live staat. Lukt het niet, dan wordt dat land "niet opgehaald".
LEZER = "https://r.jina.ai/"
LEZER_TUSSENPOOS = 3.2  # seconden tussen verzoeken: de gratis laag staat ~20 per minuut toe
_lezer_slot = __import__("threading").Lock()
_lezer_laatste = 0.0


def via_lezer(url: str, formaat: str = "html") -> str:
    """Haalt `url` live op via de leesdienst en geeft de HTML terug."""
    global _lezer_laatste
    kop = {"X-Return-Format": formaat, "X-No-Cache": "true", "X-Timeout": "60"}
    for poging in range(3):
        with _lezer_slot:
            wacht = LEZER_TUSSENPOOS - (time.monotonic() - _lezer_laatste)
            if wacht > 0:
                time.sleep(wacht)
            _lezer_laatste = time.monotonic()
        try:
            r = _sessie.get(LEZER + url, headers=kop, timeout=90)
        except requests.RequestException as e:
            if poging == 2:
                raise OphaalFout(f"leesdienst {url}: {type(e).__name__}", None) from e
            continue
        if r.status_code == 200 and len(r.content) > 2000:
            return r.content.decode("utf-8", errors="replace")
        if r.status_code in (429, 503) and poging < 2:
            time.sleep(20 * (poging + 1))
            continue
        reden = " ".join(r.text.split())[:160] if r.text else ""
        raise OphaalFout(f"leesdienst {url}: HTTP {r.status_code}" + (f" ({reden})" if reden else ""), r.status_code)
    raise OphaalFout(f"leesdienst {url}: geen antwoord", None)
