"""Turn a job's free text location into a city and a German state.

Covers the 16 states and the cities where most ads are posted. Anything else keeps state None,
and the pipeline's quality check reports how many jobs that was.
"""
from __future__ import annotations

import re

STATES = {
    "Baden-Württemberg": ["baden-württemberg", "baden-wuerttemberg", "baden württemberg"],
    "Bavaria": ["bavaria", "bayern"],
    "Berlin": ["berlin"],
    "Brandenburg": ["brandenburg"],
    "Bremen": ["bremen"],
    "Hamburg": ["hamburg"],
    "Hesse": ["hesse", "hessen"],
    "Lower Saxony": ["lower saxony", "niedersachsen"],
    "Mecklenburg-Vorpommern": ["mecklenburg-vorpommern", "mecklenburg"],
    "North Rhine-Westphalia": ["north rhine-westphalia", "nordrhein-westfalen", "nrw"],
    "Rhineland-Palatinate": ["rhineland-palatinate", "rheinland-pfalz"],
    "Saarland": ["saarland"],
    "Saxony": ["saxony", "sachsen"],
    "Saxony-Anhalt": ["saxony-anhalt", "sachsen-anhalt"],
    "Schleswig-Holstein": ["schleswig-holstein"],
    "Thuringia": ["thuringia", "thüringen", "thueringen"],
}

# City as shown, its state, and other spellings seen in ads.
CITIES = [
    ("Berlin", "Berlin", []), ("Hamburg", "Hamburg", []), ("Munich", "Bavaria", ["münchen", "muenchen"]),
    ("Cologne", "North Rhine-Westphalia", ["köln", "koeln"]), ("Frankfurt", "Hesse", ["frankfurt am main"]),
    ("Stuttgart", "Baden-Württemberg", []), ("Düsseldorf", "North Rhine-Westphalia", ["dusseldorf", "duesseldorf"]),
    ("Leipzig", "Saxony", []), ("Dortmund", "North Rhine-Westphalia", []), ("Essen", "North Rhine-Westphalia", []),
    ("Bremen", "Bremen", []), ("Dresden", "Saxony", []), ("Hanover", "Lower Saxony", ["hannover"]),
    ("Nuremberg", "Bavaria", ["nürnberg", "nuernberg"]), ("Duisburg", "North Rhine-Westphalia", []),
    ("Bochum", "North Rhine-Westphalia", []), ("Wuppertal", "North Rhine-Westphalia", []),
    ("Bielefeld", "North Rhine-Westphalia", []), ("Bonn", "North Rhine-Westphalia", []),
    ("Münster", "North Rhine-Westphalia", ["muenster"]), ("Mannheim", "Baden-Württemberg", []),
    ("Karlsruhe", "Baden-Württemberg", []), ("Augsburg", "Bavaria", []), ("Wiesbaden", "Hesse", []),
    ("Aachen", "North Rhine-Westphalia", []), ("Kiel", "Schleswig-Holstein", []), ("Halle", "Saxony-Anhalt", ["halle (saale)"]),
    ("Magdeburg", "Saxony-Anhalt", []), ("Freiburg", "Baden-Württemberg", ["freiburg im breisgau"]),
    ("Lübeck", "Schleswig-Holstein", ["luebeck"]), ("Erfurt", "Thuringia", []), ("Rostock", "Mecklenburg-Vorpommern", []),
    ("Mainz", "Rhineland-Palatinate", []), ("Kassel", "Hesse", []), ("Saarbrücken", "Saarland", ["saarbruecken"]),
    ("Potsdam", "Brandenburg", []), ("Heidelberg", "Baden-Württemberg", []), ("Darmstadt", "Hesse", []),
    ("Regensburg", "Bavaria", []), ("Ingolstadt", "Bavaria", []), ("Würzburg", "Bavaria", ["wuerzburg"]),
    ("Wolfsburg", "Lower Saxony", []), ("Göttingen", "Lower Saxony", ["goettingen"]), ("Ulm", "Baden-Württemberg", []),
    ("Jena", "Thuringia", []), ("Chemnitz", "Saxony", []), ("Braunschweig", "Lower Saxony", []),
    ("Osnabrück", "Lower Saxony", ["osnabrueck"]), ("Oldenburg", "Lower Saxony", []), ("Paderborn", "North Rhine-Westphalia", []),
    ("Gütersloh", "North Rhine-Westphalia", ["guetersloh"]), ("Walldorf", "Baden-Württemberg", []),
    ("Eschborn", "Hesse", []), ("Garching", "Bavaria", ["garching bei münchen"]), ("Erlangen", "Bavaria", []),
]

_CITY_RX = [(re.compile(rf"(?<![\w-]){re.escape(n)}(?![\w-])", re.I), city, state)
            for city, state, alts in CITIES for n in [city.lower(), *alts]]
_STATE_RX = [(re.compile(rf"(?<![\w-]){re.escape(n)}(?![\w-])", re.I), state) for state, names in STATES.items() for n in names]
_REMOTE = re.compile(r"\b(remote|home ?office|anywhere|deutschlandweit|bundesweit)\b", re.I)


def place(location: str, remote: bool = False) -> tuple[str | None, str | None]:
    """(city, state) for a location string. Remote only ads give ('Remote', None)."""
    text = location or ""
    for rx, city, state in _CITY_RX:  # cities first: "Frankfurt, Hessen" should name the city
        if rx.search(text):
            return city, state
    for rx, state in _STATE_RX:
        if rx.search(text):
            return None, state
    if remote or _REMOTE.search(text):
        return "Remote", None
    return None, None
