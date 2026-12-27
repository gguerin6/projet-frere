"""Assemblage de la maison : un fichier par niveau, puis points de vue et liste des pièces.

pieces.py          emprises des pièces, matières des murs et des sols (fait autorité)
gros_oeuvre.py     murs, cloisons, sols et plafonds déduits de building.json et de pieces.py
equipements.py     catalogue d'objets paramétriques
atelier.py         catalogue de l'atelier de bricolage : machines, établi, outillage, menuiseries
vehicules.py       voitures
niveau_rdc.py      garage, local à skis évolutif, technique, garage et atelier sous terrasse, abri à vélos
niveau_n1.py       logement 1
niveau_n2.py       logement 2, 2e étage
niveau_combles.py  logement 2, combles
exterieur.py       façades, toiture, terrain, accès, voisins, neige
"""
from equipements import *
import niveau_rdc, niveau_n1, niveau_n2, niveau_combles, exterieur, environs  # noqa: E401,F401  (chaque import construit son niveau)
from pieces import EXTERIEURS, PIECES

# points de vue : (nom, position [x, y, hauteur au-dessus du niveau], point visé, réglages de l'appareil s'ils diffèrent de PRISE)
# l'appareil est toujours de niveau : oeil = hauteur au-dessus du sol, champ = angle vertical, bas = part de l'image dont le cadre descend (négatif : il monte)
PRISE = dict(oeil=1.36, champ=55, bas=0.10)
VIEWS = dict(
    G=[
        ("Garage", [6.25, 0.95, 0], [8.2, 6.0, 0.9]),
        ("Local à skis, retour des pistes", [5.35, 1.18, 0], [1.4, 2.6, 0.95]),
        ("Local à skis, côté sec", [5.30, 3.02, 0], [1.3, 3.0, 1.0]),
        ("Local technique", [3.95, 4.80, 0], [1.2, 5.9, 1.1]),
        ("Garage sous la terrasse", [10.30, 5.20, 0], [12.0, 1.3, 0.95]),
        ("Atelier de bricolage", [13.70, 0.75, 0], [13.30, 4.6, 1.0]),
        ("Atelier, vers la cour", [13.12, 4.02, 0], [14.05, 0.3, 1.0]),
        ("Abri à vélos", [5.20, -1.62, 0.1], [1.2, -1.95, 1.0]),
    ],
    A=[
        ("Séjour, face à l’écran", [7.30, 1.66, 0], [3.50, 1.72, 0.95], dict(oeil=1.42, bas=0.14)),
        ("Coin repas", [7.30, 3.05, 0], [9.0, 1.5, 0.85]),
        ("Cuisine", [8.75, 3.95, 0], [7.7, 6.3, 0.95]),
        ("Entrée et cuisine", [7.95, 3.60, 0], [9.35, 5.15, 1.0], dict(champ=64, bas=0.06)),
        ("Chambre 1, lit 160", [3.10, 0.90, 0], [0.9, 2.5, 0.85]),
        ("Salle d’eau de la chambre 1", [1.83, 3.86, 0], [1.50, 5.20, 0.9], dict(oeil=1.45, champ=68, bas=0.10)),
        ("Chambre 2, quatre couchages", [4.72, 5.02, 0], [6.6, 5.0, 0.95]),
        ("Salle d’eau, buanderie", [3.22, 5.36, 0], [1.75, 5.30, 0.9], dict(oeil=1.45, champ=70)),
        ("WC", [3.24, 4.02, 0], [2.2, 4.08, 0.95], dict(oeil=1.45, champ=72, bas=0.30)),
        ("Séjour, vers le repas", [4.18, 0.85, 0], [6.70, 2.40, 0.85], dict(champ=60, bas=0.12)),
    ],
    B=[
        ("Salon", [3.30, 3.62, 0], [1.55, 1.0, 0.80], dict(oeil=1.45, champ=62, bas=0.12)),
        ("Salon, face à l’écran", [2.42, 1.67, 0], [2.60, 4.36, 0.95], dict(champ=62, ev=0.2)),
        ("Cuisine", [6.62, 2.62, 0], [9.1, 1.7, 0.95]),
        ("Table de neuf", [7.55, 2.45, 0], [4.7, 1.3, 0.85]),
        ("Escalier des combles", [7.78, 3.35, 0], [5.0, 3.55, 1.55]),
        ("Entrée nord", [6.00, 5.70, 0], [9.30, 5.05, 1.0], dict(champ=58, bas=0.08)),
        ("Salle d’eau", [3.48, 5.32, 0], [2.05, 4.90, 0.9], dict(oeil=1.45, champ=66)),
        ("WC", [4.27, 6.00, 0], [3.2, 6.08, 0.95], dict(oeil=1.45, champ=72, bas=0.30)),
        ("Cellier, buanderie", [1.35, 4.70, 0], [1.1, 6.3, 1.1]),
    ],
    C=[
        ("Chambre 1, trois lits", [4.40, 2.45, 0], [2.60, 0.80, 0.6], dict(champ=68)),
        ("Chambre 1, vers l’armoire", [3.08, 1.80, 0], [5.0, 1.75, 0.90]),
        ("Chambre 2, lit 140", [6.98, 2.93, 0], [6.30, 0.70, 0.75], dict(champ=64)),
        ("Chambre 3, deux lits", [5.40, 5.18, 0], [7.50, 6.10, 0.5], dict(oeil=1.32, champ=66, bas=0.08)),
        ("Salle d’eau", [3.48, 5.13, 0], [4.55, 5.95, 0.95], dict(champ=66)),
        ("Palier et escalier", [3.32, 4.42, 0], [6.2, 3.95, 0.85]),
    ],
    X=[
        ("Cour et garages", [8.2, -4.6, 0.1], [11.5, 1.0, 1.3], dict(oeil=1.62, champ=62, bas=-0.06)),
        ("Escalier extérieur", [15.95, -1.75, 0.1], [15.9, 4.0, 2.2], dict(oeil=1.62, champ=66, bas=-0.08)),
        ("Passage vers les entrées", [16.05, 7.1, 2.8], [15.6, 0.5, 3.0], dict(oeil=1.62, champ=64, bas=0.14)),
        ("Terrasse", [14.5, 6.3, 3.0], [10.0, 2.5, 3.9], dict(oeil=1.62, champ=62, bas=0.06)),
        ("Entrée du logement 2", [7.9, 10.6, 5.9], [8.0, 6.5, 7.1], dict(oeil=1.62, champ=66, bas=-0.02)),
        ("Route du Camp", [13.2, 13.4, 5.6], [8.0, 6.5, 7.0], dict(oeil=1.62, champ=64, bas=-0.08)),
        ("Bûcher et pompe à chaleur", [4.4, 12.1, 5.9], [1.3, 8.2, 5.3], dict(oeil=1.62, champ=68, bas=0.24)),
        ("Balcon", [8.9, -0.55, 2.95], [2.0, -0.5, 3.9], dict(oeil=1.62, champ=64, bas=0.08)),
        ("Route des Launes", [13.2, -10.9, -0.5], [5.9, 0.4, 4.4], dict(oeil=1.62, champ=60, bas=-0.21)),
    ],
)
VIEWS = {z: [(n, p, q, {**PRISE, **(c[0] if c else {})}) for n, p, q, *c in L] for z, L in VIEWS.items()}

# pièces : (zone, nom, x0, y0, x1, y1, extérieur, altitude basse, altitude haute) ; un nom vide prolonge la pièce précédente
ROOMS, ROOM_IDS = [], []
for q in PIECES:
    for i, r in enumerate(q["rects"]):
        z0 = -0.6 if q["zone"] == "G" else ZH[q["zone"]] - 0.4
        ROOMS.append((q["zone"], q["nom"] if i == 0 else "", *r, 0, z0, ZH[q["zone"]] + 1.6))
        ROOM_IDS.append(q["id"])
for i, nom, r, z0, z1 in EXTERIEURS:
    ROOMS.append(("X", nom, *r, 1, z0, z1))
    ROOM_IDS.append(i)
assert len(ROOM_IDS) == len(ROOMS) and all(v in "GABCX" for v in VIEWS)
