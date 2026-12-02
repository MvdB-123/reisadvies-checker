import pytest


@pytest.fixture(autouse=True)
def geen_wachttijd(monkeypatch):
    """Herhaalpogingen wachten in de tests niet echt."""
    from reisadvies.sources import au, ie

    monkeypatch.setattr(au.time, "sleep", lambda s: None)
    monkeypatch.setattr(ie.time, "sleep", lambda s: None)


@pytest.fixture(autouse=True)
def geen_export(monkeypatch):
    """De Australische export niet echt ophalen in de tests."""
    from reisadvies.sources import au

    monkeypatch.setattr(au, "_export", lambda: {})
