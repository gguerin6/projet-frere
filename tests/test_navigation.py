"""Trois contrôles sur core/generated/navigation.json.
1. Marche simulée : une fois entré, portes extérieures refermées, quelles pièces peut-on atteindre ? Même règle que l'application (rayon 20 cm, obstacle si entre 36 cm et 1,50 m au-dessus du sol).
2. Depuis la cour, toutes portes fermées, quelles entrées ?
3. Gabarit réel : sans déplacer autre chose que les chaises, un adulte de face arrive-t-il devant chaque fenêtre et chaque équipement utile ?"""
import collections
import json
import os
import sys

from shapely.geometry import MultiPolygon, Point, box
from shapely.ops import unary_union

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/core/generated/"
lire = lambda n: json.load(open(R + n + ".json", encoding="utf-8"))
N, PIECES, ENTREES = lire("navigation"), lire("pieces")["pieces"], {e["id"]: e for e in lire("entrees")["entrees"]}
r, p, C = 0.20, 0.05, 0.5  # rayon de l'agent, pas de la grille, case de l'index d'obstacles
Z = {"rdc": 0, "n1": 2.9, "n2": 5.8, "combles": 8.72}
FACULTATIF = {"n1-placard-menage", "n2-cage-escalier", "combles-bagagerie"}  # placard, escalier, rangement bas
ATTENDU = {
    "ent-n1-terrasse": {"n1-sejour-cuisine", "n1-chambre1", "n1-chambre2", "n1-suite", "n1-salle-eau", "n1-wc", "n1-degagement"},
    "ent-n2-nord": {"n2-salon", "n2-sejour-cuisine", "n2-entree", "n2-salle-bain", "n2-wc", "n2-cellier", "combles-chambre1", "combles-chambre2", "combles-chambre3", "combles-salle-eau", "combles-palier"},
    "ent-rdc-garage": {"rdc-garage", "rdc-local-evolutif", "rdc-technique", "rdc-garages-terrasse", "rdc-atelier-bricolage"},
    "ent-rdc-abri-velos": {"rdc-abri-velos"},
}

# largeur de passage exigée partout dans les pièces de vie (m) ; obstacles pris du sol à 1,75 m de haut
GABARIT = 0.52
DEPART = {"rdc": (7.7, 1.2), "n1": (9.0, 4.25), "n2": (7.75, 6.1), "combles": (3.35, 3.55)}
MOBILE = ("chaise", "tabouret", "pouf")  # se déplacent d'une main
PORTEE = {"combles-fenetre-pignon-so": 1.0, "combles-fenetre-pignon-se": 0.55}  # au-dessus d'un lit de 90, derrière un chevet : on les ouvre en se penchant
SERRE = {"combles-fenetre-pignon-se": 0.46}  # gabarit admis : on passe de profil entre le pied du lit et le mur (47 cm)
# ce qu'il faut pouvoir approcher : identifiant -> distance maximale entre l'objet et l'endroit où l'on se tient (m) ; 0,45 par défaut
UTILES = {
    "rdc": ["rdc-ratelier-skis", "rdc-seche-chaussures", "rdc-casiers", "rdc-banc", "rdc-tableau-electrique", "rdc-arrivee-eau", "rdc-bac-laver", "rdc-recharge-velos", "rdc-borne-recharge", "rdc-etagere-metal-2", "rdc-fraiseuse", "rdc-etabli", "rdc-perceuse", "rdc-touret", "rdc-visserie", "rdc-tableau-atelier", "rdc-aspiration-atelier", "rdc-caisse-outils"],
    "n1": ["n1-cuisine--evier", "n1-cuisine--plaque", "n1-cuisine--four", "n1-cuisine--lave-vaisselle", "n1-cuisine--micro-ondes", "n1-cuisine--colonne-froid", "n1-table-repas", "n1-canape", "n1-canape-2", "n1-vestiaire", "n1-lave-linge", "n1-salle-eau--douche", "n1-salle-eau--meuble-vasque", "n1-wc-cuvette", "n1-suite-douche", "n1-suite-wc", "n1-suite-vasque",
           "n1-ch1-lit", "n1-ch1-penderie", "n1-ch2-lits-nord", "n1-ch2-lits-est", "n1-ch2-casiers", "n1-ch2-bureau", "n1-ch2-etagere", "n1-porte-fenetre-1", "n1-porte-fenetre-2", "n1-porte-fenetre-3", "n1-placard-menage"],
    "n2": ["n2-cuisine--evier", "n2-cuisine--plaque", "n2-cuisine--four", "n2-cuisine--lave-vaisselle", "n2-cuisine--micro-ondes", "n2-cuisine--colonne-froid", "n2-table-repas", "n2-canape", "n2-canape-2", "n2-bibliotheque", "n2-lave-linge", "n2-refrigerateur-2", "n2-cellier-etageres", "n2-distribution", "n2-vestiaire", "n2-placard-entree", "n2-placard-escalier-2", "n2-placard-salle-bain", "n2-salle-bain--douche", "n2-salle-bain--meuble-vasque", "n2-wc-cuvette"],
    "combles": ["combles-ch1-lit-90", "combles-ch1-lit-2", "combles-ch1-lit-3", "combles-ch1-penderie", "combles-ch2-lit", "combles-ch2-penderie", "combles-ch3-lit-1", "combles-ch3-lit-2", "combles-ch3-penderie", "combles-salle-eau--douche", "combles-salle-eau-vasque", "combles-salle-eau-wc",
                "combles-fenetre-pignon-so", "combles-fenetre-pignon-se", "combles-trappe-bagagerie", "combles-placards-palier"],
}
_E = json.load(open(R + "../data/building.json", encoding="utf-8"))["enveloppe"]
TETE = 1.70  # combles : on ne se tient que là où le rampant laisse au moins cette hauteur (m)
DEBOUT = (_E["faitage_z_interieur"] - Z["combles"] - TETE) / _E["pente_toit"]


