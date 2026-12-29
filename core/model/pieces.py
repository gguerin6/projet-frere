"""Pièces du projet : emprises entre cloisons, matières des murs et des sols, hauteur des plafonds. Fait autorité.

PIECES      une fiche par pièce ; rects = [x0,y0,x1,y1] (repère maison) ; h = hauteur sous plafond si elle est abaissée
EXTERIEURS  zones de circulation extérieures, avec leur plage d'altitude
FINITIONS   matière particulière d'une bande de mur : (zone, normales visibles, rectangle, matière), prioritaire sur la pièce
SOLS        zones de sol particulières, découpées dans le sol de la pièce : (zone, id, nom, matière, rectangle)
"""


def _p(id: str, zone: str, nom: str, sol: str, *rects: tuple, mur: str = "mur", h: float | None = None, logement: int | None = None) -> dict:
    return dict(id=id, zone=zone, nom=nom, sol=sol, rects=list(rects), mur=mur, h=h, logement=logement)


# identifiant et matière de chaque revêtement de sol
REVETEMENTS = {
    "rdc-sol": ("Sol béton du garage", "beton"),
    "rdc-sol-technique": ("Sol du local technique", "beton"),
    "rdc-sol-atelier": ("Sol peint de l’atelier", "resine"),
    "n1-sol-parquet": ("Parquet du 1er", "parquet"),
    "n1-sol-salle-eau": ("Dalles de pierre claire des pièces d’eau du 1er", "calcaire"),
    "n1-sol-entree": ("Dalles de pierre claire de l’entrée", "calcaire"),
    "n2-sol-parquet": ("Parquet du 2e", "parquet"),
    "n2-sol-salle-bain": ("Dalles de pierre claire des pièces d’eau du 2e", "calcaire"),
    "n2-sol-entree": ("Dalles de pierre claire de l’entrée", "calcaire"),
    "combles-sol": ("Parquet des combles", "parquet"),
    "combles-sol-salle-eau": ("Dalles de pierre claire de la salle d’eau des combles", "calcaire"),
}

PIECES = [
    # rez-de-chaussée
    _p("rdc-garage", "G", "Garage sous la terrasse", "rdc-sol", (10.0, 0.20, 15.10, 5.50), h=2.50),
    _p("rdc-technique", "G", "Local technique", "rdc-sol-technique", (0.45, 4.05, 4.30, 6.60)),
    _p("rdc-atelier-bricolage", "G", "Atelier de bricolage", "rdc-sol-atelier", (0.45, 0.45, 9.55, 3.95), (4.40, 3.95, 9.55, 6.60), h=2.55),
    _p("rdc-abri-velos", "G", "Local vélos et skis", "", (0.31, -3.84, 5.59, 0.0)),
    # logement 1
    _p("n1-sejour-cuisine", "A", "Séjour, cuisine", "n1-sol-parquet", (3.49, 0.55, 9.45, 3.69), (7.09, 3.69, 9.45, 6.50), logement=1),
    _p("n1-chambre1", "A", "Chambre 1", "n1-sol-parquet", (0.55, 0.55, 3.40, 3.55), logement=1),
    _p("n1-chambre2", "A", "Chambre 2", "n1-sol-parquet", (4.40, 3.78, 7.00, 6.50), logement=1),
    _p("n1-salle-eau", "A", "Salle de bains, buanderie", "n1-sol-salle-eau", (0.55, 4.33, 2.80, 6.50), (2.80, 4.33, 3.40, 5.66), (2.14, 3.64, 3.40, 4.33), h=2.40, logement=1),
    _p("n1-wc", "A", "WC", "n1-sol-salle-eau", (3.49, 5.26, 4.31, 6.50), h=2.40, logement=1),
    _p("n1-degagement", "A", "Dégagement", "n1-sol-parquet", (3.49, 3.69, 4.31, 5.17), h=2.40, logement=1),
    # logement 2, 2e étage
    _p("n2-sejour-cuisine", "B", "Grande pièce de vie", "n2-sol-parquet", (0.55, 0.55, 3.59, 3.965), (0.55, 3.965, 2.71, 6.50), (3.59, 0.55, 9.45, 2.995), (3.68, 2.995, 7.10, 3.085), (6.32, 3.085, 7.10, 3.965), (7.10, 2.995, 9.45, 4.35), logement=2),
    _p("n2-cage-escalier", "B", "Escalier", "", (3.68, 3.085, 6.32, 3.965), logement=2),
    _p("n2-entree", "B", "Entrée", "n2-sol-entree", (7.24, 4.35, 9.45, 6.50), (6.74, 5.05, 7.24, 6.50), (5.86, 4.05, 7.10, 4.96), (7.10, 4.35, 7.24, 4.96), logement=2),
    _p("n2-salle-bain", "B", "Salle de bains, buanderie", "n2-sol-salle-bain", (2.80, 4.05, 5.77, 5.66), (3.20, 5.66, 5.77, 6.50), h=2.40, logement=2),
    _p("n2-wc", "B", "WC", "n2-sol-salle-bain", (5.86, 5.05, 6.67, 6.50), h=2.40, logement=2),
    # logement 2, combles
    _p("combles-chambre1", "C", "Chambre 1", "combles-sol", (0.95, 0.55, 5.20, 2.995), logement=2),
    _p("combles-chambre2", "C", "Chambre 2", "combles-sol", (5.29, 0.55, 9.05, 2.995), (6.41, 2.995, 7.25, 4.84), (7.25, 3.085, 9.05, 4.36), logement=2),
    _p("combles-chambre3", "C", "Chambre 3", "combles-sol", (5.44, 4.93, 9.05, 6.50), (7.34, 4.45, 9.05, 4.93), logement=2),
    _p("combles-salle-eau", "C", "Salle d’eau", "combles-sol-salle-eau", (2.35, 4.93, 5.35, 6.50), logement=2),
    _p("combles-bagagerie", "C", "Rangement bas, ventilation", "combles-sol", (0.95, 3.085, 2.09, 6.50), (2.09, 4.22, 2.60, 4.84), (2.09, 4.84, 2.26, 6.50), logement=2),
    _p("combles-palier", "C", "Palier", "combles-sol", (2.69, 3.085, 3.68, 4.84), (2.09, 3.085, 2.69, 4.22), (3.68, 3.965, 6.32, 4.84), logement=2),
]

