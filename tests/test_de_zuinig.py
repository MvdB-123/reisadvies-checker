"""14-12-2026: Duitsland zuiniger ophalen; details alleen opnieuw bij een andere lastModified."""

from reisadvies import http
from reisadvies.sources import de


def _opzet(monkeypatch, vorige_lm, nu_lm):
    de.index.cache_clear()
    de.VORIGE.clear()
    de.OPGEHAALD.clear()
    de.HERGEBRUIKT.clear()
    kort = {"countryCode": "XX", "lastModified": nu_lm, "countryName": "Testland"}
    oud = {**kort, "lastModified": vorige_lm, "title": "oud", "content": "<p>Oude tekst.</p>"}
    nieuw = {**kort, "title": "nieuw", "content": "<p>Nieuwe tekst.</p>"}
    de.VORIGE["123"] = oud
    opgevraagd = []

    def json_(url):
        opgevraagd.append(url)
        return {"response": {"123": kort}} if url == de.API else {"response": {"123": nieuw}}

    monkeypatch.setattr(http, "json", json_)
    return opgevraagd


def test_ongewijzigd_niet_opnieuw(monkeypatch):
    opgevraagd = _opzet(monkeypatch, 100, 100)
    adv = de.ophalen("XX")
    assert opgevraagd == [de.API]
    assert adv.brontekst == "oud"
    assert "123" in de.HERGEBRUIKT and de.OPGEHAALD["123"]["title"] == "oud"


def test_gewijzigd_wel_opnieuw(monkeypatch):
    opgevraagd = _opzet(monkeypatch, 100, 200)
    adv = de.ophalen("XX")
    assert opgevraagd == [de.API, f"{de.API}/123"]
    assert adv.brontekst == "nieuw"
    de.index.cache_clear()
