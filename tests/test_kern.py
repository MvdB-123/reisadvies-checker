from __future__ import annotations

from datetime import UTC, datetime

from reisadvies.countries import koppel, zoek
from reisadvies.mapping import MAPPING, niveau
from reisadvies.model import Advies, Gebied, Kleur, Soort, Status
from reisadvies.report import render, samenvatting
from reisadvies.sources import BRONNEN
from reisadvies.sources.base import datum


def test_zoek_land():
    assert zoek("Turkije") == zoek("turkey") == zoek("TR") == "TR"
    assert zoek("Ivoorkust") == "CI"
    assert zoek("Kosovo") == "XK"
    assert zoek("Verenigde Staten") == "US"
    assert zoek("Atlantis") is None


def test_koppel_varianten():
    assert koppel("TR", "de", {"tuerkei": 1}) == 1
    assert koppel("TL", "da", {"oesttimor": 2}) == 2
    assert koppel("TT", "en", {"Trinidad and Tobago": 3}) == 3
    assert koppel("GM", "en", {"Gambia, The": 4}) == 4
    assert koppel("MM", "en", {"Myanmar": 5}) == 5


def test_volledige_naam_wint_van_variant():
    kandidaten = {"Congo": "CG", "Democratic Republic of the Congo": "CD"}
    assert koppel("CD", "en", kandidaten) == "CD"
    assert koppel("CG", "en", kandidaten) == "CG"


def test_datum():
    assert datum("Laatst gewijzigd op: 20-10-2026") == "2026-10-20"
    assert datum("17.06.2026 Kl. 09.57") == "2026-06-17"
    assert datum("15 septembre 2026") == "2026-09-15"
    assert datum("02 nov. 2026, 15.40") == "2026-11-02"
    assert datum("Fri, 29 May 2026") == "2026-05-29"


def test_mappingtabel_volledig_en_consistent():
    assert set(MAPPING) == set(BRONNEN)
    for bron, tabel in MAPPING.items():
        for sleutel, n in tabel.items():
            if n.soort == Soort.BESTAAT_NIET:
                assert n.kleur is None, (bron, sleutel)
            else:
                assert n.kleur is not None, (bron, sleutel)
            # Een vertaling is verplicht, behalve bij 'geen niveau': dat label is al Nederlands.
            assert n.bronlabel and (n.vertaling or n.soort == Soort.BESTAAT_NIET), (bron, sleutel)


def test_niveau_is_kopie():
    n = niveau("uk", "geen")
    n.toelichting += "x"
    assert not MAPPING["uk"]["geen"].toelichting.endswith("x")


def _adv(bron, kleur_sleutel, status=Status.OK, gebieden=()):
    a = Advies(bron, "TR", status)
    if kleur_sleutel:
        a.landelijk = niveau(bron, kleur_sleutel)
    a.gebieden = list(gebieden)
    return a


def test_samenvatting():
    adviezen = [
        _adv("nl", "geel"),
        _adv("uk", "geen", gebieden=[Gebied("grens", niveau("uk", "avoid_all"))]),
        _adv("ca", "non_essential"),
        _adv("us", "1"),
        _adv("dk", "ekstra_forsigtig"),
        _adv("ie", None, Status.HANDMATIG),
    ]
    s = samenvatting(adviezen)
    assert s["nl_kleur"] == Kleur.GEEL
    assert s["strenger"] == ["Canada"]
    assert s["milder"] == ["Verenigde Staten"]
    assert s["gelijk"] == ["Denemarken"]
    assert s["geen_kleur"] == ["Verenigd Koninkrijk"]
    assert s["niet_beschikbaar"] == ["Ierland"]
    assert s["strengere_gebieden"] == ["Verenigd Koninkrijk"]


def test_render_toont_handmatig_nooit_leeg():
    adviezen = [_adv("nl", "geel"), _adv("ie", None, Status.HANDMATIG)]
    adviezen[1].melding = "Handmatig nalopen."
    adviezen[1].url = "https://www.ireland.ie/"
    html = render("TR", adviezen, nu=datetime(2026, 11, 19, 12, tzinfo=UTC))
    assert "Turkije" in html
    assert "Niet opgehaald" in html and 'niet "geen risico"' in html
    assert "https://www.ireland.ie/" in html


