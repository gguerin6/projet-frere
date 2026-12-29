"""Assemblage de la maison : un fichier par niveau, puis points de vue et liste des pièces.

pieces.py          emprises des pièces, matières des murs et des sols (fait autorité)
gros_oeuvre.py     murs, cloisons, sols et plafonds déduits de building.json et de pieces.py
equipements.py     catalogue d'objets paramétriques
atelier.py         catalogue de l'atelier de bricolage : machines, établi, outillage, menuiseries
vehicules.py       voitures
niveau_rdc.py      atelier, technique, garage sous la terrasse, local vélos et skis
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
        ("Atelier de bricolage", [1.15, 2.10, 0], [8.60, 3.35, 0.95], dict(oeil=1.55, champ=56, bas=0.10)),
        ("Atelier, le côté bois", [5.45, 1.85, 0], [1.10, 3.00, 0.95], dict(oeil=1.45, champ=58)),
        ("Local vélos et skis", [5.18, -2.02, 0.1], [0.9, -2.45, 1.0], dict(champ=64, bas=0.08)),
        ("Local technique", [3.30, 5.15, 0], [0.60, 4.78, 1.0], dict(oeil=1.48, champ=62, bas=0.12)),
        ("Garage, deux voitures", [12.40, 5.30, 0], [12.40, 0.50, 0.95], dict(oeil=2.10, champ=70, bas=0.25)),
        ("Atelier, la fraiseuse et l’établi", [5.20, 2.60, 0], [8.40, 4.90, 1.0], dict(champ=58)),
        ("Atelier, vers la cour", [5.05, 4.60, 0], [8.40, 0.60, 1.0], dict(champ=60)),
        ("Local vélos et skis, vers la porte", [1.05, -2.10, 0.1], [4.9, -2.30, 1.0], dict(champ=64, bas=0.08)),
    ],
    A=[
        ("Séjour, face à l’écran", [7.00, 3.22, 0], [3.90, 1.35, 0.90], dict(oeil=1.45, champ=58, bas=0.12)),
        ("Coin repas", [6.55, 3.20, 0], [8.70, 1.15, 0.85], dict(champ=58)),
        ("Cuisine", [8.60, 2.86, 0], [8.02, 6.30, 0.95], dict(champ=58)),
        ("Entrée et cuisine", [7.95, 3.58, 0], [9.30, 5.24, 1.0], dict(champ=58, bas=0.06)),
        ("Chambre 1, lit 160", [3.10, 0.80, 0], [1.0, 2.85, 0.90], dict(champ=62)),
        ("Chambre 2, deux lits", [4.55, 5.14, 0], [7.00, 5.14, 0.80], dict(champ=64, bas=0.14)),
        ("Salle de bains, buanderie", [2.70, 4.45, 0], [1.15, 6.00, 0.92], dict(oeil=1.45, champ=70, bas=0.10)),
        ("WC", [4.25, 5.34, 0], [3.48, 6.27, 0.95], dict(oeil=1.60, champ=84, bas=0.52)),
        ("Séjour, vers le repas", [3.74, 3.02, 0], [7.40, 1.72, 0.95], dict(oeil=1.45, champ=60, bas=0.025)),  # plus bas, le haut du fauteuil et un bout de table basse mordent le bord de l’image
    ],
    B=[
        ("Grande pièce de vie, vers le salon", [8.12, 2.30, 0], [2.00, 2.30, 1.00], dict(oeil=1.50, champ=60, bas=0.08)),
        ("Salon, face à l’écran", [2.45, 1.80, 0], [0.50, 4.95, 0.80], dict(oeil=1.52, champ=60, bas=0.15)),
        ("Cuisine", [6.20, 2.62, 0], [9.1, 1.45, 0.95], dict(champ=58)),
        ("Grande pièce de vie, vers la cuisine", [3.75, 2.62, 0], [8.0, 1.55, 0.95], dict(oeil=1.48, champ=60, bas=0.10)),
        ("Escalier des combles", [6.55, 0.98, 0], [4.95, 3.30, 1.30], dict(oeil=1.50, champ=66, bas=0.0)),
        ("Entrée", [7.62, 3.20, 0], [8.15, 6.40, 1.0], dict(oeil=1.45, champ=62, bas=0.06)),
        ("Salle de bains, la baignoire", [5.58, 4.42, 0], [3.75, 6.25, 0.85], dict(oeil=1.45, champ=68, bas=0.10)),
        ("WC", [6.61, 5.13, 0], [5.80, 6.15, 0.95], dict(oeil=1.60, champ=82, bas=0.50)),
        ("Salle de bains, vasques et buanderie", [5.55, 5.48, 0], [3.10, 4.74, 0.95], dict(oeil=1.45, champ=66)),
        ("Salon, vu de l’écran", [1.05, 6.05, 0], [2.05, 2.00, 0.95], dict(oeil=1.40, champ=58, bas=0.12)),
    ],
    C=[
        ("Chambre 1, lits superposés", [2.66, 0.86, 0], [4.70, 1.92, 0.95], dict(champ=68)),
        ("Chambre 1, rangement sous la pente", [4.00, 0.86, 0], [2.45, 2.30, 0.85], dict(champ=66)),
        ("Chambre 2, lit 140", [6.98, 2.93, 0], [6.30, 0.70, 0.75], dict(oeil=1.40, champ=66, bas=0.16)),
        ("Chambre 3", [6.05, 5.12, 0], [7.95, 6.54, 0.6], dict(oeil=1.45, champ=66, bas=0.15)),
        ("Salle d’eau, vers la douche", [2.50, 5.20, 0], [4.80, 5.90, 0.95], dict(oeil=1.45, champ=65.5, bas=0.18)),
        ("Palier et escalier", [3.32, 4.42, 0], [6.2, 3.95, 0.85]),
        ("Salle d’eau, vers la vasque et le WC", [4.10, 5.22, 0], [2.50, 6.10, 0.85], dict(oeil=1.55, champ=72, bas=0.36)),
    ],
    X=[
        ("Cour et atelier", [8.2, -4.6, 0.1], [11.5, 1.0, 1.3], dict(oeil=1.62, champ=62, bas=-0.06)),
        ("Escalier extérieur", [15.95, -1.75, 0.1], [15.9, 4.0, 2.2], dict(oeil=1.62, champ=66, bas=-0.08)),
        ("Passage vers les entrées", [16.05, 7.1, 2.8], [14.0, 0.5, 3.0], dict(oeil=1.62, champ=64, bas=0.14)),
        ("Terrasse", [14.5, 6.3, 3.0], [10.0, 2.5, 3.9], dict(oeil=1.62, champ=62, bas=0.06)),
        ("Entrée du logement 2", [7.9, 10.6, 5.9], [8.0, 6.5, 7.1], dict(oeil=1.62, champ=66, bas=-0.02)),
        ("Route du Camp", [13.2, 13.4, 5.6], [8.0, 6.5, 7.0], dict(oeil=1.62, champ=64, bas=-0.08)),
        ("Derrière la maison", [4.4, 12.1, 5.9], [2.1, 8.0, 5.3], dict(oeil=1.62, champ=68, bas=0.24)),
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
