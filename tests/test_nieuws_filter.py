"""Nieuws in Signalen: ruis, landnamen, samenvoegen en 'zie <land>' (opdracht eigenaar 03-12-2026).
Testgevallen: koppen uit de melding van 03-12-2026."""
import sys
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from html import escape
from pathlib import Path

import pytest

from reisadvies import melding, signalen
from reisadvies.signalen import Signaal, bundel, gebeurtenisland
from reisadvies.trefwoorden import CATEGORIEEN, reden_uitgesloten

NU = datetime.now(UTC)


def _rss(koppen):
    nu = format_datetime(NU - timedelta(hours=1))
    items = "".join(
        f"<item><title>{escape(k)} - Reuters</title><link>https://x/{i}</link><pubDate>{nu}</pubDate>"
        f'<source url="https://www.reuters.com">Reuters</source></item>'
        for i, k in enumerate(koppen)
    )
    return f"<rss><channel>{items}</channel></rss>"


def _nieuws(monkeypatch, iso, koppen):
    monkeypatch.setattr(signalen.http, "text", lambda *_a, **_k: _rss(koppen))
    monkeypatch.setattr(signalen.time, "sleep", lambda *_a: None)
    monkeypatch.setattr(signalen, "directe_links", lambda _iso: {})
    signalen.nieuws.cache_clear()
    signalen.UITGEFILTERD.clear()
    return [s.kop for s in signalen.nieuws(iso)[0]]


TABEL = [
    ("Morocco vs Brazil: How & When to Watch the 2026 FIFA U-17 World Cup Round of 16 Clash", "MA", False),
    ("King Grace erupts for career-high 28 as Mississippi State tops Georgia Tech", "GE", False),
    ("EXCLUSIVE: MMG poised to sell Brazilian nickel mine equity stake as it seeks EU approval of Anglo American deal",
     "BR", False),
    ("Phoenix Tailings, St George strike rare earths pact linking Brazil mines to US", "BR", False),
    ("Anglo American sends accumulated water at Chile mine into nearby estuary", "US", False),
    ("The ongoing impacts of the 2024 Vanuatu earthquake", "VU", False),
    ("Thousands flee to Burundi as Kabila-led rebels advance in DR Congo", "CG", False),
    ("Thousands flee to Burundi as Kabila-led rebels advance in DR Congo", "CD", True),
    ("Estonia closes its border with Russia after officials blame Moscow for sabotage", "EE", True),
    ("Russian attacks in Kyiv and Kharkiv kill 14 people, Ukrainian officials say", "UA", True),
    ("Iran threatens to destroy regional energy infrastructure if its own facilities are attacked", "IR", True),
    ("Clashes between Hezbollah supporters and Lebanon security forces erupt for second day in Beirut", "LB", True),
    ("Dozens dead after migrant boat bound for Spain capsizes off Mauritania", "MR", True),
]


@pytest.mark.parametrize("kop,iso,blijft", TABEL)
def test_tabel_03_12(monkeypatch, kop, iso, blijft):
    assert (kop in _nieuws(monkeypatch, iso, [kop])) is blijft


def test_congo_brazzaville_met_eigen_naam(monkeypatch):
    koppen = ["Rebels attack Brazzaville suburb", "Clashes in the Democratic Republic of the Congo"]
    assert _nieuws(monkeypatch, "CG", koppen) == ["Rebels attack Brazzaville suburb"]


def test_sport_weg_met_reden_in_logboek(monkeypatch):
    kop = "Morocco vs Brazil: How & When to Watch the 2026 FIFA U-17 World Cup Round of 16 Clash"
    assert _nieuws(monkeypatch, "MA", [kop]) == []
    assert any(u["kop"] == kop and u["land"] == "MA" and "fifa" in u["reden"] for u in signalen.UITGEFILTERD)


def test_uitgesloten_woord_met_hard_woord_blijft():
    assert reden_uitgesloten("Gunmen kill 40 at World Cup fan zone in Nigeria", 2026) == ""
    assert reden_uitgesloten("17 killed in Indonesia's Papua region in independence anniversary unrest", 2026) == ""
    assert reden_uitgesloten("Nepal hit by worst floods in decades", 2026) == ""
    assert reden_uitgesloten("Worst Ebola outbreak since 2014 hits Congo", 2026) == ""
    assert reden_uitgesloten("Father and priest sentenced to death over murder of girl", 2026).startswith("uitgesloten")
    assert reden_uitgesloten("The ongoing impacts of the 2024 Vanuatu earthquake", 2026) == "terugblik (2024)"


