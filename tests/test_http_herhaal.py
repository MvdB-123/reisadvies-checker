"""15-12-2026: tijdelijke weigering één keer herhalen; dezelfde fout niet 225 keer opnieuw vragen."""

from reisadvies import http


class _R:
    def __init__(self, status):
        self.status_code = status
        self.encoding = "utf-8"
        self.content = b"ok"


def test_tijdelijk_een_keer_herhaald(monkeypatch):
    antwoorden = [_R(503), _R(200)]
    monkeypatch.setattr(http, "_haal", lambda url: antwoorden.pop(0))
    monkeypatch.setattr(http, "PAUZE_TIJDELIJK", 0)
    assert http.get("https://overheid.test/a", cache=False).status_code == 200


def test_fout_niet_steeds_opnieuw(monkeypatch):
    http._fouten.clear()
    gevraagd = []
    monkeypatch.setattr(http, "_haal", lambda url: gevraagd.append(url) or _R(403))
    for _ in range(3):
        try:
            http.get("https://overheid.test/index")
        except http.OphaalFout:
            pass
    assert len(gevraagd) == 1
    http._fouten.clear()
