"""Eén plek voor HTTP: vaste, eerlijke User-Agent, time-outs en een korte cache in het geheugen."""

from __future__ import annotations

import time

import requests

USER_AGENT = "reisadvies-checker/0.1 (prototype; vergelijking reisadviezen)"
TIMEOUT = 30
CACHE_SECONDEN = 15 * 60
POGINGEN = 3  # bij verbindingsfouten; een HTTP-foutcode wordt niet herhaald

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
    for poging in range(POGINGEN):
        try:
            r = _sessie.get(url, timeout=TIMEOUT)
            break
        except requests.RequestException as e:
            if poging == POGINGEN - 1:
                raise OphaalFout(f"{url}: {type(e).__name__}: {e}") from e
            time.sleep(2 * (poging + 1))
    if r.status_code != 200:
        raise OphaalFout(f"{url}: HTTP {r.status_code}", r.status_code)
    r.encoding = r.encoding or "utf-8"
    if cache:
        _cache[url] = (nu, r)
    return r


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