def test_unrest_niet_dubbel():
    woorden = CATEGORIEEN["Onrust en politiek"]
    assert len(woorden) == len(set(woorden))


def test_grenssluiting_vijf_media_een_voorval():
    koppen = [
        ("AP", "Estonia closes its border with Russia after officials blame Moscow for sabotage and arson plots"),
        ("Reuters", "Estonia seals Russia border with concrete blocks, razor wire amid sabotage fears"),
        ("BBC", "Newshour | Estonia closes land border crossings with Russia"),
        ("BBC", "'Like the Berlin Wall': Families react to Estonia closing its border with Russia"),
        ("France 24", "Families say farewell as Estonia shuts its border with Russia"),
    ]
    b = bundel([Signaal("nieuws", "EE", NU - timedelta(hours=i), k, f"https://e/{i}", m)
                for i, (m, k) in enumerate(koppen)])
    assert len(b) == 1 and len(b[0].ook) == 4


def test_scheepsramp_samen_maar_niet_twee_landen_door_elkaar():
    b = bundel([
        Signaal("nieuws", "MR", NU, "Dozens dead after migrant boat bound for Spain capsizes off Mauritania", "https://m/1", "DW"),
        Signaal("nieuws", "MR", NU - timedelta(hours=20),
                "More than 100 killed after boat carrying migrants capsizes off Mauritania", "https://m/2", "Al Jazeera"),
    ])
    assert len(b) == 1


def test_gebeurtenisland():
    assert gebeurtenisland("Dozens dead after migrant boat bound for Spain capsizes off Mauritania", ["ES", "MR"]) == "MR"
    assert gebeurtenisland("UAE pulls out of Sudan peace group as efforts to end war falter", ["SD", "AE"]) == "AE"
    assert gebeurtenisland("Russian attacks in Kyiv and Kharkiv kill 14 people", ["RU", "UA"]) == "UA"


def _melding(per_land):
    sig = {iso: {"items": [], "nieuws": lijst} for iso, lijst in per_land.items()}
    gezien = {f"{s.bron}|{u}": NU.isoformat() for lijst in per_land.values() for s in lijst
              for u in [s.url, *(x[1] for x in s.ook)]}
    return melding.tekst({"gezien": gezien, "wijzigingen": []}, NU, sig)


def test_zelfde_bericht_bij_twee_landen_een_keer_volledig():
    kop = "UAE pulls out of Sudan peace group as efforts to end war falter"
    _, md, aantal = _melding({
        "AE": [Signaal("nieuws", "AE", NU, kop, "https://r/uae", "Reuters")],
        "SD": [Signaal("nieuws", "SD", NU, kop, "https://r/uae", "Reuters")],
    })
    assert md.count(f"[{kop}](https://r/uae)") == 1
    assert f"{kop} -> Zie [Verenigde Arabische Emiraten]({melding.SITE}landen/AE.html)" in md
    assert "landen/SD.html" in md  # Soedan blijft in de lijst staan (regiofilter)
    assert aantal == 1


def test_overlap_via_ook_bij_en_gebeurtenisland_off():
    kop = "Dozens dead after migrant boat bound for Spain capsizes off Mauritania"
    mr = Signaal("nieuws", "MR", NU, kop, "https://dw/1", "DW", ook=[("AP", "https://ap/1", "x")])
    es = Signaal("nieuws", "ES", NU, "Migrant boat bound for Spain capsizes", "https://ap/1", "AP")
    _, md, aantal = _melding({"MR": [mr], "ES": [es]})
    assert f"[{kop}](https://dw/1)" in md
    assert f"-> Zie [Mauritanië]({melding.SITE}landen/MR.html)" in md
    assert aantal == 1


def test_doc_trefwoorden_bij_de_tijd():
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    import trefwoorden_doc

    assert trefwoorden_doc.DOC.read_text(encoding="utf-8") == trefwoorden_doc.maak(), \
        "docs/trefwoorden.md is verouderd: draai python scripts/trefwoorden_doc.py"
