"""Dagelijkse controle 08-12-2026: alleen wat zeker geen nieuws is."""
import pytest

from reisadvies.trefwoorden import reden_uitgesloten

WEG = [
    "Israel Gaza war | Latest News & Updates",
    "Ukraine War | Latest News & Updates",
    "The Global Story | Will the Iran war derail Vance and Rubio’s 2028 prospects?",
    "Judo: World champion Abe withdraws injured from Tokyo Grand Slam",
]
BLIJFT = [
    "Ukraine war latest: UK to supply Ukraine with new Storm Shadow missiles from January, Burnham says",
    "Newshour | Kremlin accuses UK and France of wanting to prolong Ukraine war",
    "Is Kyiv safe? Russian strike kills 5 in capital",
    "Reports of up to 100 killed in southern Somalia",
]


@pytest.mark.parametrize("kop", WEG)
def test_weg(kop):
    assert reden_uitgesloten(kop, 2026) != ""


@pytest.mark.parametrize("kop", BLIJFT)
def test_blijft(kop):
    assert reden_uitgesloten(kop, 2026) == ""


@pytest.mark.parametrize("kop,weg", [
    # Verzoek eigenaar 09-12-2026: sporttermen uitsluiten.
    ("Socceroos-Argentina clash in Perth sunk amid political row", True),
    ("Mbappé trains indoors as Real Madrid sweats his availability for Arsenal clash", True),
    ("Ethiopian athletics mourns steeplechase medalist Frehiwot Gesese, found dead at home", True),
    ("Rebels seize arsenal of weapons after attack on army base", False),
    ("Striker killed as police fire on protesting miners", False),
])
def test_sporttermen(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


@pytest.mark.parametrize("kop,weg", [
    # 09-12-2026: Typhoon is hier het gevechtsvliegtuig.
    ("Turkish pilot completes first solo Typhoon flight in UK", True),
    ("Turkey buys 20 Eurofighter jets from UK", True),
    ("Typhoon Kalmaegi forces flight cancellations in the Philippines", False),
    ("Typhoon kills 12 in Vietnam, flights grounded", False),
])
def test_typhoon_vliegtuig(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


@pytest.mark.parametrize("kop", ["Typhoon jet crash kills 2 pilots in Saudi Arabia", "Typhoon flights cancelled across Taiwan"])
def test_typhoon_blijft(kop):
    assert reden_uitgesloten(kop, 2026) == ""


def test_maldiven_lokaal_en_male():
    """09-12-2026: lokale bronnen voor de Malediven; 'male chicks' is niet de hoofdstad Malé."""
    from reisadvies.signalen import lokale_bronnen, noemt_land

    assert {"english.sun.mv", "edition.mv"} <= {b["domein"] for b in lokale_bronnen()["MV"]}
    assert not noemt_land("MV", "EU proposes cage ban for poultry, end to systematic killing of male chicks")
    assert noemt_land("MV", "Protest turns violent in Male")
    assert noemt_land("MV", "Bridge will be closed if wind speeds exceed 40mph in Male’ area")


def test_guinea_pigs_niet_guinee():
    """10-12-2026: 'guinea pigs' (cavia's) is niet Guinee."""
    from reisadvies.signalen import noemt_land

    assert not noemt_land("GN", "St Helens murder accused's guinea pigs claim a final insult, court told")
    assert noemt_land("GN", "Guinea junta cracks down on protests in Conakry")


@pytest.mark.parametrize("kop,weg", [
    # Melding 11-12-2026: cricketverslagen zonder het woord 'cricket'.
    ("New Zealand steadies at 148-2 after Starc's first-over strike for Australia on Day 2", True),
    ("Australia take six wickets before lunch", True),
    ("Cyclone kills 12 in Australia's north", False),
])
def test_cricket_1112(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


@pytest.mark.parametrize("kop,weg", [
    # Verzoek eigenaar 11-12-2026: vallende sterren (Marokko) zijn geen schietpartij.
    ("Morocco could see up to 50 shooting stars an hour as the year’s strongest meteor shower peaks this weekend", True),
    ("Shooting at Shooting Star bar kills 3", False),
    ("Police shooting in Rabat leaves 2 dead", False),
])
def test_vallende_sterren(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


@pytest.mark.parametrize("kop,weg", [
    # Melding 12-12-2026: boksen.
    ("Anthony Joshua and Tyson Fury clash in biggest fight in British boxing history", True),
    ("Boxing Day floods hit northern England", False),
])
def test_boksen(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


@pytest.mark.parametrize("kop,weg", [
    # Melding 14-12-2026: de Dode Zee is een plaats.
    ("Youth Ministry Launches 'Blue Jordan' Initiative to Clean Dead Sea Beaches", True),
    ("Two tourists found dead near Dead Sea", False),
    ("Flash floods kill 3 near Dead Sea", False),
])
def test_dode_zee(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


def test_bolivia_in_australie():
    from reisadvies.signalen import noemt_land
    assert not noemt_land("BO", "Bushfire | NEW ENGLAND HWY, BOLIVIA")
    assert noemt_land("BO", "Protests block roads in Bolivia")


@pytest.mark.parametrize("kop,weg", [
    # Verzoek eigenaar 14-12-2026: archeologie hoeft niet.
    ("Storm Reveals Ancient Marble Horse Head", True),
    ("Archaeologists unearth Roman villa after floods in Turkey", True),
    ("Ancient temple collapses in storm, killing 5", False),
    ("Floods hit Ancient city of Petra, tourists evacuated", False),
])
def test_archeologie(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


@pytest.mark.parametrize("kop,weg", [
    # Akkoord eigenaar 14-12-2026: terugblik op een decennium.
    ("How the 1960s shaped Kenya's politics", True),
    ("Worst floods since the 1990s hit Kenya", False),
    ("Fewer tourists than in the 1980s", False),
    ("Kenya plans new railway for the 2020s", False),
    ("1990s war crimes suspect arrested, 3 killed in shootout", False),
])
def test_decennium(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


def test_washington_in_engeland():
    from reisadvies.signalen import noemt_land
    assert not noemt_land("US", "Invasive crayfish found at Washington Wetland Centre")
    assert noemt_land("US", "Storm hits Washington state, thousands without power")


def test_san_francisco_in_chili():
    from reisadvies.signalen import _vermelding, noemt_land
    k = "Anglo American halts discharges from Los Bronces mine into Chile's San Francisco estuary"
    assert _vermelding("US", k)[0] == 0 and not noemt_land("US", k)
    assert noemt_land("CL", k)


@pytest.mark.parametrize("kop,weg", [
    # Verzoek eigenaar 14-12-2026: reistips.
    ("10 child-friendly tourist spots in Indonesia for year-end holidays", True),
    ("Bali's must-visit beaches for the holidays", True),
    ("Tourist spots in Bali closed after volcanic eruption", False),
    ("Tourists killed in attack at popular tourist attraction in Egypt", False),
    ("Tourists stranded as floods hit Thailand", False),
])
def test_reistips(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


@pytest.mark.parametrize("kop,weg", [
    # Verzoek eigenaar 14-12-2026: bankzaken en reistips; een gijzeling bij een toeristische plek blijft.
    ("Banks scramble to block a credit card rate cap as Washington eyes a crackdown", True),
    ("Armed men take hostages in Cartagena, one of Colombia’s top tourist destinations", False),
    ("Israeli raids across West Bank as crackdown widens", False),
])
def test_bank_en_gijzeling(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


def test_woord_van_het_jaar():
    # Proefmelding 15-12-2026.
    assert reden_uitgesloten("Japanese choose 'storm' as nation's word of the year", 2026)


@pytest.mark.parametrize("kop,weg", [
    # Dagelijkse controle 16-12-2026.
    ("'Storm' chosen as Japan's kanji of the year | NHK WORLD-JAPAN News", True),
    ("Ecuador's Jambato toad returned from the dead, now a highway threatens its second extinction", True),
    ("Typhoon kills 12 in Japan", False),
    ("Bodies of the dead returned to families after Gaza strike", False),
])
def test_kanji_en_beeldspraak_dood(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


@pytest.mark.parametrize("kop,weg", [
    # Dagelijkse controle 17-12-2026.
    ("Rohit runs riot against Sri Lanka as India roar back to level series", True),
    ("Riot police clash with protesters in Colombo", False),
    ("Looters run riot after deadly protest in Nairobi", False),
])
def test_runs_riot(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


@pytest.mark.parametrize("kop,weg", [
    # Dagelijkse controle 18-12-2026.
    ("Pakistan v Ireland: Tourists name squad for historic tour of Pakistan", True),
    ("Why chip gaps and a price war with the United States threaten China's AI push", True),
    ("Death squad kills 12 in Haiti", False),
    ("Bomb squad called to Dublin airport after suspicious package found", False),
    ("Price war turns violent as traders clash with police in Lagos market", False),
])
def test_squad_en_prijzenoorlog(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


def test_behind_closed_doors():
    from reisadvies.trefwoorden import reden_uitgesloten
    assert reden_uitgesloten("Marseille handed suspended European ban, ordered to play behind closed doors", 2026)
    # met een ander trefwoord blijft het staan
    assert reden_uitgesloten("UEFA orders Marseille to play behind closed doors amid Levski violence probe", 2026)
    assert not reden_uitgesloten("Talks behind closed doors as protesters killed in capital", 2026)
    assert not reden_uitgesloten("Airport closed after storm", 2026)


def test_sportstatistiek_en_droogte_als_beeldspraak():
    from reisadvies.trefwoorden import reden_uitgesloten
    assert reden_uitgesloten("Marcus Millender scores 20 on 7-of-10 shooting, Georgia beats Gardner-Webb 71-50", 2026)
    assert reden_uitgesloten("New Zealand eye drought-breaking victory in second test against Australia", 2026)
    # echte schietpartij en echte droogte blijven
    assert not reden_uitgesloten("Mass shooting at mall in Georgia kills 3", 2026)
    assert not reden_uitgesloten("Drought-hit Fiji extends state of disaster by 30 days", 2026)


def test_dronesport():
    assert reden_uitgesloten("Video. French pilot Killian Rousseau wins Drone Racing World Cup in Macau", 2026)
    assert not reden_uitgesloten("Drone attack hits Macau casino, three killed", 2026)


@pytest.mark.parametrize("kop,weg", [
    # Verzoek eigenaar 22-12-2026.
    ("Morocco's Airports Handle More Than 36 Million Passengers by End-November 2026", True),
    ("Morocco joins 38-country airport operation that seizes 1.36 tonnes of drugs", True),
    ("20 million liters of waste from tequila production have spilled into a Jalisco stream, killing fish", True),
    ("Morocco-Spain ferry disruptions continue after Storm Diane generates 21-meter waves off Galicia", False),
    ("Airport handled 2 million passengers before strike shut terminals", False),
    ("Police seize 2 tonnes of cocaine at airport after shootout kills 3", False),
])
def test_passagiers_drugsvangst_vissterfte(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


@pytest.mark.parametrize("kop,weg", [
    ("Malawi's muddy gold rush offers a glint of hope in dollar drought", True),
    ("Drought forces Malawi to declare state of disaster", False),
])
def test_dollardroogte(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


@pytest.mark.parametrize("kop,weg", [
    # Verzoek eigenaar 23-12-2026.
    ("Afghans top list of irregular migrants intercepted in Türkiye", True),
    ("Türkiye intercepts 240 irregular migrants off Aegean coast", True),
    ("Irregular migrants detained after clashes at border, 3 killed", False),
    ("Tunisia: At least 23 people dead after migrant boat capsizes", False),
    ("Dominican Migration authorities detain 2,668 foreigners in 48 hours", False),
])
def test_onderschepte_migranten(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


@pytest.mark.parametrize("kop,weg", [
    # Dagelijkse controle 24-12-2026.
    ("Commuting returns to pre-pandemic levels in Japan | NHK WORLD-JAPAN News", True),
    ("Takaichi's LDP landslide election win is Japan's top news story of 2026", True),
    ("Australia’s Labor suffers landslide defeat in Victoria state election", True),
    ("40 years after the Lake Nyos disaster in Cameroon", True),
    ("Protests erupt after landslide election win in Uganda", False),
    ("Death toll from landslide in southern Peru climbs to 54", False),
    ("10 years after the mine disaster, new collapse kills 4", False),
    ("New pandemic fears as Marburg spreads in Tanzania", False),
])
def test_controle_2412(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


def test_denmark_in_west_australie_en_whisky_war():
    from reisadvies.signalen import _vermelding, noemt_land
    k = "Bushfire (KORDABUP, SHIRE OF DENMARK, GREAT SOUTHERN, CAD-ID: 836871)"
    assert not noemt_land("DK", k) and _vermelding("DK", k)[0] == 0
    assert noemt_land("DK", "Drones over Denmark: airport closed")
    assert reden_uitgesloten("The Arctic island that sparked Canada and Denmark’s ‘whisky war’", 2026)
    assert not reden_uitgesloten("Denmark warns of war as drones close airport", 2026)


def test_nieuw_zeeland_natuurbrand(monkeypatch):
    """25-12-2026: de noodtoestand in Christchurch werd gemist (geen plaatsnamen, geen eigen zoekopdracht voor RNZ)."""
    from datetime import UTC, datetime
    from email.utils import format_datetime

    from reisadvies import signalen
    nu = format_datetime(datetime.now(UTC))
    rnz = "Christchurch and Selwyn under local state of emergency, as fires still uncontrolled"
    bbc = "Canterbury stabbing: Man arrested after attack in city centre"
    bbc_nz = "New Zealand wildfire: Homes evacuated near Christchurch"

    def feed(url):
        def item(kop, naam, site):
            return (f"<item><title>{kop} - {naam}</title><link>https://x/{len(kop)}</link><pubDate>{nu}</pubDate>"
                    f'<source url="https://www.{site}">{naam}</source></item>')
        if "news.google.com" not in url:
            raise OSError("geen feed")
        if "bbc.com" in url:
            inhoud = item(bbc, "BBC", "bbc.com") + item(bbc_nz, "BBC", "bbc.com")
        elif "rnz.co.nz" in url:
            inhoud = item(rnz, "RNZ", "rnz.co.nz")
        else:
            inhoud = ""
        return f"<rss><channel>{inhoud}</channel></rss>"
    monkeypatch.setattr(signalen.http, "text", feed)
    monkeypatch.setattr(signalen, "directe_links", lambda iso: {})
    monkeypatch.setattr(signalen, "ALLE_NIEUWS", {})
    signalen._nieuws_cache_clear()
    try:
        koppen = {s.kop for s in signalen.nieuws("NZ")[0]}
    finally:
        signalen._nieuws_cache_clear()
    assert koppen == {rnz, bbc_nz}
    assert reden_uitgesloten("Black Caps' unlikely attack puts New Zealand in front", 2026)


@pytest.mark.parametrize("kop,weg", [
    # Dagelijkse controle 26-12-2026.
    ("Queen, Bowie and the Beatles: British invasion sweeps Brazil’s carnival groups", True),
    ("German prisoner of war forged lasting friendship on Worcestershire farm", True),
    ("Two killed at British invasion tribute concert in Brazil", False),
    ("Ukrainian prisoner of war killed in Russian camp", False),
    ("Russian invasion of Ukraine enters fifth year", False),
])
def test_controle_2612(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


@pytest.mark.parametrize("kop,weg", [
    # Dagelijkse controle 27-12-2026.
    ("South Africa vs England: Temba Bavuma holds up tourists in Boxing Day Test", True),
    ("Australia avoid a Boxing Day financial disaster, but can’t prevent another top-order fizzer", True),
    ("New Zealand strike early as Australia take shelter in rain-hit Melbourne test", True),
    ("10 Greek Food Exports Taking the World by Storm in 2026", True),
    ("Hundreds flood streets of London for Critical Mass Christmas Day bike ride – in pictures", True),
    ("Heavy rains flood streets and main square in northern Peru", False),
    ("Thousands flood streets of Belgrade as protest turns violent", False),
    ("Rebels take Goma by storm", False),
    ("Boxing Day storm leaves thousands without power in Ireland", False),
])
def test_controle_2712(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


def test_georgia_football_is_niet_georgie():
    from reisadvies.signalen import noemt_land
    assert not noemt_land("GE", "Georgia S Rasean Dinkins arrested on speeding charge")
    assert not noemt_land("GE", "Georgia DE Gabe Harris arrested for DUI, speeding")
    assert noemt_land("GE", "Georgia opposition leader arrested in Tbilisi")
    assert noemt_land("GE", "Georgia's president condemns arrests")


@pytest.mark.parametrize("kop,weg", [
    # Dagelijkse controle 28-12-2026.
    ("Murphy strikes, Rae run out as New Zealand crawl to 174-5 in third test v Australia", True),
    ("Organ donations from brain-dead donors hit record high in Japan", True),
    ("Tourist left brain-dead after attack in Thailand", False),
    ("North Korea conducts third test of ballistic missile", False),
    ("Five dead after stand collapses during second test v England", False),
])
def test_controle_2812(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


def test_guinee_is_geen_ander_guinea():
    from reisadvies.signalen import noemt_land
    for kop in ("Papua New Guinea turns to Israel for help in new wave of cyber-attacks",
                "Equatorial Guinea army attack", "Guinea-Bissau coup leaves two dead"):
        assert not noemt_land("GN", kop)
    assert noemt_land("PG", "Papua New Guinea turns to Israel for help in new wave of cyber-attacks")
    assert noemt_land("GN", "Guinea and Guinea-Bissau close border after coup")
    assert noemt_land("GN", "Guinea coup leader arrested in Conakry")


@pytest.mark.parametrize("kop,weg", [
    # 28-12-2026: een aanval op een wapenprogramma viel weg als 'nieuw programma'.
    ("Trump says US has launched strikes on Cuba’s drone and missile program", False),
    ("Israel launched airstrikes on Iran's nuclear programme", False),
    ("Athens airport launches €70 million runway upgrade program", True),
])
def test_aanval_op_wapenprogramma_blijft(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


@pytest.mark.parametrize("kop,weg", [
    # Dagelijkse controle 29-12-2026.
    ("Newspaper headlines: Trump's 'Cuban missile crisis' condemned", True),
    ("Political earthquake: Serbia elects student-backed professor as president", True),
    ("Malaria research earns Tanzania's Dr Dickson Lwetoijera a place among 100 Most Influential Africans of 2026", True),
    ("Earthquake: Serbia declares state of emergency", False),
    ("Political storm in Israel as protest turns violent", False),
    ("Malaria cases surge in Tanzania", False),
])
def test_controle_2912(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


def test_persbureau_saba_is_niet_het_eiland():
    from reisadvies.signalen import noemt_land
    kop = "Houthi-run Saba says at least 15 killed in Saudi strike on Yemen's Mocha"
    assert not noemt_land("BQ-SA", kop) and not noemt_land("BQ", kop) and noemt_land("YE", kop)
    assert noemt_land("BQ-SA", "Hurricane hits Saba and Sint Eustatius")


@pytest.mark.parametrize("kop,weg", [
    # Dagelijkse controle 30-12-2026.
    ("Georgia runs away in second half, blasts North Florida 106-61", True),
    ("South Africa vs England second Test player ratings: Harry Brook & top-order struggle for tourists", True),
    ("Blasts rock Tbilisi, Georgia declares state of emergency", False),
    ("Russia blasts Ukraine ceasefire plan for December 24-25 as drones hit Kyiv", False),
    ("North Korea missile test draws condemnation", False),
])
def test_controle_3012(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


@pytest.mark.parametrize("kop,weg", [
    # Dagelijkse controle 31-12-2026.
    ("Airports of Morocco", True),
    ("Japan's SMBC set to invest up to $5.7 billion in India's Yes Bank in record cross-border deal", True),
    ("Airports of Morocco closed as storm hits", False),
    ("UN warns of 'alarming' reports from Sudan as fears rise over cross-border conflict", False),
    ("Gunmen kill 5 near border as cross-border deal collapses", False),
])
def test_controle_3112(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


@pytest.mark.parametrize("kop,libie,libanon", [
    ("Israeli strike in Tripoli marks first attack in northern Lebanon since June", False, True),
    ("Israel strikes bus carrying 'Hezbollah weapons' near Tripoli", False, True),
    ("Lebanese army deploys in Tripoli", False, True),
    ("Libya reopens Tripoli airport after 12-year closure due to conflict", True, False),
    ("Clashes erupt in Tripoli", True, False),
])
def test_tripoli_in_libanon(kop, libie, libanon):
    from reisadvies.signalen import noemt_land
    assert bool(noemt_land("LY", kop)) is libie and bool(noemt_land("LB", kop)) is libanon


@pytest.mark.parametrize("kop,weg", [
    # Dagelijkse controle 01-01-2027.
    ("Friday news quiz: US strikes Cuba, a pull-up record and an 11yo spiritual leader", True),
    ("Marrakech-Menara Airport Crosses 11 Mln Passenger Threshold in a Year For First Time Ever", True),
    ("Barcelona kicks off 2027 with drones and fireworks", True),
    ("Berlin welcomes 2027 with fireworks as police report two dead", False),
    ("Singapore's Changi Airport investigates breach of 1.7 million passengers' data", False),
    ("Drones hit Kyiv as Ukraine rings in 2027", False),
])
def test_controle_0101(kop, weg):
    assert (reden_uitgesloten(kop, 2027) != "") is weg


@pytest.mark.parametrize("kop,weg", [
    ("Drone display and fireworks adorn Bangkok skies", True),
    ("Fireworks and drone show light up Dubai", True),
    ("Dozens injured at drone show in Bangkok", False),
    ("Drone attack on Bangkok airport", False),
    ("Austrian national welcomed as Maldives' 2,027th tourist of 2027", True),
    ("Myanmar rings in new year with Rain, the biggest K-pop act to perform since the coup", True),
    ("Maldives reports 3rd tourist of 2027 killed while diving", False),
    ("Myanmar junta kills dozens in deadliest strike since the coup", False),
])
def test_controle_0201(kop, weg):
    assert bool(reden_uitgesloten(kop, 2027)) is weg


def test_getal_met_komma_is_een_woord():
    from datetime import UTC, datetime

    from reisadvies.signalen import Signaal, _woorden, bundel
    assert "6211" in _woorden("Bali airport records 6,211 aircraft movements") and "6" not in _woorden("records 6,211")
    t = datetime(2027, 1, 2, 3, tzinfo=UTC)
    koppen = ["Bali airport records 6,211 aircraft movements during holidays",
              "Ukraine reports six civilians killed during new year truce with Russia"]
    assert len(bundel([Signaal("nieuws", "RU", t, k, f"https://x/{i}", "BBC") for i, k in enumerate(koppen)])) == 2