def test_deepl_link_en_citaat():
    from reisadvies.report import citaat, deepl_link

    assert deepl_link("Hej världen", "sv") == "https://www.deepl.com/translator#sv/nl/Hej%20v%C3%A4rlden"
    # '/' en '|' knippen de tekst af in DeepL tenzij ze een backslash voor zich hebben (M16/H26 werd 'M16')
    assert deepl_link("the M16/H26 road", "en").endswith("the%20M16%5C%2FH26%20road")
    assert "%5C%7C" in deepl_link("a | b", "en")
    lang = "Eerste zin. " + "woord " * 100
    assert citaat(lang).endswith("…") and citaat("Kort.") == "Kort."


def test_geen_datum_geeft_onzeker_en_oud_geeft_waarschuwing():
    from datetime import UTC, datetime

    from reisadvies.mapping import niveau
    from reisadvies.model import Advies, Status
    from reisadvies.report import render

    nu = datetime(2026, 11, 24, tzinfo=UTC)
    zonder = Advies("dk", "TR", Status.OK, landelijk=niveau("se", "geen"))
    oud = Advies("at", "TR", Status.OK, landelijk=niveau("se", "geen"), gewijzigd_op="2024-01-01")
    h = render("TR", [zonder, oud], nu)
    assert "Onzeker" in h and "Geen wijzigingsdatum gevonden" in h
    assert "niet gewijzigd" in h



def test_wijzigingen_tussen_twee_rondes():
    from reisadvies.site import wijzigingen

    def rij(fr_kleur, fr_gebied, datum, ie_stand="letterlijk"):
        return {
            "iso": "TR",
            "naam": "Turkije",
            "bronnen": {
                "fr": {"kleur": fr_kleur, "stand": "letterlijk", "gebieden": 1, "strengste_gebied": fr_gebied, "gewijzigd": datum},
                "ie": {"kleur": "geel", "stand": ie_stand, "gebieden": 0, "strengste_gebied": 0, "gewijzigd": None},
            },
        }

    w = wijzigingen([rij("geel", 3, "2026-11-01", "handmatig")], [rij("oranje", 4, "2026-11-24")])
    assert w[0]["regels"] == ["Frankrijk: landelijk geel → oranje", "Frankrijk: strengste gebied oranje → rood"]
    assert wijzigingen([rij("geel", 3, "2026-11-01")], [rij("geel", 3, "2026-11-24")]) == []
    # Zelfde wijzigingsdatum: de overheid paste niets aan, het verschil komt van de tool zelf.
    assert wijzigingen([rij("geel", 0, "2026-11-01")], [rij("geel", 4, "2026-11-01")]) == []

def test_regios_dekken_alle_nederlandse_adviezen_en_afrika_is_het_geheel():
    from reisadvies.regios import REGIOS, regios_van

    assert regios_van("KE") == ["afrika-oost", "afrika"]
    assert regios_van("EG") == ["afrika-noord", "afrika"]
    assert regios_van("TR") == ["midden-oosten"] and regios_van("TH") == ["zuidoost-azie"]
    assert regios_van("BQ-BO") == ["caribisch", "koninkrijk"] and regios_van("JM") == ["caribisch"]
    assert regios_van("QQ") == ["overig"]
    codes = [c for _, (_, codes) in REGIOS.items() for c in codes.split()]
    assert len(codes) == len(set(codes))  # een land hoort bij precies één regio


def test_gebiedregels_kort_boven_en_volledig_in_de_uitklapper():
    from reisadvies.model import Gebied
    from reisadvies.report import KORT_GEBIED, _gebiedregels

    a = _adv("de", "reisewarnung")
    lang = "die Region " + ", ".join(f"Gebied{n}" for n in range(40))
    a.gebieden = [
        Gebied("die Regionen Adamaoua und Nord", niveau("de", "abraten"), brontekst="Von Reisen in die Regionen Adamaoua und Nord wird abgeraten."),
        Gebied(lang, niveau("de", "teilreisewarnung"), brontekst=f"Vor Reisen in {lang} wird gewarnt."),
        Gebied("Nord", niveau("de", "abraten"), brontekst=""),
    ]
    regels = {r["naam"][:12]: r for r in _gebiedregels(a)}
    lang_r = regels[lang[:12]]
    assert lang_r["kort"].endswith("…") and len(lang_r["kort"]) <= KORT_GEBIED + 2
    assert lang_r["volledig"].startswith("Vor Reisen in die Region") and lang_r["meer"]
    assert regels["Nord"]["meer"] is False and regels["Nord"]["kort"] == "Nord"  # alleen een naam: niets uit te klappen


