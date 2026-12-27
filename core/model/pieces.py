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
    "rdc-sol-local": ("Sol antidérapant du local évolutif", "resine"),
    "rdc-sol-technique": ("Sol du local technique", "beton"),
    "rdc-sol-garages": ("Dalle du garage sous terrasse", "beton"),
    "rdc-sol-atelier": ("Sol peint de l’atelier", "resine"),
    "n1-sol-parquet": ("Parquet du 1er", "parquet"),
    "n1-sol-salle-eau": ("Carrelage des pièces d’eau du 1er", "granit"),
    "n1-sol-entree": ("Carrelage de l’entrée", "granit"),
    "n2-sol-parquet": ("Parquet du 2e", "parquet"),
    "n2-sol-salle-bain": ("Carrelage des pièces d’eau du 2e", "granit"),
    "n2-sol-entree": ("Carrelage de l’entrée", "granit"),
    "combles-sol": ("Parquet des combles", "parquet"),
    "combles-sol-salle-eau": ("Carrelage de la salle d’eau des combles", "granit"),
}

PIECES = [
    # rez-de-chaussée
    _p("rdc-garage", "G", "Garage du rez-de-chaussée", "rdc-sol", (5.85, 0.45, 9.55, 6.60), (4.40, 4.05, 5.85, 6.60), mur="betonmur"),
    _p("rdc-local-evolutif", "G", "Local à skis", "rdc-sol-local", (0.45, 0.45, 5.75, 3.95)),
    _p("rdc-technique", "G", "Local technique", "rdc-sol-technique", (0.45, 4.05, 4.30, 6.60)),
    _p("rdc-garages-terrasse", "G", "Garage sous terrasse", "rdc-sol-garages", (10.0, 0.20, 12.42, 5.50), mur="betonmur", h=2.50),
    _p("rdc-atelier-bricolage", "G", "Atelier de bricolage", "rdc-sol-atelier", (12.52, 0.20, 15.10, 5.50), h=2.40),
    _p("rdc-abri-velos", "G", "Abri à vélos", "", (0.31, -3.84, 5.59, 0.0)),
    # logement 1
    _p("n1-sejour-cuisine", "A", "Séjour, cuisine", "n1-sol-parquet", (3.49, 0.55, 9.45, 3.41), (7.09, 3.41, 9.45, 6.50), logement=1),
    _p("n1-chambre1", "A", "Chambre 1", "n1-sol-parquet", (0.55, 0.55, 3.40, 3.55), logement=1),
    _p("n1-chambre2", "A", "Chambre 2, cabine", "n1-sol-parquet", (4.40, 3.50, 7.00, 6.50), (4.00, 5.83, 4.40, 6.50), logement=1),
    _p("n1-suite", "A", "Salle d’eau de la chambre 1", "n1-sol-salle-eau", (0.55, 3.64, 2.05, 5.25), h=2.40, logement=1),
    _p("n1-salle-eau", "A", "Salle d’eau, buanderie", "n1-sol-salle-eau", (2.14, 4.59, 3.40, 6.50), (0.55, 5.34, 2.14, 6.50), h=2.40, logement=1),
    _p("n1-wc", "A", "WC", "n1-sol-salle-eau", (2.14, 3.64, 3.40, 4.50), h=2.40, logement=1),
    _p("n1-degagement", "A", "Dégagement", "n1-sol-parquet", (3.49, 3.41, 4.31, 5.74), h=2.40, logement=1),
    _p("n1-placard-menage", "A", "Placard ménage", "n1-sol-parquet", (3.49, 5.83, 3.95, 6.50), h=2.40, logement=1),
    # logement 2, 2e étage
    _p("n2-salon", "B", "Salon", "n2-sol-parquet", (0.55, 0.55, 3.59, 4.36), logement=2),
    _p("n2-sejour-cuisine", "B", "Cuisine, repas", "n2-sol-parquet", (3.59, 0.55, 9.45, 2.995), (8.22, 2.995, 9.45, 3.60), logement=2),
    _p("n2-cage-escalier", "B", "Escalier", "", (3.68, 3.085, 6.32, 3.965), logement=2),
    _p("n2-entree", "B", "Entrée", "n2-sol-entree", (4.50, 4.05, 8.13, 6.50), (8.13, 4.31, 9.45, 6.50), (8.22, 3.69, 9.45, 4.31), (6.95, 3.085, 8.13, 4.05), (6.32, 3.085, 6.95, 3.965), logement=2),
    _p("n2-salle-bain", "B", "Salle d’eau", "n2-sol-salle-bain", (1.89, 4.45, 4.41, 5.57), (1.89, 5.57, 2.80, 6.50), (3.68, 4.05, 4.41, 4.45), h=2.40, logement=2),
    _p("n2-wc", "B", "WC", "n2-sol-salle-bain", (3.20, 5.66, 4.41, 6.50), h=2.40, logement=2),
    _p("n2-cellier", "B", "Cellier, buanderie", "n2-sol-salle-bain", (0.55, 4.45, 1.80, 6.50), h=2.40, logement=2),
    # logement 2, combles
    _p("combles-chambre1", "C", "Chambre 1", "combles-sol", (0.95, 0.55, 5.20, 2.995), logement=2),
    _p("combles-chambre2", "C", "Chambre 2", "combles-sol", (5.29, 0.55, 9.05, 2.995), (6.41, 2.995, 7.25, 4.84), (7.25, 3.085, 9.05, 4.36), logement=2),
    _p("combles-chambre3", "C", "Chambre 3", "combles-sol", (4.94, 4.93, 9.05, 6.50), (7.34, 4.45, 9.05, 4.93), logement=2),
    _p("combles-salle-eau", "C", "Salle d’eau", "combles-sol-salle-eau", (3.05, 4.93, 4.85, 6.50), logement=2),
    _p("combles-bagagerie", "C", "Rangement bas, ventilation", "combles-sol", (0.95, 3.085, 2.09, 6.50), (2.09, 4.22, 2.60, 6.50), (2.60, 4.93, 2.96, 6.50), logement=2),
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
    ("G", "O", (12.3, 0.2, 12.5, 5.5), "mur"),  # cloison neuve de l'atelier, vue du garage
    # 1er étage
    ("A", "E", (0.5, 0.5, 0.7, 3.55), "teinte"),
    ("A", "O", (6.8, 3.5, 7.02, 6.5), "teinte"),
    ("A", "E", (2.1, 3.6, 2.3, 4.5), "teinte"),
    ("A", "NSEO", (0.5, 4.33, 1.47, 5.3), "zellige"),
    ("A", "NSEO", (0.5, 5.3, 1.77, 6.55), "zellige"),
    # 2e étage
    ("B", "E", (0.5, 0.5, 0.7, 4.36), "pierre"),
    ("B", "NSEO", (1.85, 5.28, 2.85, 6.55), "zellige"),
    ("B", "E", (3.1, 5.6, 3.4, 6.5), "teinte"),
    ("B", "O", (3.5, 2.9, 3.62, 4.4), "chene"),  # mur de l'écran, au bout de l'escalier
    # combles
    ("C", "N", (0.9, 0.5, 9.1, 0.6), "teinte"),  # pignon sud, chambres 1 et 2
    ("C", "S", (4.94, 6.45, 9.1, 6.55), "teinte"),  # chambre 3, au nord
    ("C", "NSEO", (3.9, 5.55, 4.9, 6.55), "zellige"),
    ("C", "NEO", (3.66, 3.05, 6.35, 4.0), "mur"),  # cage d'escalier au-dessus de la dalle : la trémie n'est dans aucune pièce des combles
]

SOLS = [
    ("A", "n1-sol-entree", (7.75, 3.55, 9.45, 4.85)),
    ("B", "n2-sol-parquet", (3.68, 3.085, 6.32, 3.965)),
]
