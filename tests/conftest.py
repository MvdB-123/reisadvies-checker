import pytest


@pytest.fixture(autouse=True)
def geen_wachttijd(monkeypatch):
    """Herhaalpogingen wachten in de tests niet echt."""
    from reisadvies.sources import au, ie

    monkeypatch.setattr(au.time, "sleep", lambda s: None)
    monkeypatch.setattr(ie.time, "sleep", lambda s: None)