# (id, nom, rectangle, altitude basse, altitude haute)
EXTERIEURS = [
    ("ext-cour", "Cour", (-0.20, -5.20, 17.0, 0.0), -0.5, 0.1),
    ("ext-route-des-launes", "Route des Launes", (-8.70, -11.50, 21.70, -5.20), -1.0, 0.1),
    ("ext-escalier-est", "Escalier extérieur", (15.30, -1.35, 16.95, 3.76), -0.4, 2.3),
    ("ext-passage-est", "Passage extérieur", (15.35, 3.76, 16.62, 7.75), 2.2, 2.8),
    ("ext-terrasse-est", "Terrasse", (9.80, -0.10, 15.35, 9.90), 2.7, 3.3),
    ("ext-balcon-sud", "Balcon", (0.0, -1.10, 10.0, 0.30), 2.7, 2.95),
    ("ext-montee-nord-est", "Montée vers la route du Camp", (15.35, 7.75, 16.62, 11.10), 2.7, 5.3),
    ("ext-route-du-camp", "Route du Camp", (3.0, 11.05, 17.0, 14.5), 5.0, 6.1),
    ("ext-arrivee-nord", "Arrivée nord", (5.90, 6.75, 9.25, 11.60), 5.6, 5.95),
]

FINITIONS = [
    # rez-de-chaussée : pierre existante sur les murs extérieurs de la maison
    ("G", "N", (0.4, 0.44, 9.6, 0.7), "pierre"),
    ("G", "S", (4.4, 6.4, 9.6, 6.62), "pierre"),
    ("G", "E", (0.44, 0.4, 0.7, 3.95), "pierre"),
    ("G", "O", (9.4, 0.4, 9.56, 6.6), "pierre"),
    # 1er étage
    ("A", "E", (0.5, 0.5, 0.7, 3.55), "teinte"),
    ("A", "S", (3.49, 6.45, 4.31, 6.55), "teinte"),  # WC, au fond
    ("A", "NSEO", (0.5, 5.08, 1.57, 6.55), "calcaire"),  # douche, du sol au plafond
    # 2e étage
    ("B", "E", (0.5, 0.5, 0.7, 6.55), "moellon"),  # tout le mur ouest du salon : une image faite pour lui, posée une seule fois
    ("B", "NSEO", (3.15, 5.66, 5.82, 6.55), "calcaire"),  # autour de la baignoire et du banc, du sol au plafond
    ("B", "S", (5.86, 6.45, 6.67, 6.55), "teinte"),  # WC, au fond
    ("B", "O", (3.5, 2.9, 3.62, 4.0), "chene"),  # bout de l'escalier
    ("B", "E", (3.68, 2.9, 3.75, 4.0), "chene"),  # son revers, qui dépasse de 6,5 cm le nu des placards : blanc, il coupait le chêne d'une bande de haut en bas
    # combles
    ("C", "N", (5.2, 0.5, 9.1, 0.6), "teinte"),  # pignon sud, chambre 2 ; la chambre 1, comme la chambre 2 du 1er, n'a qu'une petite fenêtre : tous ses murs restent clairs
    ("C", "S", (5.44, 6.45, 9.1, 6.55), "teinte"),  # chambre 3, au nord
    ("C", "NSEO", (4.35, 4.9, 5.4, 6.55), "calcaire"),  # douche
    ("C", "NEO", (3.66, 3.05, 6.35, 4.0), "mur"),  # cage d'escalier au-dessus de la dalle : la trémie n'est dans aucune pièce des combles
]

SOLS = [
    ("A", "n1-sol-entree", (7.09, 3.69, 9.45, 6.50)),  # toute l'alcôve de l'entrée et de la cuisine, jusqu'au nu de la cloison : on se déchausse et on cuisine sur la pierre
    ("B", "n2-sol-parquet", (3.68, 3.085, 6.32, 3.965)),
    ("B", "n2-sol-entree", (7.10, 3.965, 9.45, 4.35)),  # une seule droite entre pierre et parquet, dans le prolongement du mur de l'escalier
]

# calepinage : décalage de la trame des dalles (est, nord) pour que la coupe la plus étroite visible fasse 22 cm, comme le poserait un carreleur
TRAMES = {"n1-sol-entree": (0.17, 0.0), "n1-sol-salle-eau": (0.17, 0.10)}
