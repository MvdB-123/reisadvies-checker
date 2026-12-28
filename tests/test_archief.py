"""Archief (verzoek eigenaar 04-12-2026): elke kop één keer, tellen per land, periode en thema; terugkijken."""
from datetime import UTC, datetime, timedelta

from reisadvies import archief, melding
from reisadvies.signalen import Signaal

NU = datetime(2026, 12, 4, 7, 0, tzinfo=UTC)


def _sig(iso, kop, url):
    return Signaal("nieuws", iso, NU - timedelta(hours=2), kop, url, "Reuters")


def _ronde(per_land, gezien_tijd):
    sig = {iso: {"items": [], "nieuws": lijst} for iso, lijst in per_land.items()}
    gezien = {f"nieuws|{s.url}": gezien_tijd for lijst in per_land.values() for s in lijst}
    return {"tijd": NU.isoformat(), "nieuws": archief.records(sig, gezien), "wijzigingen": []}


def test_elke_kop_een_keer_en_tellen(tmp_path):
    r1 = _ronde({"TR": [_sig("TR", "Magnitude 5.5 earthquake strikes central Turkey", "https://a/1")],
                 "ID": [_sig("ID", "Protesters clash with police in Papua", "https://a/2")]},
                "2026-12-03T06:24:00+00:00")
    assert archief.bij(tmp_path, r1) == (2, 0)
    assert archief.bij(tmp_path, r1) == (0, 0)  # testronde: geen dubbelingen
    r2 = _ronde({"TR": [_sig("TR", "Floods hit Antalya after heavy rain", "https://a/3")]},
                "2026-12-04T06:24:00+00:00")
    assert archief.bij(tmp_path, r2, ("2026-12-04", "# melding")) == (1, 0)
    assert (tmp_path / "meldingen" / "2026-12-04.md").read_text() == "# melding"
    uit = archief.tel(tmp_path, land="TR", van="2026-12-01", tot="2026-12-31")
    assert uit.startswith("2 koppen, 2026-12-03 t/m 2026-12-04") and "Turkije (TR)" in uit
    assert archief.tel(tmp_path, zoek="protest").startswith("1 koppen")
    assert archief.tel(tmp_path, van="2026-12-05") == "Geen koppen gevonden."


def test_thema_uit_de_trefwoorden():
    assert archief.themas("Magnitude 5.5 earthquake strikes central Turkey")
    assert archief.themas("Turkey hosts trade fair") == []


def test_wijzigingen_een_keer(tmp_path):
    w = {"tijd": NU.isoformat(), "iso": "OM", "naam": "Oman", "regels": ["Canada: landelijk oranje → geel"]}
    assert archief.bij(tmp_path, {"nieuws": [], "wijzigingen": [w]}) == (0, 1)
    assert archief.bij(tmp_path, {"nieuws": [], "wijzigingen": [w]}) == (0, 0)


def test_bord_van_de_dag_is_de_melding_van_8_uur_en_terugkijken(tmp_path):
    g = {"gezien": {}, "wijzigingen": []}
    for dag, uur in [(1, 7), (2, 7), (3, 7)]:
        melding.schrijf(tmp_path, g, f"Signalen {dag}", f"mail {dag}", datetime(2026, 12, dag, uur, tzinfo=UTC),
                        dagelijks=True)
    melding.schrijf(tmp_path, g, "Signalen 3", "testronde 3", datetime(2026, 12, 3, 14, tzinfo=UTC))
    assert g["meldingen"]["2026-12-03"]["md"] == "mail 3"  # een losse ronde overschrijft de mail niet
    html = (tmp_path / "melding.html").read_text()
    assert "mail 3" in html and 'id="f-dag"' in html and "meldingen/2026-12-01.html" in html
    assert "mail 1" in (tmp_path / "meldingen" / "2026-12-01.html").read_text()
    assert "../melding.html" in (tmp_path / "meldingen" / "2026-12-02.html").read_text()


def test_werk_bij_houdt_de_meldingen():
    vorige = {"gezien": {}, "wijzigingen": [], "meldingen": {"2026-12-03": {"titel": "t", "md": "m"}}}
    assert melding.werk_bij(vorige, NU, {}, [])["meldingen"] == vorige["meldingen"]


def test_archief_krijgt_alle_voorvallen_niet_alleen_de_5_van_het_bord(tmp_path):
    alle = [_sig("TR", f"Protest number {n} in Istanbul", f"https://a/p{n}") for n in range(8)]
    sig = {"TR": {"items": [], "nieuws": alle[:5]}}
    gezien = {f"nieuws|{s.url}": "2026-12-03T06:24:00+00:00" for s in alle[:5]}
    r = archief.records(sig, gezien, NU.isoformat(), {"TR": alle})
    assert len(r) == 8 and r[7]["eerst_gezien"] == NU.isoformat()
    assert archief.bij(tmp_path, {"nieuws": r, "wijzigingen": []}) == (8, 0)


def test_na_de_mail_bovenaan_het_bord(tmp_path):
    from datetime import timedelta

    mailtijd = datetime(2026, 12, 28, 6, 24, tzinfo=UTC)
    later = datetime(2026, 12, 28, 11, 30, tzinfo=UTC)
    def sig(iso, kop, url, tijd):
        s = _sig(iso, kop, url)
        s.datum = tijd
        return s
    oud = sig("CU", "US warship spotted off Cuba", "https://a/oud", mailtijd - timedelta(hours=1))
    nieuw = sig("CU", "Trump says US military launched strike on Cuba", "https://a/nieuw", mailtijd + timedelta(hours=1))
    g = {"gezien": {"nieuws|https://a/oud": mailtijd.isoformat()}, "wijzigingen": []}
    assert melding.na_de_mail(g, later, {}) is None  # nog geen mail vandaag
    melding.schrijf(tmp_path, g, "Signalen", "## Prio-landen\n- mail van vanochtend", mailtijd, dagelijks=True)
    assert "Na de mail" not in (tmp_path / "melding.html").read_text()

    g["gezien"]["nieuws|https://a/nieuw"] = later.isoformat()
    alle = {"CU": {"items": [], "nieuws": [nieuw, oud]}}
    na = melding.na_de_mail(g, later, alle)
    assert "bijgewerkt om 12:30" in na and "launched strike on Cuba" in na and "warship" not in na
    melding.schrijf(tmp_path, g, "Signalen", "proefronde", later, na=na)
    html = (tmp_path / "melding.html").read_text()
    assert html.index("Na de mail") < html.index("launched strike on Cuba") < html.index("mail van vanochtend")
    assert 'id="na-land-CU"' in html and "proefronde" not in html

    # Dezelfde kop met een andere link stond al in de mail: niet nog eens.
    g["meldingen"]["2026-12-28"]["md"] += "\n    - 08:00 · Reuters: [Trump says US military launched strike on Cuba](https://b)"
    assert "Niets nieuws gevonden sinds de mail" in melding.na_de_mail(g, later, alle)

    leeg = melding.na_de_mail(g, later, {"CU": {"items": [], "nieuws": [oud]}})
    assert "Niets nieuws gevonden sinds de mail" in leeg
