"""Nederlandse vertaling van de brontekst, vooraf gemaakt met DeepL API Free en bewaard.

Alleen met een gratis sleutel (eindigt op ':fx', adres api-free.deepl.com): een betaalde sleutel gebruiken we
bewust niet, zodat er nooit kosten kunnen ontstaan. De sleutel staat als geheim in GitHub (DEEPL_API_KEY) en
komt nergens in de pagina of in de logboeken.

De limiet van het gratis abonnement is 500.000 tekens per maand. We houden een marge aan en vragen bij het
begin van elke ronde bij DeepL zelf hoeveel er al gebruikt is. Wat nog niet vertaald is, krijgt de DeepL-link
en de vertaalknop van de browser.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import requests

ADRES = "https://api-free.deepl.com/v2"
TAALCODES = {"en": "EN", "fr": "FR", "de": "DE", "da": "DA", "sv": "SV", "es": "ES"}
# 28-12-2026: van 90% naar 98%. Bij 90% stopten de vertalingen op 25-12, terwijl er nog 100.000 tekens over waren.
# Een gratis sleutel kan geen kosten maken: voorbij de limiet weigert DeepL alleen.
MARGE = 0.98  # gebruik nooit meer dan 98% van de maandlimiet
MAX_PER_RONDE = 120_000  # tekens per ronde: er loopt er meer dan één per dag, en het vult zich geleidelijk
BATCH = 40  # teksten per verzoek (DeepL staat er 50 toe)
MAX_BATCH_TEKENS = 30_000  # ruim onder de grens van 128 KiB per verzoek


def sleutel(taal: str, tekst: str) -> str:
    """Zelfde tekst in dezelfde taal = zelfde sleutel; witruimte telt niet."""
    return hashlib.sha1(f"{taal}\n{' '.join(tekst.split())}".encode()).hexdigest()[:20]


class Vertalingen:
    """Opgeslagen vertalingen (sleutel -> Nederlandse tekst), met een teller van de tekens van deze ronde."""

    def __init__(self, pad: Path | None = None):
        self.pad = pad
        self.data: dict[str, str] = {}
        self.deze_ronde = 0
        self.gemist = 0  # teksten die deze ronde niet vertaald konden worden (voor 'Controle van de tool')
        if pad and pad.exists():
            try:
                self.data = json.loads(pad.read_text(encoding="utf-8")).get("vertalingen", {})
            except (ValueError, AttributeError):
                self.data = {}

    def zoek(self, taal: str, tekst: str) -> str | None:
        return self.data.get(sleutel(taal, tekst))

    def bewaar(self) -> None:
        if self.pad:
            self.pad.write_text(
                json.dumps({"vertalingen": self.data}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
            )


class DeepL:
    """Dunne laag om de DeepL-API. `post` en `get` zijn te vervangen, zodat de tests geen netwerk nodig hebben."""

    def __init__(self, api_sleutel: str, post=requests.post, get=requests.get):
        self._k = api_sleutel
        self._post, self._get = post, get

    @property
    def _kop(self) -> dict:
        return {"Authorization": f"DeepL-Auth-Key {self._k}"}

    def gebruik(self) -> tuple[int, int] | None:
        """(gebruikt, limiet) volgens DeepL zelf, of None als dat niet lukt."""
        try:
            r = self._get(f"{ADRES}/usage", headers=self._kop, timeout=30)
            if r.status_code != 200:
                return None
            j = r.json()
            return int(j["character_count"]), int(j["character_limit"])
        except Exception:  # noqa: BLE001 - zonder gebruiksgegevens vertalen we niet
            return None

    def vertaal(self, taal: str, teksten: list[str]) -> list[str] | None:
        """Vertaal naar het Nederlands; None bij een fout (dan stoppen we, zonder de rest te riskeren)."""
        try:
            r = self._post(
                f"{ADRES}/translate",
                headers=self._kop,
                json={
                    "text": teksten,
                    "source_lang": TAALCODES[taal],
                    "target_lang": "NL",
                    "preserve_formatting": True,
                },
                timeout=60,
            )
            if r.status_code != 200:
                return None
            uit = [x["text"] for x in r.json()["translations"]]
            return uit if len(uit) == len(teksten) else None
        except Exception:  # noqa: BLE001
            return None


def maak_deepl(omgeving=os.environ) -> DeepL | None:
    """DeepL alleen met een gratis sleutel (':fx'). Anders: geen vooraf-vertalingen."""
    k = (omgeving.get("DEEPL_API_KEY") or "").strip()
    return DeepL(k) if k.endswith(":fx") else None


def vertaal_nieuwe(
    deepl: DeepL | None, opgeslagen: Vertalingen, gevraagd: list[tuple[str, str]], log=print
) -> int:
    """Vertaal wat nog ontbreekt, in de volgorde van `gevraagd` ((taal, tekst); belangrijkste eerst), binnen het budget.

    Geeft het aantal vertaalde tekens terug."""
    te_doen = {sleutel(taal, tekst) for taal, tekst in gevraagd
               if taal in TAALCODES and tekst.strip()} - opgeslagen.data.keys()
    opgeslagen.gemist = len(te_doen)
    if deepl is None:
        log("Geen gratis DeepL-sleutel ingesteld: geen vooraf-vertalingen.")
        return 0
    gebruik = deepl.gebruik()
    if gebruik is None:
        log("DeepL-verbruik niet op te vragen (sleutel of netwerk): geen vooraf-vertalingen.")
        return 0
    gebruikt, limiet = gebruik
    ruimte = min(int(limiet * MARGE) - gebruikt, MAX_PER_RONDE)
    wachtrij = []
    gezien: set[str] = set()
    for taal, tekst in gevraagd:
        k = sleutel(taal, tekst)
        if taal in TAALCODES and tekst.strip() and k not in opgeslagen.data and k not in gezien:
            gezien.add(k)
            wachtrij.append((taal, tekst))
    log(f"DeepL: {gebruikt:,} van {limiet:,} tekens gebruikt; {len(wachtrij)} teksten te vertalen, ruimte {max(ruimte, 0):,}.")
    gedaan = 0
    per_taal: dict[str, list[str]] = {}
    for taal, tekst in wachtrij:
        if gedaan + len(tekst) > ruimte:
            continue  # past niet meer; een kortere tekst verderop misschien wel
        gedaan += len(tekst)
        per_taal.setdefault(taal, []).append(tekst)
    vertaald = 0
    for taal, teksten in per_taal.items():
        blok: list[str] = []
        tekens = 0
        for tekst in [*teksten, None]:
            if tekst is not None and len(blok) < BATCH and tekens + len(tekst) <= MAX_BATCH_TEKENS:
                blok.append(tekst)
                tekens += len(tekst)
                continue
            if blok:
                uit = deepl.vertaal(taal, blok)
                if uit is None:
                    log("DeepL gaf een fout (limiet of netwerk): gestopt; wat er al is, blijft bewaard.")
                    opgeslagen.deze_ronde += vertaald
                    opgeslagen.gemist = len(te_doen - opgeslagen.data.keys())
                    return vertaald
                for oud, nieuw in zip(blok, uit):
                    opgeslagen.data[sleutel(taal, oud)] = nieuw
                    vertaald += len(oud)
            blok, tekens = ([tekst], len(tekst)) if tekst is not None else ([], 0)
    opgeslagen.deze_ronde += vertaald
    opgeslagen.gemist = len(te_doen - opgeslagen.data.keys())
    log(f"DeepL: {vertaald:,} tekens vertaald.")
    return vertaald
