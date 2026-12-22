"""Officiële weerdiensten buiten Europa (WMO-register): alleen 'Extreme' (akkoord eigenaar 22-12-2026)."""
from datetime import UTC, datetime

from reisadvies.signalen import _cap_links, _cap_waarschuwing, _weerdienst_groepen


def _cap(ernst="Extreme", soort="lluvia tormenta eléctrica", gebied="Guayas", sent="2026-12-20T17:03:49-05:00",
         status="Actual", soort_bericht="Alert", taal="es-EC", kop="LLUVIAS Y TORMENTAS ELÉCTRICAS"):
    return f"""<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2"><sent>{sent}</sent><status>{status}</status>
    <msgType>{soort_bericht}</msgType><info><language>{taal}</language><event>{soort}</event>
    <severity>{ernst}</severity><headline>{kop}</headline><area><areaDesc>{gebied}</areaDesc></area></info></alert>"""


def test_alleen_extreme_actueel():
    assert _cap_waarschuwing(_cap())["soort"] == "lluvia tormenta eléctrica"
    assert _cap_waarschuwing(_cap(ernst="Severe")) is None
    assert _cap_waarschuwing(_cap(status="Exercise")) is None
    assert _cap_waarschuwing(_cap(soort_bericht="Cancel")) is None


def test_engelse_info_voorrang_en_namespace():
    tekst = """<cap:alert><cap:sent>2026-12-22T09:09:13+04:00</cap:sent><cap:status>Actual</cap:status>
    <cap:msgType>Alert</cap:msgType>
    <cap:info><cap:language>fr</cap:language><cap:event>Pluie</cap:event><cap:severity>Extreme</cap:severity>
    <cap:headline>Avis de fortes pluies</cap:headline></cap:info>
    <cap:info><cap:language>en</cap:language><cap:event>Heavy rain</cap:event><cap:severity>Extreme</cap:severity>
    <cap:headline>Heavy Rain Warning for Rodrigues</cap:headline><cap:area><cap:areaDesc>Rodrigues</cap:areaDesc>
    </cap:area></cap:info></cap:alert>"""
    w = _cap_waarschuwing(tekst)
    assert w["kop"] == "Heavy Rain Warning for Rodrigues" and w["gebieden"] == ["Rodrigues"]


def test_per_soort_en_dag_een_signaal():
    a = _cap_waarschuwing(_cap(gebied="Guayas", sent="2026-12-20T17:00:00-05:00"))
    b = _cap_waarschuwing(_cap(gebied="Manabí", sent="2026-12-20T15:00:00-05:00"))
    c = _cap_waarschuwing(_cap(gebied="Esmeraldas", sent="2026-12-21T09:00:00-05:00"))
    uit = _weerdienst_groepen("Ecuador", [("https://x/a.xml", a), ("https://x/b.xml", b), ("https://x/c.xml", c)])
    assert len(uit) == 2
    eerste = min(uit, key=lambda s: s.datum)
    assert eerste.url == "https://x/b.xml" and eerste.tekst == "Areas: Manabí, Guayas."
    assert eerste.kop == "LLUVIAS Y TORMENTAS ELÉCTRICAS" and eerste.land == "Ecuador"


def test_links_uit_feed_alleen_recent():
    feed = """<rss><channel>
    <item><title>a</title><link>https://x/nieuw.xml</link><pubDate>Mon, 21 Dec 2026 06:13:47 +0500</pubDate></item>
    <item><title>b</title><link>https://x/oud.xml</link><pubDate>Sat, 24 Oct 2026 15:47:00 +0300</pubDate></item>
    <item><title>c</title><link>https://x/zonder.xml</link></item>
    </channel></rss>"""
    links = _cap_links(feed, datetime(2026, 12, 19, tzinfo=UTC))
    assert links == ["https://x/nieuw.xml", "https://x/zonder.xml"]


def test_taal_van_de_kop_voor_deepl():
    w = _cap_waarschuwing(_cap())
    s = _weerdienst_groepen("Ecuador", [("https://x/a.xml", w)])[0]
    assert s.taal == "es"