def test_deelgebied_citaat_niet_dubbel_als_het_al_in_de_algemene_tekst_staat():
    from reisadvies.mapping import niveau
    from reisadvies.model import Advies, Gebied, Status
    from reisadvies.report import render

    zin = "Följande avrådan gäller: UD avråder från alla resor till gränsen."
    a = Advies("se", "AM", Status.OK, url="https://x", landelijk=None)
    a.gewijzigd_op = "2026-01-28"
    a.brontekst = "UD har beslutat att lätta avrådan. " + zin + " Avrådan gäller tills vidare."
    a.gebieden = [Gebied("gränsen", niveau("se", "alla"), brontekst=zin)]
    html = render("AM", [a])
    uitklap = html.split('<details class="citaten"', 1)[1].split("</details>", 1)[0]
    assert uitklap.count("Följande avrådan gäller") == 1  # alleen in de algemene tekst
    assert "Deelgebieden</div>" not in uitklap


def test_signalen_who_landnaam_en_filter(monkeypatch):
    from datetime import UTC, datetime

    from reisadvies import signalen as sg

    nu = datetime(2026, 12, 1, tzinfo=UTC)
    who = {"value": [
        {"Title": "Ebola disease - Guinea-Bissau", "PublicationDate": "2026-11-25T00:00:00Z", "UrlName": "a"},
        {"Title": "Cholera – Haiti", "PublicationDate": "2026-10-01T00:00:00Z", "UrlName": "b"},  # te oud
    ]}
    monkeypatch.setattr(sg.http, "json", lambda url: who if "who.int" in url else {"features": []})
    monkeypatch.setattr(sg.http, "text", lambda url: "<rss><channel></channel></rss>")
    sg.alle.cache_clear()
    assert [s.kop for s in sg.voor_land("GW", nu)["items"]] == ["Ebola disease - Guinea-Bissau"]
    assert sg.voor_land("HT", nu)["items"] == []
    sg.alle.cache_clear()


def test_melding_alleen_nieuw_in_24_uur_laag1_eerst():
    from datetime import UTC, datetime, timedelta

    from reisadvies import melding
    from reisadvies.signalen import Signaal

    nu = datetime(2026, 12, 2, 7, 0, tzinfo=UTC)
    oud = Signaal("nieuws", "TR", nu - timedelta(days=2), "Oude kop", "https://a", "AP")
    nieuw_tr = Signaal("nieuws", "TR", nu - timedelta(hours=3), "Turkey quake kills 5", "https://b", "Reuters")
    nieuw_fj = Signaal("gdacs", "Fiji", nu - timedelta(hours=1), "Red cyclone", "https://c", "rood")
    sig = {"TR": {"items": [], "nieuws": [oud, nieuw_tr]}, "FJ": {"items": [nieuw_fj], "nieuws": []}}
    vorige = {"gezien": {"nieuws|https://a": (nu - timedelta(days=2)).isoformat()}}
    g = melding.werk_bij(vorige, nu, sig, [{"iso": "TR", "naam": "Turkije", "regels": ["VK: landelijk geel → oranje"]}])
    titel, md, aantal = melding.tekst(g, nu, sig)
    assert "Oude kop" not in md and "Turkey quake kills 5" in md and "Red cyclone" in md
    p, o = md.index("Prio-landen"), md.index("Overige landen")
    assert p < md.index("Turkey quake kills 5") < o < md.index("Oceanië") < md.index("Red cyclone")
    assert "VK: landelijk geel → oranje" in md and aantal == 3


