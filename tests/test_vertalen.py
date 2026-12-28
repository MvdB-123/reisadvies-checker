"""De DeepL-koppeling, met een nagemaakte DeepL (geen netwerk, geen sleutel)."""

from reisadvies import vertalen as v


class Nep:
    """Doet alsof het DeepL is: vertaalt 'x' naar 'NL:x', houdt de tekens bij."""

    def __init__(self, gebruikt=0, limiet=500_000, fout_bij=None):
        self.gebruikt, self.limiet, self.fout_bij, self.verzoeken = gebruikt, limiet, fout_bij, []

    def gebruik(self):
        return self.gebruikt, self.limiet

    def vertaal(self, taal, teksten):
        self.verzoeken.append((taal, list(teksten)))
        if self.fout_bij is not None and len(self.verzoeken) > self.fout_bij:
            return None
        return [f"NL:{t}" for t in teksten]


def test_sleutel_negeert_witruimte_en_hangt_van_de_taal_af():
    assert v.sleutel("fr", "Il  est\nformellement") == v.sleutel("fr", "Il est formellement")
    assert v.sleutel("fr", "Hallo") != v.sleutel("de", "Hallo")


def test_alleen_een_gratis_sleutel_wordt_gebruikt():
    assert v.maak_deepl({"DEEPL_API_KEY": "abc123:fx"}) is not None
    assert v.maak_deepl({"DEEPL_API_KEY": "abc123"}) is None  # een betaalde sleutel: nooit gebruiken
    assert v.maak_deepl({}) is None


def test_vertaalt_alleen_wat_nog_niet_bekend_is_en_bewaart_het(tmp_path):
    pad = tmp_path / "v.json"
    opgeslagen = v.Vertalingen(pad)
    nep = Nep()
    n = v.vertaal_nieuwe(nep, opgeslagen, [("fr", "Bonjour"), ("fr", "Bonjour"), ("de", "Hallo")], log=lambda *_: None)
    assert n == len("Bonjour") + len("Hallo") and opgeslagen.zoek("fr", "Bonjour") == "NL:Bonjour"
    opgeslagen.bewaar()
    nieuw = v.Vertalingen(pad)
    assert nieuw.zoek("de", "Hallo") == "NL:Hallo"
    nep2 = Nep()
    assert v.vertaal_nieuwe(nep2, nieuw, [("fr", "Bonjour")], log=lambda *_: None) == 0 and nep2.verzoeken == []


def test_budget_wordt_nooit_overschreden_en_belangrijkste_eerst():
    opgeslagen = v.Vertalingen()
    nep = Nep(gebruikt=489_000)  # marge 98% van 500.000 = 490.000: nog 1.000 tekens ruimte
    eerst, lang = "x" * 600, "y" * 600
    v.vertaal_nieuwe(nep, opgeslagen, [("fr", eerst), ("fr", lang)], log=lambda *_: None)
    assert opgeslagen.zoek("fr", eerst) is not None and opgeslagen.zoek("fr", lang) is None
    assert opgeslagen.gemist == 1  # komt in 'Controle van de tool'
    v.vertaal_nieuwe(Nep(), opgeslagen, [("fr", eerst), ("fr", lang)], log=lambda *_: None)
    assert opgeslagen.gemist == 0


def test_maximum_per_ronde(monkeypatch):
    monkeypatch.setattr(v, "MAX_PER_RONDE", 1_000)
    opgeslagen = v.Vertalingen()
    teksten = [("fr", f"{i:04d}" + "x" * 96) for i in range(30)]
    n = v.vertaal_nieuwe(Nep(), opgeslagen, teksten, log=lambda *_: None)
    assert n <= 1_000 and len(opgeslagen.data) == n // 100


def test_stopt_bij_een_fout_en_bewaart_wat_er_al_is(monkeypatch):
    monkeypatch.setattr(v, "BATCH", 2)
    opgeslagen = v.Vertalingen()
    nep = Nep(fout_bij=1)  # het tweede verzoek faalt (bijvoorbeeld limiet bereikt)
    v.vertaal_nieuwe(nep, opgeslagen, [("fr", t) for t in ("a", "b", "c", "d")], log=lambda *_: None)
    assert opgeslagen.zoek("fr", "a") and opgeslagen.zoek("fr", "b") and not opgeslagen.zoek("fr", "c")


def test_zonder_deepl_of_zonder_verbruik_gebeurt_er_niets():
    opgeslagen = v.Vertalingen()
    assert v.vertaal_nieuwe(None, opgeslagen, [("fr", "x")], log=lambda *_: None) == 0

    class ZonderGebruik(Nep):
        def gebruik(self):
            return None

    assert v.vertaal_nieuwe(ZonderGebruik(), opgeslagen, [("fr", "x")], log=lambda *_: None) == 0


def test_onbekende_taal_wordt_overgeslagen():
    opgeslagen = v.Vertalingen()
    nep = Nep()
    v.vertaal_nieuwe(nep, opgeslagen, [("xx", "tekst"), ("nl", "al nederlands")], log=lambda *_: None)
    assert nep.verzoeken == []


def test_pagina_toont_vooraf_vertaling_verborgen_naast_het_origineel():
    from reisadvies.model import Gebied, Status
    from reisadvies.report import inkorten, render
    from reisadvies.mapping import niveau
    from reisadvies.model import Advies

    a = Advies("fr", "AM", Status.OK, url="https://x", landelijk=niveau("fr", "jaune"))
    a.brontekst = "Vigilance renforcée sur tout le territoire."
    a.gewijzigd_op = "2026-11-01"  # zonder datum toont de tabel bewust geen teksten (onzeker)
    a.gebieden = [Gebied("zone rouge", niveau("fr", "rouge"), brontekst="Il est formellement déconseillé de s'y rendre.")]
    opgeslagen = v.Vertalingen()
    opgeslagen.data[v.sleutel("fr", inkorten(a.gebieden[0].brontekst))] = "Het wordt formeel afgeraden om er heen te gaan."
    html = render("AM", [a], vertalingen=opgeslagen)
    assert 'data-vooraf hidden' in html and "Het wordt formeel afgeraden" in html
    assert "Nederlands (machinevertaling)" in html
    assert "data-vooraf hidden" not in render("AM", [a])  # zonder opgeslagen vertalingen: geen
