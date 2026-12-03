"""Dubbelzinnige landnamen: Congo (CG/CD) en Georgia (land of Amerikaanse staat)."""
from datetime import UTC, datetime
from email.utils import format_datetime

from reisadvies import signalen


def _rss(koppen):
    nu = format_datetime(datetime.now(UTC))
    items = "".join(
        f"<item><title>{k} - Reuters</title><link>https://x/{i}</link><pubDate>{nu}</pubDate>"
        f'<source url="https://www.reuters.com">Reuters</source></item>'
        for i, k in enumerate(koppen)
    )
    return f"<rss><channel>{items}</channel></rss>"


def _nieuws(monkeypatch, iso, koppen):
    monkeypatch.setattr(signalen.http, "text", lambda *_a, **_k: _rss(koppen))
    monkeypatch.setattr(signalen.time, "sleep", lambda *_a: None)
    monkeypatch.setattr(signalen, "directe_links", lambda _iso: {})
    signalen.nieuws.cache_clear()
    return [s.kop for s in signalen.nieuws(iso)[0]]


def test_congo_zonder_toevoeging_is_dr_congo(monkeypatch):
    koppen = ["Rebels advance in Congo as thousands flee", "Rebels attack Brazzaville suburb"]
    assert _nieuws(monkeypatch, "CG", koppen) == ["Rebels attack Brazzaville suburb"]
    assert "Rebels advance in Congo as thousands flee" in _nieuws(monkeypatch, "CD", koppen)


def test_georgia_tech_is_niet_georgie(monkeypatch):
    koppen = ["Mississippi State attack tops Georgia Tech", "Police clash with protesters in Georgia"]
    assert _nieuws(monkeypatch, "GE", koppen) == ["Police clash with protesters in Georgia"]