def test_melding_met_nederlandse_vertaling():
    from datetime import UTC, datetime, timedelta

    from reisadvies import melding
    from reisadvies.signalen import Signaal

    nu = datetime(2026, 12, 2, 7, 0, tzinfo=UTC)
    s = Signaal("nieuws", "TR", nu - timedelta(hours=2), "Quake hits Turkey", "https://b", "AP")
    sig = {"TR": {"items": [], "nieuws": [s]}}
    g = melding.werk_bij({"gezien": {"x": nu.isoformat()}}, nu, sig, [])
    _, md, _ = melding.tekst(g, nu, sig, vertaal=lambda taal, t: "Aardbeving treft Turkije" if t == "Quake hits Turkey" else None)
    assert "[Quake hits Turkey](https://b)<br>🇳🇱 _Aardbeving treft Turkije_" in md


def test_controle_van_de_tool():
    from reisadvies.melding import controle

    def rij(iso, naam, nl, **b):
        return {"iso": iso, "naam": naam, "nl": nl, "bronnen": b}

    oud = [rij(f"X{i}", f"Land{i}", "geel", fr={"stand": "letterlijk", "kleur": "geel", "gewijzigd": "2026-01-01"}) for i in range(30)]
    nieuw = [rij(f"X{i}", f"Land{i}", "geel", fr={"stand": "fout" if i > 5 else "letterlijk", "kleur": "geel", "gewijzigd": "2026-01-01"}) for i in range(30)]
    nieuw[0]["bronnen"]["fr"]["kleur"] = "rood"  # kleur anders, datum gelijk
    c = controle(oud, nieuw)
    assert any("Frankrijk" in x and "6 landen herkend" in x for x in c)
    assert any("Land0, Frankrijk: kleur geel → rood" in x for x in c)
    assert any("Twee of meer kleuren" not in x for x in c)


def test_melding_voor_mail_volledig_met_kortere_links():
    from reisadvies import melding

    regel = "    - 01-12 · Reuters: [Een kop](https://news.google.com/rss/articles/" + "x" * 600 + ")<br>🇳🇱 _vertaling_\n"
    md = regel * 200
    uit = melding.voor_mail(md)
    assert len(uit) <= melding.MAX_TEKENS and uit.count("Een kop") == 200 and "news.google.com" not in uit


def _rij(bronnen, iso="SE", naam="Zweden"):
    return {"iso": iso, "naam": naam, "bronnen": bronnen}


def _b(kleur, stand="letterlijk", datum=None, gebieden=0, strengste=0):
    return {"kleur": kleur, "stand": stand, "gebieden": gebieden, "strengste_gebied": strengste, "gewijzigd": datum}


def test_wijziging_zonder_datum_wordt_gemeld():
    """Besluit eigenaar 04-12-2026: Zweden geeft bij de meeste landen geen datum; toch vergelijken."""
    from reisadvies.site import wijzigingen

    w = wijzigingen([_rij({"se": _b("geel")})], [_rij({"se": _b("oranje")})])
    assert w[0]["regels"] == ["Zweden: landelijk geel → oranje"]
    assert wijzigingen([_rij({"se": _b("geel")})], [_rij({"se": _b("geel")})]) == []


def test_wijziging_tijdens_niet_opgehaald_wordt_alsnog_gemeld():
    """Ronde 1 geel; ronde 2 niet opgehaald; ronde 3 oranje: de wijziging komt in ronde 3."""
    from reisadvies.site import laatst_bekend, wijzigingen

    r1 = [_rij({"au": _b("geel", datum="2026-12-01")}, "TH", "Thailand")]
    r2 = [_rij({"au": _b(None, stand="handmatig")}, "TH", "Thailand")]
    r3 = [_rij({"au": _b("oranje", datum="2026-12-04")}, "TH", "Thailand")]
    basis, bekend = laatst_bekend({}, r1, r2)
    assert wijzigingen(basis, r2) == []
    basis, bekend = laatst_bekend(bekend, r2, r3)
    assert wijzigingen(basis, r3)[0]["regels"] == ["Australië: landelijk geel → oranje"]
    basis, bekend = laatst_bekend(bekend, r3, r3)
    assert wijzigingen(basis, r3) == []  # daarna niet nog een keer
