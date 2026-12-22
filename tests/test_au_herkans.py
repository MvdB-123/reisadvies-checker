"""Australië: mislukte export aan het eind van de ronde nog één keer proberen (afspraak eigenaar 22-12-2026)."""
import json

from reisadvies.sources import au


def test_herkans_export(monkeypatch):
    antwoorden = []
    monkeypatch.setattr(au.time, "sleep", lambda s: None)
    monkeypatch.setattr(au, "MIN_LANDEN", 1)

    def lezer(url, formaat="html"):
        if not antwoorden:
            raise au.http.OphaalFout("leesdienst: HTTP 422", 422)
        return antwoorden.pop()

    monkeypatch.setattr(au.http, "via_lezer", lezer)
    au._export_eenmaal.cache_clear()
    assert au._export_eenmaal() == {}  # begin van de ronde: drie pogingen, niets
    antwoorden.append(json.dumps([{"field_url": "https://www.smartraveller.gov.au/destinations/americas/cuba"}]))
    assert au.herkans_export() is True
    assert "https://www.smartraveller.gov.au/destinations/americas/cuba" in au._export_eenmaal()
    assert au.herkans_export() is False  # al binnen: niets opnieuw
    au._export_eenmaal.cache_clear()
