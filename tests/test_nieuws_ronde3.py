"""Aanvulling 'Signalen verbeteren' ronde 3 (03-12-2026): getoonde kop, gedeelde gebeurtenissen, "zie", ruis.
Testinvoer: koppen uit de melding 'Nieuw sinds 02-12-2026 13:13'."""
from datetime import UTC, datetime, timedelta

import pytest

from reisadvies import melding
from reisadvies.signalen import Signaal, bundel, gebeurtenisland
from reisadvies.trefwoorden import reden_uitgesloten

NU = datetime(2026, 12, 3, 12, 13, tzinfo=UTC)
LANDEN = ["TH", "MM", "KH", "MX", "US", "RU", "UA", "AU", "PS", "GR", "IT", "SD", "AE", "ID", "CA", "NO"]


def sig(iso, kop, uren=0.0, bron="Reuters", url=None, ook=()):
    return Signaal("nieuws", iso, NU - timedelta(hours=uren), kop, url or f"https://{iso}/{abs(hash(kop))}", bron,
                   ook=list(ook))


def _melding(per_land):
    alle = {iso: {"items": [], "nieuws": []} for iso in LANDEN}
    for iso, lijst in per_land.items():
        alle[iso]["nieuws"] = lijst
    gezien = {f"{s.bron}|{u}": NU.isoformat() for lijst in per_land.values() for s in lijst
              for u in [s.url, *(x[1] for x in s.ook)]}
    return melding.tekst({"gezien": gezien, "wijzigingen": []}, NU, alle)[1]


def _blok(md, iso):
    return md.split(f"({melding.SITE}landen/{iso}.html)**")[1].split("\n- **")[0].split("\n#")[0]


# --- Prioriteit 1: de getoonde kop is de ernstigste -----------------------------------------------------------
def test_papoea_ernstigste_kop_geen_staatsgebonden_bron():
    b = bundel([
        sig("ID", "Twenty-nine fuel stations resume operations after unrest in Papua", bron="Antara (staatsgebonden)"),
        sig("ID", "Death toll from Papua riots rises to 10, officials say", uren=8),
        sig("ID", "17 killed in Indonesia's Papua region in independence anniversary unrest", uren=20,
            bron="Al Jazeera"),
    ])
    assert len(b) == 1
    assert b[0].kop == "17 killed in Indonesia's Papua region in independence anniversary unrest"
    assert len(b[0].ook) == 2


def test_canada_ernstigste_kop():
    b = bundel([
        sig("CA", "CBC's Aarti Pole speaks to Curtis Carmichael on AI-assisted cyberattack detected on Canada's "
                  "government networks", bron="CBC News"),
        sig("CA", "At least 125,000 files stolen from Global Affairs Canada system in cyberattack", uren=5,
            bron="CBC News"),
        sig("CA", "Canada confirms government data stolen in cyberattack as Carney warns of AI threat", uren=9,
            bron="AP"),
    ])
    assert len(b) == 1
    assert b[0].kop == "At least 125,000 files stolen from Global Affairs Canada system in cyberattack"


def test_zonder_verschil_de_nieuwste():
    b = bundel([
        sig("UA", "Russia strikes shopping center in Kyiv, killing at least 4, injuring 26", uren=3),
        sig("UA", "Russian strike on Kyiv shopping mall kills four, after days of deadly attacks"),
    ])
    assert b[0].kop == "Russian strike on Kyiv shopping mall kills four, after days of deadly attacks"


# --- Prioriteit 2: gedeelde gebeurtenissen en 'from/border' ---------------------------------------------------
P2 = [
    ("Thai troops tighten border security after gunfire from Myanmar damages four homes", ["MM", "TH"], "TH"),
    ("Thai military tests automated system for Cambodia border fence", ["KH", "TH"], "TH"),
    ("Russian State TV Journalist Detained in United States, Embassy Says", ["RU"], "US"),
    ("IN BRIEF: Russia's Channel One correspondent detained in US", ["RU"], "US"),
]


@pytest.mark.parametrize("kop,houders,verwacht", P2)
def test_gebeurtenisland_ronde3(kop, houders, verwacht):
    assert gebeurtenisland(kop, houders, ["US", "RU", "TH", "MM", "KH"]) == verwacht


def test_thailand_volledig_zie_bij_myanmar():
    kop = "Thai troops tighten border security after gunfire from Myanmar damages four homes"
    md = _melding({"TH": [sig("TH", kop, url="https://k/th", bron="Khaosod English")],
                   "MM": [sig("MM", kop, url="https://k/th", bron="Khaosod English")]})
    assert f"[{kop}](https://k/th)" in _blok(md, "TH")
    assert f"{kop} -> Zie [Thailand]({melding.SITE}landen/TH.html)" in _blok(md, "MM")


