"""Heure bleue des vues à 360 degrés du soir, sans autre dépendance : soleil couché, ciel encore bleu, et les lampes comme on les allume pour dîner.
Les lampes basses (lampadaire, appliques, suspensions) dessinent la pièce ; le plafond et les bandeaux baissent, comme sur un variateur ; personne à l'atelier ni au garage.
part() sert à la lumière précalculée (scene.py, MAISON_SOIR=1) et aux images (photos.py, met_le_soir) : la même règle des deux côtés, sinon les rebonds ne vont plus avec les lampes."""
CIEL = 0.003  # clarté du ciel qui éclaire les surfaces mates (1,15 en plein jour) : une vingtaine de lux dehors, une demi-heure après le coucher ; de la cour, les fenêtres sont 2 à 9 fois plus claires que la façade
BLEU = (0.48, 0.62, 1.0)  # ciel d'environ 14 000 K
PAYSAGE = (0.012, 1.5)  # clarté du panorama vu par les fenêtres, et contraste : ciel encore bleu, montagnes presque noires
TERRE = 0.14  # part gardée des prés, des bois et des maisons du panorama, pris en plein soleil : le soir, ils ne reçoivent plus que le ciel, et un pré est douze fois plus sombre que lui
TERRE_NEIGE = 0.13  # la même part quand tout est sous la neige : au soleil elle dépassait de loin le ciel ; le soir, elle a la clarté de celle du premier plan
MAISON, SOLS = (10.0, 7.05), (0.0, 2.90, 5.80, 8.72)  # emprise de la maison et sols des étages, en mètres (building.json)
PARTS = dict(plafond=0.35, globe=0.35, bandeau=0.33, liseuse=0.8, ampoule=1.0, dehors=1.0, rdc=0.0)  # part gardée par chaque famille ; essayé au salon, au repas, au séjour du 1er et en chambre 2 des combles
RETENUE = dict(toile=0.45, opale=0.40)  # part gardée par une matière allumée, pour l'œil et les miroirs seulement : l'appareil, bien plus ouvert que de jour, n'en ferait qu'un aplat blanc


def famille(genre: str, p: tuple, taille: float) -> str:
    """famille d'une lampe, d'après son genre (area, spot, point), sa place dans la maison et sa taille (rayon, ou plus grand côté)"""
    x, y, z = p
    sol = max((s for s in SOLS if s <= z), default=0.0)
    if genre == "spot" and not (0 < x < MAISON[0] and 0 < y < MAISON[1]):
        return "dehors"  # applique de façade, d'entrée ou d'escalier
    if sol == 0:
        return "rdc"  # réglettes de l'atelier, du garage et du local à vélos, lampe de la fraiseuse
    if genre == "area":
        return "bandeau"  # sous les meubles de cuisine, au-dessus des miroirs, dans la corniche et la tête de lit
    if genre == "spot":
        return "plafond" if z - sol > 2.3 else "liseuse"
    return "globe" if taille > 0.05 else "ampoule"


def part(genre: str, p: tuple, taille: float) -> float:
    """part de sa puissance de jour qu'une lampe garde le soir"""
    return PARTS[famille(genre, p, taille)]