def zone_praticable(niveau: str, gabarit: float = GABARIT) -> object:
    """partie d'un étage qu'un disque de diamètre gabarit peut occuper en venant de l'entrée : surface réellement couverte par le corps"""
    s = Z[niveau]
    sols = [box(*r).buffer(0.001) for q in PIECES if q["niveau"] == niveau for r in q["rectangles"]]
    if niveau == "combles":
        sols = [q.intersection(box(_E["faitage_x"] - DEBOUT, 0, _E["faitage_x"] + DEBOUT, 9)) for q in sols]
    seuil = lambda b, e=0.5: box(b[0] - e, b[1], b[2] + e, b[3]) if b[2] - b[0] < b[3] - b[1] else box(b[0], b[1] - e, b[2], b[3] + e)  # toute l'épaisseur du mur ; les murs sont retirés ensuite
    sols += [seuil(b) for b in (o["boite"] for o in N["portes"]) if s - 0.1 < b[4] < s + 0.3]
    murs = [box(*o["boite"][:4]) for o in N["obstacles"] if o["boite"][5] > s + 0.12 and o["boite"][4] < s + 1.75 and not any(m in (o.get("objet") or "") for m in MOBILE)]
    libre = unary_union(sols).difference(unary_union(murs)).buffer(-gabarit / 2)
    p = Point(DEPART[niveau])
    m = [g for g in (libre.geoms if isinstance(libre, MultiPolygon) else [libre]) if g.distance(p) < 0.35]
    assert m, ("départ impossible", niveau)
    return max(m, key=lambda g: g.area).buffer(gabarit / 2)