def test_storm_volledig_bij_beide_landen():
    mx = sig("MX", "Mud, debris on roads, cars scattered in Mexico border city by storm which also impacted California",
             url="https://ap/mx", bron="AP")
    us = sig("US", "A powerful storm hits Southern California, in photos", uren=3, url="https://ap/us", bron="AP",
             ook=[("AP", "https://ap/mx", mx.kop)])
    md = _melding({"MX": [mx], "US": [us]})
    assert "-> Zie [" not in md
    assert "(https://ap/mx)" in _blok(md, "MX") and "(https://ap/us)" in _blok(md, "US")


def test_journalist_in_vs_samen_en_bij_de_vs():
    b = bundel([
        sig("RU", "Russian State TV Journalist Detained in United States, Embassy Says", bron="The Moscow Times"),
        sig("RU", "IN BRIEF: Russia's Channel One correspondent detained in US", uren=2, bron="TASS (staatsgebonden)"),
        sig("RU", "Russia says detained Japanese reporter was not operating as a journalist", uren=18,
            bron="Al Jazeera"),
    ])
    assert len(b) == 2
    md = _melding({"RU": b})
    assert "[Russian State TV Journalist Detained in United States, Embassy Says]" in _blok(md, "US")
    assert "-> Zie [Verenigde Staten]" in _blok(md, "RU")


# --- Prioriteit 3: elke "zie" wijst naar een getoonde kop, één per voorval --------------------------------------
def test_zie_wijst_naar_getoonde_kop_en_eigen_kop_onder_ook_bij():
    ps = sig("PS", "Pope Leo XIV condemns Israeli settlers' attacks on West Bank churches, and other Mideast news",
             url="https://ap/ps", bron="AP")
    gr = sig("GR", "Greek Jewish community condemns settler attacks on West Bank churches", uren=4,
             url="https://k/gr", bron="Kathimerini (ekathimerini)", ook=[("AP", "https://ap/ps", ps.kop)])
    md = _melding({"PS": [ps], "GR": [gr]})
    assert f"{gr.kop} -> Zie [Palestijnse gebieden]({melding.SITE}landen/PS.html)" in _blok(md, "GR")
    assert "[Kathimerini (ekathimerini)](https://k/gr)" in _blok(md, "PS")


def test_een_zie_per_voorval():
    ae = bundel([
        sig("AE", "United Arab Emirates quits US-led Sudan peace group, citing lack of consensus as war grinds on",
            uren=1, bron="AP", url="https://ap/ae"),
        sig("AE", "UAE pulls out of Sudan 'Quad' mediation group that has been leading efforts to end fighting",
            uren=1.1, bron="DW"),
    ])
    sd = [sig("SD", ae[0].kop, uren=1, bron="AP", url="https://ap/ae"),
          sig("SD", "US urges Sudan ceasefire as UAE withdraws from Quad group set up to end war", uren=4,
              bron="Al Jazeera")]
    md = _melding({"AE": ae, "SD": sd})
    assert _blok(md, "SD").count("-> Zie [Verenigde Arabische Emiraten]") == 1


# --- Prioriteit 4: ruis ---------------------------------------------------------------------------------------
P4_WEG = [
    "UAE's 55th Eid Al Etihad: Where to watch fireworks, drone shows and parades",
    "Old-Fashioned Turf War May Decide New York Senate Leadership Battle",
    "Israel's Heisenberg? Physics lecturer arrested on suspicion of running drug lab",
    "Nvidia contradiction, Epstein vote, gun rights and Hezbollah protests",
    "Dubai retains world's busiest international airport title in 2026 despite regional war",
    "For the Sake of Delta's Eyes (3): The Egyptian surgeons and the dead Britain never named",
    "California officials vote to strip John Wayne's name from airport",
]
P4_BLIJFT = [
    # Besluit eigenaar 03-12-2026: drones bij een aanval of in militaire/veiligheidscontext blijven staan.
    "Tinder, drones and threats put Norway's defence industry on alert",
    "Military releases footage of drone strike on Russian Uragan in Donetsk region",
    "Two explosions rock Mexico's Zacatecas state amid cartel turf war",
    "Russia strikes Kyiv, Kharkiv, Odesa overnight",
    "Floods, landslides, power cuts hit Nepal",
]


@pytest.mark.parametrize("kop", P4_WEG)
def test_ruis_ronde3_weg(kop):
    assert reden_uitgesloten(kop, 2026) != ""


@pytest.mark.parametrize("kop", P4_BLIJFT)
def test_ronde3_blijft(kop):
    assert reden_uitgesloten(kop, 2026) == ""


def test_ambassadeur_bepaalt_land_niet():
    kop = "VIDEO: Ukraine's Ambassador to Australia responds to Russia's latest attacks on Kyiv"
    assert gebeurtenisland(kop, ["AU"], ["UA", "RU"]) == "UA"


def test_novoshakhtinsk_is_rusland():
    kop = "Novoshakhtinsk oil refinery's tank farm almost completely destroyed by Ukrainian strikes – media"
    assert gebeurtenisland(kop, ["UA"], ["RU"]) == "RU"
