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
        "## Trefwoorden per categorie",
        "",
    ]
    for cat, woorden in t.CATEGORIEEN.items():
        r += [f"**{cat}:** {', '.join(woorden)}", ""]
    r += ["## Uitgesloten (ruis)", "", "Woorden: " + ", ".join(t.NIET_RELEVANT_WOORDEN), "", "Zinsdelen:", ""]
    r += [f"- `{p}`: {u}" for p, u in t.NIET_RELEVANT_ZINNEN.items()]
    r += [
        "",
        "Terugblikken: een jaartal van vóór het huidige jaar in de kop (niet na 'since' of 'than'), of de woorden",
        "anniversary, years after, years on, years since, years ago.",
        "",
        "## Harde veiligheidswoorden",
        "",
        "Een kop met een van deze woorden blijft staan, ook met een uitgesloten woord of zinsdeel erin. Ook",
        "'killed' of 'dead' met een aantal ('at least 100 dead', 'kill 14'). Uitzondering: een terugblik op een",
        "eerder jaar ('the 2024 Vanuatu earthquake') valt altijd weg.",
        "",
        ", ".join(dict.fromkeys(t.HARDE_WOORDEN)),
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
    return "\n".join(r) + "\n"


if __name__ == "__main__":
    DOC.write_text(maak(), encoding="utf-8")
    print(f"Geschreven: {DOC}")
