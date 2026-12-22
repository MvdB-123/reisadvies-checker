"""Meteoalarm: alleen code rood, één signaal per soort weer en dag (akkoord eigenaar 22-12-2026)."""
from reisadvies.signalen import _meteoalarm_feed


def _entry(ernst, gebied, code, event="Extreme wind warning", sent="2026-12-19T06:00:00+00:00",
           onset="2026-12-19T12:00:00+00:00", titel="Red Wind Warning issued for Spain"):
    return f"""<entry>
    <link title="{gebied}" href="https://meteoalarm.org?geocode=EMMA_ID:{code}" hreflang="en"/>
    <cap:areaDesc>{gebied}</cap:areaDesc>
    <cap:event>{event}</cap:event>
    <cap:sent>{sent}</cap:sent>
    <cap:onset>{onset}</cap:onset>
    <cap:severity>{ernst}</cap:severity>
    <cap:status>Actual</cap:status>
    <title>{titel} - {gebied}</title>
  </entry>"""


def test_alleen_code_rood_en_samengevoegd():
    feed = "<feed>" + "".join([
        _entry("Extreme", "Litoral cántabro", "ES001", sent="2026-12-19T07:00:00+00:00"),
        _entry("Extreme", "Litoral de Asturias", "ES002"),
        _entry("Severe", "Litoral de Lugo", "ES003", titel="Orange Wind Warning issued for Spain"),
        _entry("Extreme", "Litoral de Asturias", "ES002", event="Extreme coastal event warning",
               titel="Red Coastalevent Warning issued for Spain"),
        _entry("Extreme", "Litoral de Asturias", "ES002", onset="2026-12-20T06:00:00+00:00",
               sent="2026-12-20T05:00:00+00:00"),
    ]) + "</feed>"
    uit = sorted(_meteoalarm_feed(feed, "Spain"), key=lambda s: (s.datum, s.kop))
    assert len(uit) == 3  # wind 19-12, kust 19-12, wind 20-12; oranje niet
    wind = uit[1] if "Wind" in uit[1].kop else uit[0]
    assert wind.kop == "Red Wind Warning issued for Spain - Litoral de Asturias"  # letterlijk, de eerste
    assert wind.tekst == "Areas: Litoral de Asturias, Litoral cántabro."
    assert wind.ernst == "rood" and wind.land == "Spain"
    assert len({s.url for s in uit}) == 3  # een volgende dag is een nieuw signaal


def test_geen_rood_geen_signaal():
    assert _meteoalarm_feed("<feed>" + _entry("Moderate", "Madrid", "ES010") + "</feed>", "Spain") == []
