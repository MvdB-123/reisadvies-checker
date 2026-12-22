"""Maakt docs/trefwoorden.md uit reisadvies/trefwoorden.py.

    python scripts/trefwoorden_doc.py          # schrijft docs/trefwoorden.md
Een test (tests/test_nieuws_filter.py) controleert dat de pagina bij de code past.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reisadvies import trefwoorden as t  # noqa: E402
from reisadvies.countries import naam  # noqa: E402

DOC = Path(__file__).resolve().parent.parent / "docs" / "trefwoorden.md"


def maak() -> str:
    r = [
        "# Trefwoorden en landnamen voor het nieuws in Signalen",
        "",
        "Bron: `reisadvies/trefwoorden.py` (deze pagina is daaruit gemaakt met `scripts/trefwoorden_doc.py`).",
        "Een kop telt mee als hij een naam van het land bevat én een trefwoord, en niet is uitgesloten. De",
        "bronnen zijn Engelstalig, dus de woorden ook. Weggefilterde koppen staan met de reden in",
        "`uitgefilterd.json` op de site (voor steekproeven).",
        "",
        "## Bronnen",
        "",
        "**Officiële signalen** (geen trefwoorden nodig):",
        "",
    ]
    from reisadvies.signalen import BRONNEN, METEOALARM_LANDEN, NIEUWS_SITES, WEERDIENSTEN, lokale_bronnen  # noqa: PLC0415
    from reisadvies.countries import alle_landen, koppel  # noqa: PLC0415

    def nl(engels: str) -> str:
        return next((naam(i) for i in alle_landen() if koppel(i, "en", {engels: True})), engels)

    for sleutel, (bron, url, wat) in BRONNEN.items():
        landen = {"meteoalarm": METEOALARM_LANDEN.values(), "weerdienst": WEERDIENSTEN}.get(sleutel)
        r.append(f"- {bron} ({url}): {wat}" + (f" ({', '.join(sorted(nl(x) for x in landen))})" if landen else ""))
    r += [
        "",
        "**Internationale media** (alle landen; landnaam en trefwoord in de kop): "
        + ", ".join(f"{n} ({d})" for d, n in NIEUWS_SITES.items()),
        "",
        "**Lokale media** (per land; landnaam en trefwoord in de kop; alleen Engelstalige koppen):",
        "",
    ]
    for iso, bronnen in sorted(lokale_bronnen().items(), key=lambda x: naam(x[0])):
        lijst = ", ".join(f"{b['naam']} ({b['domein']}){' (staatsgebonden)' if b.get('staatsgebonden') == 'Ja' else ''}"
                          for b in bronnen)
        r.append(f"- {naam(iso)}: {lijst}")
    r += [
        "",
        "## Trefwoorden per categorie",
        "",
    ]
    for cat, woorden in t.CATEGORIEEN.items():
        r += [f"**{cat}:** {', '.join(woorden)}", ""]
    r += [
        "## Uitgesloten (ruis), in lagen",
        "",
        "Een kop gaat langs de lagen hieronder, van boven naar beneden; de eerste die past beslist.",
        "",
        "1. **Terugblik op een eerder jaar** valt altijd weg: een jaartal van vóór het huidige jaar in de kop",
        "   (niet na 'since' of 'than'). Ook met een hard woord ('the 2024 Vanuatu earthquake').",
        "2. **Altijd weg**, ook met een hard woord:",
        "",
    ]
    r += [f"   - `{p}`: {u}" for p, u in t.ALTIJD_WEG.items()]
    r += [
        "",
        "3. **Harde kernwoorden** (zie onder) of een aantal doden ('at least 100 dead', 'kill 14'): de kop blijft.",
        "4. **Sterk uitgesloten** (sport), ook met een hard woord uit laag 5: " + ", ".join(t.STERK_WEG_WOORDEN),
        "   - Ook weg: 'one of the country's worst' (terugblik) en een schorsing in sport ('banned 6 games',"
        " '3-match ban'; niet 'games' los, want 'war games' is een militaire oefening) of een opstelling"
        " ('team for Fiji clash').",
        "   - Bewust níet: 'training' (training camp), 'captain' (scheepskapitein), 'ashes' (reduced to ashes).",
        "5. **Overige harde woorden** (zie onder): de kop blijft.",
        "6. **Uitgesloten woorden:** " + ", ".join(t.NIET_RELEVANT_WOORDEN),
        "7. **Uitgesloten zinsdelen:**",
        "",
    ]
    r += [f"   - `{p}`: {u}" for p, u in t.NIET_RELEVANT_ZINNEN.items()]
    r += [
        "   - Nieuwsbriefkop: 3 of meer korte, door komma's gescheiden onderwerpen, waarvan het eerste geen",
        "     trefwoord of hard woord heeft ('Nvidia contradiction, Epstein vote, gun rights and Hezbollah protests').",
        "",
        "8. **Staking buiten het vervoer:** `" + t.STAKING.pattern + "`, tenzij de kop ook iets over vervoer",
        "   zegt (`" + t.VERVOER.pattern + "`).",
        "9. **Parlementsnieuws:** `" + t.PARLEMENT.pattern + "`, tenzij er een woord uit 'Onrust en politiek'",
        "   in staat.",
        "10. **Terugblik:** anniversary, years after, years on, years since, years ago.",
        "",
        "## Harde veiligheidswoorden",
        "",
        "Kernwoorden (laag 3, de lijst van de eigenaar): " + ", ".join(t.HARD_KERN_WOORDEN),
        "",
        "Overige harde woorden (laag 5: 'Rampen en weer', 'Gezondheid', scheepsrampen, consulair): "
        + ", ".join(w for w in dict.fromkeys(t.HARD_EXTRA_WOORDEN) if w not in t.HARD_KERN_WOORDEN),
        "",
        "## Namen die voor een land iets anders betekenen",
        "",
        "- Congo-Brazzaville: 'Congo' zonder toevoeging telt niet (dat is vrijwel altijd DR Congo); wel",
        "  Brazzaville, Pointe-Noire en 'Republic of (the) Congo' zonder 'Democratic' ervoor.",
    ]
    r += [f"- {naam(iso, 'nl')}: `{p}` telt niet mee." for iso, p in t.NIET_VOOR_LAND.items() if iso != "CG"]
    r += [
        "",
        "## Extra namen per land",
        "",
        "Naast de officiële naam: andere schrijfwijzen, bijvoeglijke vorm, hoofdstad, steden en gebieden.",
        "",
        "| Land | Extra namen |",
        "|---|---|",
    ]
    rijen = sorted((naam(iso, "nl"), w) for iso, w in t.ALIASSEN.items())
    r += [f"| {n} | {w} |" for n, w in rijen]
    r += [
        "",
        "## Steden en gebieden voor het gebeurtenisland",
        "",
        "Staat een bericht bij meer landen, dan komt het volledig bij het land waar het gebeurt. Een stad of",
        "gebied telt als dat land. Weging: 'in/near/across/off <naam>' (4) > naam na een aanvalswoord ('strike",
        "on Kyiv', 3) > naam (2) > bijvoeglijke vorm ('Russian', 1). Bij gelijke weging wint het eerste land in de",
        "kop. Een naam telt niet: vlak vóór embassy, ambassador, envoy of nationals ('German embassy'); na",
        "'ambassador to' of 'envoy to'; na 'from' ('gunfire from Myanmar'); vlak vóór 'border' ('Cambodia border",
        "fence'), behalve 'border city/town/region' ('Mexico border city'). 'US' en 'UK' in hoofdletters zijn de",
        "landen. Een groep (Houthi, Hezbollah, Hamas, Taliban) en een bezitsvorm ('Syria's') wegen als een",
        "bijvoeglijke vorm (1); een bijvoeglijke vorm vóór 'military exercise', 'exercise' of 'drills' weegt 3",
        "('in Saudi military exercise').",
        "",
        "| Land | Steden en gebieden |",
        "|---|---|",
    ]
    rijen = sorted((naam(iso, "nl"), w) for iso, w in t.GEBEURTENIS_PLAATSEN.items())
    r += [f"| {n} | {w} |" for n, w in rijen]
    return "\n".join(r) + "\n"


if __name__ == "__main__":
    DOC.write_text(maak(), encoding="utf-8")
    print(f"Geschreven: {DOC}")