def index(boites: list) -> dict:
    """obstacles gonflés du rayon, rangés par cases de 50 cm"""
    I = collections.defaultdict(list)
    for x0, y0, x1, y1, z0, z1 in boites:
        b = (x0 - r, y0 - r, x1 + r, y1 + r, z0, z1)
        for i in range(int(b[0] // C), int(b[2] // C) + 1):
            for j in range(int(b[1] // C), int(b[3] // C) + 1):
                I[i, j].append(b)
    return I


def sol(x: float, y: float, z: float) -> float | None:
    """altitude du sol praticable le plus haut, au plus 45 cm au-dessus des pieds"""
    h = None
    for s in N["surfaces"]:
        a, b, c, d = s["rect"]
        if a <= x <= c and b <= y <= d:
            q = s["z"]
            if s["type"] == "rampe":
                dx, dy, _ = s["direction"]
                t = ((x - a) / (c - a) if dx > 0 else (c - x) / (c - a)) if dx else ((y - b) / (d - b) if dy > 0 else (d - y) / (d - b))
                q += (s["z_arrivee"] - q) * t
            if q <= z + 0.45 and (h is None or q > h):
                h = q
    return h


def explorer(depart: list, I: dict) -> list[tuple]:
    libre = lambda x, y, z: not any(x > o[0] and x < o[2] and y > o[1] and y < o[3] and o[4] < z + 1.5 and o[5] > z + 0.36 for o in I.get((int(x // C), int(y // C)), ()))
    x, y, z = depart
    z = sol(x, y, z + 0.1)
    assert z is not None and libre(x, y, z), ("départ impossible", depart)
    d = (round(x / p), round(y / p))
    vu, f, pts = {(*d, round(z * 2))}, collections.deque([(*d, z)]), []
    while f:
        i, j, z = f.popleft()
        pts.append((i * p, j * p, z))
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            X, Y = (i + a) * p, (j + b) * p
            h = sol(X, Y, z)
            if h is None or h < z - 0.9 or not libre(X, Y, h):
                continue
            k = (i + a, j + b, round(h * 2))
            if k not in vu:
                vu.add(k)
                f.append((i + a, j + b, h))
    return pts


def main() -> int:
    ko = []
    murs = [o["boite"] for o in N["obstacles"]]
    dehors_ = {e["porte"] for e in ENTREES.values()}
    I = index(murs + [o["boite"] for o in N["portes"] if o["objet"] in dehors_])
    n = 0
    for e, attendu in ATTENDU.items():
        pts, atteint = explorer(ENTREES[e]["interieur"], I), set()
        for q in PIECES:
            if q["niveau"] == "ext":
                continue
            s = p * p * sum(1 for x, y, z in pts if abs(z - Z[q["niveau"]]) < 0.2 and any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in q["rectangles"]))
            if s > min(0.4, 0.06 * q["surface_m2"]):
                atteint.add(q["id"])
        n += len(atteint - FACULTATIF)
        print(e, "->", ", ".join(sorted(atteint)))
        ko += [f"{e} : {k} inatteignable" for k in sorted(attendu - atteint)] + [f"{e} : {k} atteint à tort (logements séparés)" for k in sorted(atteint - attendu - FACULTATIF)]
    # dehors, portes fermées : de la cour aux deux entrées, aux garages et à l'abri à vélos
    dehors = explorer([8.0, -3.0, 0.2], index(murs + [o["boite"] for o in N["portes"]]))
    seuils = [e for e in ENTREES.values() if not e.get("secondaire")]
    for e in seuils:
        x, y, z = e["exterieur"]
        if not any(abs(a - x) < 0.3 and abs(b - y) < 0.3 and abs(c - z) < 0.3 for a, b, c in dehors):
            ko.append(f"{e['id']} : inaccessible à pied depuis la cour")
    if any(0.55 < x < 9.45 and 0.7 < y < 6.4 and z > -0.2 for x, y, z in dehors):
        ko.append("on entre dans la maison sans ouvrir de porte")
    # gabarit réel
    boites = {o["id"]: o["boite"] for o in lire("objets")["objets"]}
    for niveau, utiles in UTILES.items():
        L = zone_praticable(niveau)
        for i in utiles:
            if i not in boites:
                ko.append(f"{i} : objet introuvable")
                continue
            b = boites[i]
            d = (zone_praticable(niveau, SERRE[i]) if i in SERRE else L).distance(box(b[0], b[1], b[3], b[4]))
            if d > PORTEE.get(i, 0.45):
                ko.append(f"{i} : on ne s'en approche qu'à {d:.2f} m")
        print(f"{niveau} : {len(utiles)} équipements et fenêtres accessibles de face, passages de {GABARIT * 100:.0f} cm au moins")
    if ko:
        print("\n".join(ko))
        return 1
    print(f"{n} pièces atteintes depuis leurs entrées, logements bien séparés, {len(seuils)} entrées accessibles à pied depuis la cour")
    return 0


if __name__ == "__main__":
    sys.exit(main())
