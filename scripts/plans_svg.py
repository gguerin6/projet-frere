"""Plans cotés par niveau (SVG) depuis core/generated : python3 scripts/plans_svg.py -> docs/plans/*.svg"""
import math
import re

from commun import R, lire, os

K, M = 100, 1.0  # pixels par mètre, marge autour du plan
EMPRISES = {"rdc": (0.0, -3.95, 15.3, 7.05), "n1": (0, 0, 10, 9.45), "n2": (0, 0, 10, 7.05), "combles": (0, 0, 10, 7.05)}
TEINTES = {"sanitaire": "#e3eef0", "technique": "#ece7ee", "exterieur": "#eef0e4", "autre": "#f6f1e7"}
SIGLES = {"lave-vaisselle": "LV", "micro-ondes": "MO", "colonne-froid": "Réfr.", "douche": "Douche", "baignoire": "Baignoire"}
MACHINES = {"rdc-fraiseuse": "Fraiseuse Z1C", "rdc-etabli": "Établi", "rdc-perceuse": "Perceuse", "rdc-touret": "Touret", "rdc-visserie": "Visserie", "rdc-bac-laver": "Bac à laver", "rdc-borne-recharge": "Borne", "rdc-etagere-metal-1": "Rayonnage", "rdc-pneus": "Pneus", "rdc-luges": "Luges", "rdc-fraise-neige": "Fraise à neige", "rdc-seche-chaussures": "Séchoir", "rdc-entretien-velos": "Établi des vélos", "rdc-tour-bois": "Tour à bois", "rdc-etabli-bois": "Établi du bois"}
DECALE = {"n1-sejour-cuisine": (5.75, 3.12), "n1-chambre1": (2.35, 3.12), "n1-chambre2": (5.45, 5.18), "n1-salle-eau": (1.72, 4.88), "n1-wc": (3.90, 5.62), "n1-degagement": (3.90, 4.42), "n2-sejour-cuisine": (6.35, 2.02), "n2-entree": (8.10, 5.10), "n2-salle-bain": (4.52, 4.92), "n2-wc": (6.30, 5.50), "combles-chambre1": (3.2, 1.75), "combles-chambre2": (7.85, 1.95),
          "combles-chambre3": (6.56, 5.42), "combles-salle-eau": (3.66, 5.66), "combles-palier": (5.0, 4.42), "combles-bagagerie": (1.55, 4.9), "rdc-garage": (12.4, 5.05), "rdc-atelier-bricolage": (4.6, 2.35), "rdc-technique": (2.6, 4.75), "rdc-abri-velos": (3.0, -2.2)}  # centre du titre, hors des meubles
MEUBLES = {"n1-meuble-tv": "Écran", "n1-fauteuil": "Fauteuil", "n1-table-repas--plateau": "Table pour 6", "n1-vestiaire": "Vestiaire", "n1-banc-entree": "Banc", "n1-ch1-penderie": "Placard", "n1-ch2-casiers": "Placard", "n1-salle-eau-etageres": "Linge",
           "n2-bibliotheque": "Écran", "n2-fauteuil-lecture": "Fauteuil", "n2-table-repas--plateau": "Table pour 6 + 1", "n2-vestiaire": "Vestiaire", "n2-banc-entree": "Banc", "n2-distribution": "Tableau", "n2-cellier-etageres": "Linge",
           "combles-ch2-coffre": "Commode", "combles-ch3-coffre": "Coffre", "combles-ch3-penderie": "Penderie", "combles-placards-palier": "Linge", "combles-vmc": "Ventilation"}
LIBRES = {"n1": [(2.55, 5.0, "y"), (6.45, 5.25, "y")], "n2": [(3.68, 4.6, "y"), (1.7, 5.0, "y"), (4.93, 2.6, "y")], "combles": [(3.4, 5.06, "x"), (6.4, 6.2, "x")]}  # passages mesurés entre deux obstacles : point de départ et sens
fr = lambda v, n=2: f"{v:.{n}f}".replace(".", ",")


def genre(p: dict) -> str:
    if any(k in p["id"] for k in ("salle-", "wc")):
        return "sanitaire"
    if p["niveau"] == "rdc":
        return "exterieur" if "velos" in p["id"] else "technique"
    return "autre"


def plan(n: str) -> str:
    B = lire("core/data/building.json")
    E, (ex0, ey0, ex1, ey1) = B["enveloppe"], EMPRISES[n]
    W, D, ep = E["largeur"], E["profondeur"], E["epaisseur_murs"]
    nav = lire("core/generated/navigation.json")
    pieces = [p for p in lire("core/generated/pieces.json")["pieces"] if p["niveau"] == n]
    niveau = next(x for x in lire("core/generated/niveaux.json")["niveaux"] if x["id"] == n)
    objets = [q for q in lire("core/generated/objets.json")["objets"] if q["niveau"] == n]
    notes: list[tuple] = []
    X = lambda x: round((x - ex0 + M) * K, 1)
    Y = lambda y: round((ey1 - y + M) * K, 1)
    o: list[str] = []

    def rect(b, fond, trait="none", w=1.0, e="") -> None:
        o.append(f'<rect x="{X(b[0])}" y="{Y(b[3])}" width="{(b[2] - b[0]) * K:.1f}" height="{(b[3] - b[1]) * K:.1f}" fill="{fond}" stroke="{trait}" stroke-width="{w}"{e}/>')

    def texte(x, y, s, z=15.0, a="middle", c="#20302b", ro=0, g=400) -> None:
        o.append(f'<text x="{X(x)}" y="{Y(y)}" font-size="{z}" text-anchor="{a}" fill="{c}" font-weight="{g}"' + (f' transform="rotate({ro} {X(x)} {Y(y)})"' if ro else "") + f">{s}</text>")

    def cote(x0, y0, x1, y1, s) -> None:
        v = x0 == x1
        o.append(f'<path d="M{X(x0)} {Y(y0)}L{X(x1)} {Y(y1)}" stroke="#a8552a" stroke-width="1.2" marker-start="url(#f)" marker-end="url(#f)"/>')
        texte((x0 + x1) / 2 - (0.08 if v else 0), (y0 + y1) / 2 + (0 if v else 0.08), s, 14, c="#a8552a", ro=-90 if v else 0)

    rect((0, 0, W, D), "#fff")
    for p in pieces:
        for q in p["rectangles"]:
            rect(q, TEINTES[genre(p)])
    if n == "n1":  # derrière la maison : la pompe à chaleur, dans son abri
        pc = B["abords"]["pompe_a_chaleur"]
        rect(pc["rect"], TEINTES["exterieur"], "#8d8371", 1.0)
        rect(pc["unite"], "#5b6660", "#33473e", 0.9, ' rx="3"')
        notes += [((pc["rect"][0] + pc["rect"][2]) / 2, pc["unite"][3] + 0.45, "Pompe à chaleur", 13.0, False)]
    if n in ("n2", "combles"):
        e = lire("core/generated/escaliers.json")["escaliers"][0]
        for m in e["marches"]:
            if n == "n2" or m["x1"] <= e["tremie"][2] + 0.02:
                rect((m["x0"], m["y0"], m["x1"], m["y1"]), "none", "#9a8f80", 0.8)
        ym = (e["marches"][0]["y0"] + e["marches"][0]["y1"]) / 2  # l'escalier monte vers l'ouest
        o.append(f'<path d="M{X(e["depart"][0] if n == "n2" else e["tremie"][2])} {Y(ym)}H{X(e["arrivee"][0])}m12 -7l-12 7l12 7" fill="none" stroke="#9a8f80" stroke-width="1.6"/>')
    zs = niveau["z_sol"]
    usages = {q["id"]: q.get("usage") or {} for q in objets}
    parois = [q["boite"] for q in nav["obstacles"] if q["niveau"] == n and q["classe"] in ("mur-exterieur", "cloison")]
    obstacles = sorted((q for q in nav["obstacles"] if q["niveau"] == n), key=lambda q: q["classe"] in ("mur-exterieur", "cloison"))
    for q in obstacles:
        b = q["boite"]
        if q["classe"] in ("mur-exterieur", "cloison"):
            rect(b, "#33473e")
        elif b[4] < zs + 1.6 and "escalier" not in q["objet"] and "wc" not in q["objet"]:
            rect(b, "#e4d8c3", "#a99c85", 0.8, ' rx="3"')
    if n == "rdc":  # parois en plaques de l'appentis, de part et d'autre de sa porte
        (ax0, ay0, ax1, ay1), (p0, p1), e = B["appentis"]["rect"], B["appentis"]["porte_est"], 0.06
        for b in ((ax0, ay0, ax0 + e, ay1), (ax0, ay0, ax1, ay0 + e), (ax1 - e, ay0, ax1, p0), (ax1 - e, p1, ax1, ay1)):
            rect(b, "#6f7f75")
    for q in sorted(objets, key=lambda q: -(q["boite"][3] - q["boite"][0]) * (q["boite"][4] - q["boite"][1])):
        b, i, u = q["boite"], q["id"], q.get("usage") or {}
        b = (b[0], b[1], b[3], b[4])
        partie = i.split("--")[-1]
        if re.fullmatch(r"chaise-\d+|tabouret|plateau|douche|baignoire|meuble-vasque|lave-mains|evier|plaque", partie) or "pouf" in i or "salle-eau-vasque" in i:
            rect(b, "#cfe3ea" if partie in ("douche", "baignoire", "evier") else "#5b6660" if partie == "plaque" else "#fbf8f1", "#8d8371", 0.8, ' rx="3"')
        if partie == "baignoire":  # la cuve, à l'intérieur du bord
            rect((b[0] + 0.09, b[1] + 0.08, b[2] - 0.09, b[3] - 0.08), "#f7fbfc", "#8d8371", 0.8, ' rx="20"')
        if partie == "douche":
            o.append(f'<path d="M{X(b[0])} {Y(b[1])}L{X(b[2])} {Y(b[3])}M{X(b[0])} {Y(b[3])}L{X(b[2])} {Y(b[1])}" stroke="#a9c8d2" stroke-width=".9"/>')
        if partie == "meuble-vasque" or i.endswith("salle-eau-vasque"):
            k, large = usages.get(q["parent"], {}).get("vasque") or u.get("vasque") or 1, b[2] - b[0] > b[3] - b[1]
            for j in range(k):
                c = (b[0] + (b[2] - b[0]) * (j + 0.5) / k, (b[1] + b[3]) / 2) if large else ((b[0] + b[2]) / 2, b[1] + (b[3] - b[1]) * (j + 0.5) / k)
                o.append(f'<ellipse cx="{X(c[0])}" cy="{Y(c[1])}" rx="{20 if large else 15}" ry="{15 if large else 20}" fill="#cfe3ea" stroke="#8d8371" stroke-width=".8"/>')
        if u.get("wc"):  # bâti contre le mur, cuvette devant
            mur = lambda x, y: any(m[0] - 0.05 < x < m[2] + 0.05 and m[1] - 0.05 < y < m[3] + 0.05 for m in parois)
            cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2  # la profondeur est le petit côté
            vx, vy = ((1, 0) if mur(b[0], cy) else (-1, 0)) if b[2] - b[0] < b[3] - b[1] else ((0, -1) if mur(cx, b[3]) else (0, 1))
            rect((b[0], b[3] - 0.16, b[2], b[3]) if vy < 0 else (b[0], b[1], b[2], b[1] + 0.16) if vy > 0 else (b[0], b[1], b[0] + 0.16, b[3]) if vx > 0 else (b[2] - 0.16, b[1], b[2], b[3]), "#fbf8f1", "#8d8371", 0.8)
            px, py = (cx, cy + vy * (0.16 / 2)) if vy else (cx + vx * (0.16 / 2), cy)
            o.append(f'<ellipse cx="{X(px)}" cy="{Y(py)}" rx="{18 if vy else 24}" ry="{24 if vy else 18}" fill="#fff" stroke="#8d8371" stroke-width="1"/><ellipse cx="{X(px)}" cy="{Y(py)}" rx="{11 if vy else 16}" ry="{16 if vy else 11}" fill="#e3eef0"/>')
        t = SIGLES.get(partie) or ("Lits superposés" if "superposés" in str(u.get("literie")) else f"Lit {u['literie'].split(' ')[0]}" if u.get("permanent") else "Convertible 2 pl." if u.get("couchages") else "Voiture" if u.get("voitures") or u.get("voitures_cour") else
                                    "Lave-linge" if u.get("lave_linge") else f"{u['velos']} vélos" if u.get("velos") else f"{u['skis']} paires de skis, {u.get('snowboards', 0)} snowboards" if u.get("skis") else "Banc" if u.get("places_banc") else MACHINES.get(i) or MEUBLES.get(i, ""))
        if t:
            v = b[3] - b[1] > (b[2] - b[0]) * 1.25 and len(t) > 3
            notes.append(((b[0] + b[2]) / 2, -0.65 if u.get("velos") else (b[1] + b[3]) / 2 - (0.03 if not v else 0), t, min(11.0, max(b[2] - b[0], b[3] - b[1]) * K / max(len(t), 3) * 1.7), v))
    if n in B["plan"]["gaine_technique"]:  # par-dessus la douche, dont la boîte englobe la gaine
        rect(B["plan"]["gaine_technique"][n], "#33473e")
    for d in lire("core/generated/interactions.json")["interactions"]:
        if d["niveau"] != n and not (n == "rdc" and d["objet"].startswith("ext-")):
            continue
        b, (px, py, _) = d["boite_fermee"], d["axe_position"]
        rect((b[0], b[1], b[2], b[3]), TEINTES["autre"])
        long_x = b[2] - b[0] > b[3] - b[1]
        L = max(b[2] - b[0], b[3] - b[1]) if not d["liee_a"] else (b[2] - b[0]) * (1 / 3 if d["objet"].endswith("1") and n == "rdc" else 2 / 3 if n == "rdc" else 0.5)
        if d["type"] == "porte-coulissante":
            dx, dy = d["translation_ouverte_m"][:2]
            if d["liee_a"]:  # deux vantaux : chacun sa moitié de la baie
                b, k = list(b), 1 if b[3] - b[1] > b[2] - b[0] else 0
                b[k + (2 if d["objet"].endswith("1") else 0)] = (b[k] + b[k + 2]) / 2
            rect((min(b[0], b[2]) + dx, b[1] + dy, b[2] + dx, b[3] + dy), "#c98f5f")
            continue
        s = 1 if ((b[0] + b[2]) / 2 > px if long_x else (b[1] + b[3]) / 2 > py) else -1
        a0 = (0 if s > 0 else 180) if long_x else (90 if s > 0 else -90)
        a1 = a0 + d["angle_ouvert_deg"]
        f = lambda a: (px + L * math.cos(math.radians(a)), py + L * math.sin(math.radians(a)))
        (x0, y0), (x1, y1) = f(a0), f(a1)
        o.append(f'<path d="M{X(px)} {Y(py)}L{X(x1)} {Y(y1)}" stroke="#b5703c" stroke-width="3"/><path d="M{X(x0)} {Y(y0)}A{L * K:.1f} {L * K:.1f} 0 0 {0 if d["angle_ouvert_deg"] > 0 else 1} {X(x1)} {Y(y1)}" fill="none" stroke="#b5703c" stroke-width=".9" stroke-dasharray="4 3"/>')
    for q in B["ouvertures"].values():
        if q["niveau"] != n or q["mur"] not in ("sud", "nord", "est", "ouest"):
            continue
        a, b, z0, z1 = q["rect"]
        if n == "rdc" and a >= W and q["mur"] == "sud":
            continue
        r = {"sud": (a, 0, b, ep), "nord": (a, D - ep, b, D), "est": (W - ep, a, W, b), "ouest": (0, a, ep, b)}[q["mur"]]
        if n != "rdc":
            rect(r, "#bfe0ea", "#33473e", 1.5)
        s = f"{fr(b - a)} × {fr(z1 - z0)}"
        if n == "rdc":
            continue
        if q["mur"] in ("sud", "nord"):
            texte((a + b) / 2, -0.22 if q["mur"] == "sud" else D + 0.1, s, 12)
        else:
            texte(W + 0.12, (a + b) / 2, s, 12, "start")
    for p in pieces:
        x0, y0, x1, y1 = max(p["rectangles"], key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
        l, h = x1 - x0, y1 - y0
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if p["surface_m2"] < 0.6 or p["id"] == "n2-cage-escalier":
            continue
        debout = p.get("surface_180_m2")
        s = f"{fr(p['surface_m2'], 1)} m²" + (f", {fr(debout, 1)} debout" if debout and p["surface_m2"] - debout > 0.3 else "")
        z = min(17.0, max(9.5, l * K / max(len(p["nom"]), 8) * 1.75))
        halo = lambda y, t, zz, g=400, c="#20302b": o.append(f'<text x="{X(cx)}" y="{Y(y)}" font-size="{zz:.1f}" text-anchor="middle" fill="{c}" font-weight="{g}" stroke="#fffaf0" stroke-width="4" stroke-linejoin="round" paint-order="stroke">{t}</text>')
        if p["id"] in DECALE:
            cx, cy = DECALE[p["id"]]
        nom, *suite = p["nom"].split(", ") if genre(p) == "sanitaire" else [p["nom"]]
        halo(cy + z / 170, nom, z, 700)
        if suite:
            halo(cy - z / 260, "et " + suite[0], z * 0.72)
            cy -= z / 95
        halo(cy - z / 90, s, z * 0.82)
        if l > 1.9 and h > 1.5 and l * h > 0.6 * p["surface_m2"] and genre(p) != "sanitaire":
            halo(cy - z / 42, f"{fr(l)} × {fr(h)} m", z * 0.72, c="#4c5d56")
    gene = [q["boite"][:4] for q in obstacles if q["boite"][4] < zs + 1.2 and q["boite"][5] > zs + 0.2] + [(*q["boite"][:2], *q["boite"][3:5]) for q in objets if q["id"].split("--")[-1] in ("douche", "baignoire", "meuble-vasque") or "salle-eau-vasque" in q["id"] or (q.get("usage") or {}).get("wc")]
    for x, y, axe in LIBRES.get(n, ()):  # largeur libre, mesurée jusqu'au premier obstacle de chaque côté
        k = 0 if axe == "x" else 1
        P = [b for b in gene if (b[1] < y < b[3] if k == 0 else b[0] < x < b[2])]
        a, c = max(b[k + 2] for b in P if b[k + 2] <= (x, y)[k] + 0.01), min(b[k] for b in P if b[k] >= (x, y)[k] - 0.01)
        d = f"M{X(a)} {Y(y)}H{X(c)}" if k == 0 else f"M{X(x)} {Y(a)}V{Y(c)}"
        o.append(f'<path d="{d}" stroke="#2f7d5b" stroke-width="1.3" marker-start="url(#g)" marker-end="url(#g)"/>')
        o.append(f'<text x="{X((a + c) / 2 if k == 0 else x - 0.05)}" y="{Y(y + 0.05 if k == 0 else (a + c) / 2)}" font-size="11.5" text-anchor="middle" fill="#2f7d5b" font-weight="600" stroke="#fffaf0" stroke-width="3" paint-order="stroke"' + ("" if k == 0 else f' transform="rotate(-90 {X(x - 0.05)} {Y((a + c) / 2)})"') + f">{fr(c - a)} m</text>")
    if n == "combles":  # hauteur libre de 1,80 m
        d = (niveau["hauteur_sous_plafond"]["max"] - 1.8) / E["pente_toit"]
        for x in (E["faitage_x"] - d, E["faitage_x"] + d):
            o.append(f'<path d="M{X(x)} {Y(ep)}V{Y(D - ep)}" stroke="#2f7d5b" stroke-width="1.4" stroke-dasharray="7 5"/>')
            texte(x, D - ep / 2 - 0.04, "1,80 m", 12, c="#d5efe2")
    for x, y, t, z, v in notes:
        texte(x + (z / 280 if v else 0), y, t, z, c="#5c5344", ro=-90 if v else 0)
    cote(0, -0.62 if n != "rdc" else ey0 - 0.35, W, -0.62 if n != "rdc" else ey0 - 0.35, f"{fr(W)} m")
    if n == "rdc":
        cote(W, ey0 - 0.35, ex1, ey0 - 0.35, f"{fr(ex1 - W)} m")
    cote(ex0 - 0.6, 0, ex0 - 0.6, D, f"{fr(D)} m")
    texte(ex0, ey1 + 0.62, f"{niveau['nom']} (sol à {fr(niveau['z_sol'])} m)", 21, "start", g=700)
    texte(ex1, ey1 + 0.62, "Nord en haut" + ("" if n == "rdc" else ", ouvertures : largeur × hauteur"), 12, "end", "#4c5d56")
    w, h = (ex1 - ex0 + 2 * M) * K, (ey1 - ey0 + 2 * M) * K
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" font-family="system-ui,sans-serif"><defs><marker id="f" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="7" markerHeight="7">'
        '<path d="M1 9L9 1" stroke="#a8552a" stroke-width="1.6"/></marker><marker id="g" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="6" markerHeight="6"><path d="M1 9L9 1" stroke="#2f7d5b" stroke-width="1.8"/></marker></defs><rect width="100%" height="100%" fill="#faf8f3"/>' + "".join(o) + "</svg>"
    )


def mesures() -> list[tuple]:
    """ce que le propriétaire mesure lui-même : (numéro, point de validations.json, mesure), dans l'ordre de la fiche de relevé et de la coupe"""
    L = [(p, m) for p in lire("core/data/validations.json")["points"] for m in p.get("releve", [])]
    return [(i, p, m) for i, (p, m) in enumerate(L, 1)]


def coupe() -> str:
    """coupe de principe du sud au nord, vue vers l'ouest : par la colonne technique aux étages, par le faîtage dans les combles. Tout vient des fichiers de référence"""
    B, N = lire("core/data/building.json"), lire("core/data/reseaux.json")
    E, V, A, G = B["enveloppe"], B["niveaux"], B["abords"], B["plan"]["gaine_technique"]
    D, ep, pierre = E["profondeur"], E["epaisseur_murs"], 0.45
    no = {m["croquis"]: i for i, _, m in mesures()}
    k, Y0, Z1 = 62, -5.6, 13.75  # pixels par mètre, bord sud, haut du dessin
    X, Z = lambda y: round(60 + (y - Y0) * k, 1), lambda z: round(86 + (Z1 - z) * k, 1)
    NOIR, OCRE = "#20302b", "#b06a00"  # mesuré de l'extérieur ; supposé
    o: list[str] = []
    boite = lambda y0, z0, y1, z1, f, t="none", w=1.0, e="": o.append(f'<rect x="{X(y0)}" y="{Z(z1)}" width="{(y1 - y0) * k:.1f}" height="{(z1 - z0) * k:.1f}" fill="{f}" stroke="{t}" stroke-width="{w}"{e}/>')
    trace = lambda P, c, w=2.0, e="": o.append('<path d="M' + "L".join(f"{X(y)} {Z(z)}" for y, z in P) + f'" fill="none" stroke="{c}" stroke-width="{w}"{e}/>')
    forme = lambda P, f, t="none", w=1.0, e="": o.append('<path d="M' + "L".join(f"{X(y)} {Z(z)}" for y, z in P) + f'Z" fill="{f}" stroke="{t}" stroke-width="{w}"{e}/>')
    texte = lambda y, z, s, t=13.0, a="middle", c=NOIR, g=400, ro=0: o.append(f'<text x="{X(y)}" y="{Z(z)}" font-size="{t}" text-anchor="{a}" fill="{c}" font-weight="{g}"' + (f' transform="rotate({ro} {X(y)} {Z(z)})"' if ro else "") + f">{s}</text>")

    def pastille(y: float, z: float, n: int) -> None:
        """numéro de la mesure dans la fiche de relevé"""
        o.append(f'<circle cx="{X(y)}" cy="{Z(z)}" r="8.5" fill="{OCRE}"/><text x="{X(y)}" y="{Z(z) + 4}" font-size="11" text-anchor="middle" fill="#fff" font-weight="700">{n}</text>')

    def cote(y: float, z0: float, z1: float, s: str, su: bool, c: str = "", dy: float = 0.09, a: str = "start") -> None:
        """hauteur ; su : mesurée de l'extérieur (noir), sinon supposée (ocre)"""
        t = NOIR if su else OCRE
        trace([(y, z0), (y, z1)], t, 1.3, f' marker-start="url(#{"n" if su else "o"})" marker-end="url(#{"n" if su else "o"})"')
        texte(y + dy, (z0 + z1) / 2 - 0.07, s, 13, a, t, 600)
        if c in no:
            pastille(y - 0.2 if a == "start" else y + 0.2, (z0 + z1) / 2, no[c])

    s0, s1, s2, s3 = (V[n]["sol"] for n in ("rdc", "n1", "n2", "combles"))
    fz, fe, dt = E["faitage_z_interieur"], B["enveloppe_info"]["faitage_exterieur_z"]["valeur"], B["enveloppe_info"]["debord_toit"]["valeur"]
    creux, plate = A["cour_nord_ouest"]["z"], A["plateforme_nord"]["z"]
    pieces = lire("core/generated/pieces.json")["pieces"]
    # terrain
    sol = [(Y0, A["cour"]["z"][1]), (0, A["cour"]["z"][0]), (0, 0), (D, 0), (D, creux), (A["cour_nord_ouest"]["rect"][3], creux), (A["route_du_camp"]["y_bord"], A["route_du_camp"]["z"][0]), (13.2, A["route_du_camp"]["z"][0]), (13.2, -1.25), (Y0, -1.25)]
    forme(sol, "url(#terre)", "#a98c5f", 1.4)
    texte(12.45, A["route_du_camp"]["z"][0] + 0.12, "Route du Camp", 12.5, "middle", "#7b6238", 600)
    texte(-4.7, -0.86, "Cour", 12.5, "middle", "#7b6238", 600)
    # murs : pierre, puis isolant ; le mur nord touche la terre
    for z0, z1, isole in ((0, V["rdc"]["plafond"], False), (V["rdc"]["plafond"], fz + 0.06, True)):
        e = ep if isole else pierre
        for a, b, i0, i1 in ((0, pierre, pierre, ep), (D - pierre, D, D - ep, D - pierre)):
            boite(a, z0, b, z1, "#a7a59c")
            if isole:
                boite(i0, z0, i1, z1, "url(#isolant)")
        trace([(e, z0), (e, z1)], "#33473e", 1.2), trace([(D - e, z0), (D - e, z1)], "#33473e", 1.2)
    trace([(0, 0), (0, fz)], "#33473e", 1.6), trace([(D, 0), (D, fz)], "#33473e", 1.6)
    trace([(D, 0), (D, creux)], "#b3261e", 5), trace([(D, creux), (D, plate)], "#b3261e", 3.4, ' stroke-dasharray="7 5"')
    for i in ("n1-porte-fenetre-1", "n2-fenetre-sud-1"):
        r = B["ouvertures"][i]["rect"]
        boite(-0.02, r[2], ep + 0.02, r[3], "#fffaf0"), boite(0.20, r[2], 0.26, r[3], "#bfe0ea", "#33473e", 0.8)
    r = B["ouvertures"]["n1-fenetre-nord"]["rect"]
    boite(D - ep, r[2], D, r[3], "#fdf6e6", OCRE, 1.3, ' stroke-dasharray="4 3"')
    # dalles : brut et sol chauffant ; faux plafonds ; cloisons ; pièces
    boite(0, -0.15, D, 0, "#8f9490", "#33473e", 0.8)
    for n, s, sec in (("n1", s1, False), ("n2", s2, False), ("combles", s3, True)):
        bas = V[{"n1": "rdc", "n2": "n1", "combles": "n2"}[n]]["plafond"]
        boite(0, bas, D, s - 0.10, "#8f9490", "#33473e", 0.8)
        boite(ep, s - 0.10, D - ep, s, "#efd3bd" if sec else "#e2a27c")
        for i in range(int((D - 2 * ep) / 0.2)):
            if not G["n1"][1] - 0.1 < ep + 0.1 + i * 0.2 < G["n1"][3] + 0.1 or n == "combles":
                o.append(f'<circle cx="{X(ep + 0.1 + i * 0.2)}" cy="{Z(s - 0.055)}" r="1.9" fill="#b3261e"/>')
    boite(pierre, B["atelier"]["plafond"], 3.95, V["rdc"]["plafond"], "url(#isolant)", OCRE, 0.8)
    noms = {"rdc-technique": "Local technique", "n1-salle-eau": "Salle de bains", "n2-salle-bain": "Salle de bains", "n2-sejour-cuisine": "Grande pièce", "rdc-atelier-bricolage": "Atelier", "combles-chambre1": "Chambre"}
    for n, s, h in (("rdc", 0, V["rdc"]["plafond"]), ("n1", s1, V["n1"]["plafond"]), ("n2", s2, V["n2"]["plafond"]), ("combles", s3, fz)):
        x = 4.9 if n == "combles" else 2.95
        T: dict = {}
        for p in pieces:
            for q in p["rectangles"]:
                if p["niveau"] == n and q[0] <= x <= q[2] and q[1] > 0:
                    a = T.setdefault(p["id"], [q[1], q[3], noms.get(p["id"], p["nom"])])
                    a[0], a[1] = min(a[0], q[1]), max(a[1], q[3])
        L = sorted(T.values())
        for a, b in zip(L, L[1:]):
            boite(a[1], s, a[1] + 0.09 if b[0] - a[1] > 0.3 else max(b[0], a[1] + 0.09), h, "#33473e")
        for a, b, nom in L:
            b = min(b, G["combles" if n == "combles" else "n1"][1])
            texte((a + b) / 2, s + (1.45 if nom == "Atelier" else 2.03), nom, min(15.0, (b - a) * k / max(len(nom), 5) * 1.7), "middle", NOIR, 700)
    q = B["plan"]["escalier"]["tremie"]  # la trémie : un trou dans la dalle, l'escalier derrière
    boite(q[1], V["n2"]["plafond"], q[3], s3, "#fffaf0", "#33473e", 1.0)
    texte((q[1] + q[3]) / 2, s3 + 0.62, "trémie", 11.5, "middle", OCRE, 600), pastille((q[1] + q[3]) / 2, s3 + 0.32, no["tremie"])
    # colonne technique, puis gaine des combles et souche
    g0, g1 = G["n1"][1], G["n1"][3]
    boite(g0, 0, g1 + 0.10, V["n2"]["plafond"], "#fffdf8", "#33473e", 1.6)
    c0, c1 = G["combles"][1], G["combles"][3]
    boite(c0, s3, c1, fz, "#fffdf8", "#33473e", 1.4)
    C = {q: v[0] for q, v in N["couleurs"].items()}
    b0, b1, z0, bas = 6.14, 6.70, fe - 0.12, 2.5  # souche nord : corps relevé dans le modèle, ouvertures de 11,94 à 12,01 m ; bas : la machine du logement 1, au local technique
    for y, q, a, b, w in ((g0 + 0.10, "froide", 1.2, s2 + 0.6, 2.4), (g0 + 0.19, "chaude", 1.2, s2 + 0.6, 2.4), (g0 + 0.28, "depart", 1.2, s3 - 0.4, 2.4), (6.07, "evacuation", -0.12, s3 + 0.35, 5.2)):
        trace([(y, a), (y, b)], C[q], w)
    conduits = (("evacuation", [(6.07, s3 + 0.35), (6.17, s3 + 0.45)], 6.17, 6.28, 3.2, ' stroke-dasharray="8 4"'), ("ventilation", [(6.24, bas), (6.24, s3 + 0.2), (6.29, s3 + 0.3)], 6.29, 6.42, 3.0, ""), ("ventilation", [(6.41, s3 + 0.62)], 6.41, 6.56, 3.0, ""))  # évent, rejet du logement 1, rejet du logement 2
    for q, P, y, _, w, e in conduits:
        trace([*P, (y, fz)], C[q], w, e)
    o.append(f'<path d="M{X(D + 0.75)} {Z(7.90)}H{X(6.40)}V{Z(bas)}" stroke="{C["ventilation"]}" stroke-width="3" fill="none" marker-end="url(#v)"/><path d="M{X(D + 0.75)} {Z(9.36)}H{X(6.5)}" stroke="{C["ventilation"]}" stroke-width="3" fill="none" marker-end="url(#v)"/>')
    texte(D + 0.85, 7.86, "air neuf du logement 1", 12, "start", C["ventilation"], 600), texte(D + 0.85, 9.32, "air neuf du logement 2", 12, "start", C["ventilation"], 600)
    # évacuations : sous la dalle, et l'évier du 1er sous le plafond de l'atelier
    trace([(6.07, -0.12), (1.35, -0.18), (-0.6, -0.24), (-1.5, -0.26)], C["evacuation"], 5.2)
    texte(1.9, -0.55, "vers l’égout, place inconnue : tranchée de 10 m, 1 à 2 cm de pente par mètre", 12, "middle", C["evacuation"], 600)
    if "arrivees" in no:
        pastille(-1.75, -0.27, no["arrivees"])
    q = next(p for t, p in N["lignes"]["rdc"] if t == "evacuation" and p[0][:2] == [9.39, 6.44])
    trace([(y, z) for _, y, z in q[1:3]], C["evacuation"], 3.2, ' stroke-dasharray="9 5"')
    texte(1.0, 2.23, f"évier du 1er : {fr(100 * (q[1][2] - q[2][2]) / (q[1][1] - q[2][1]), 1)} cm par mètre", 11.5, "start", C["evacuation"])
    # toit, neige, souche
    boite(-dt + 0.05, fz, D + dt - 0.1, fe, "url(#isolant)", "#33473e", 1.4)
    for h, t in ((0.45, ""), (1.20, ' stroke-dasharray="7 5"')):
        P = [(-dt + 0.05, fe), (-dt + 0.05, fe + h - 0.1), (-dt + 0.25, fe + h), (D + dt - 0.3, fe + h), (D + dt - 0.1, fe + h - 0.1), (D + dt - 0.1, fe)]
        forme(P, "#e8f1f6", "#7f9fb3", 1.3) if not t else trace(P, "#7f9fb3", 1.5, t)
    boite(b0, z0, b1, 11.94, "#c9c3b4", "#33473e", 1.2), boite(b0 - 0.06, 12.01, b1 + 0.06, 12.09, "#8f9490", "#33473e", 1)
    boite(b0 - 0.05, 12.12, b1 + 0.05, fe + 1.6, "none", OCRE, 1.4, ' stroke-dasharray="5 4"')
    for q, _, y, y1, w, e in conduits:
        trace([(y, fz), (y1, z0), (y1, 12.0)], C[q], w, e)
    texte(5.9, 13.05, "souche, à rehausser", 12.5, "end", OCRE, 600), pastille(6.42, 13.1, no["souche"])
    texte(-0.65, fe + 0.13, "neige ordinaire, 45 cm", 12, "start", "#55788e"), texte(-0.65, fe + 0.96, "neige de calcul, 1,20 m", 12, "start", "#55788e")
    # dehors : appentis, balcon, pompe à chaleur
    q = B["appentis"]
    forme([(q["rect"][1], q["z_sol"]), (q["rect"][1], q["z_toit"][0]), (0, q["z_toit"][1]), (0, q["z_sol"])], "#f3efe4", "#8d8371", 1.2)
    texte(-1.95, 1.35, "Vélos et skis", 13, "middle", NOIR, 700), texte(-1.95, 1.08, "appentis existant", 11.5, "middle", "#5c5344")
    boite(-1.05, s1 - 0.16, 0, s1 - 0.02, "#c9a77c", "#33473e", 0.9), trace([(-1.02, s1 - 0.02), (-1.02, s1 + 0.95), (-0.95, s1 + 0.95)], "#6b4d31", 2.4)
    cote(-1.35, s1 - 0.02, s1 + 0.95, "0,97 m", False, "garde-corps", -0.09, "end")
    q = A["pompe_a_chaleur"]
    (y0, y1), z0 = (q["rect"][1], q["rect"][3]), q["z_sol"]
    forme([(y0 + 0.02, z0), (y0 + 0.02, q["z_toit"][0]), (y1, q["z_toit"][1]), (y1, z0)], "#f6f1e7", "#8d8371", 1.2)
    boite(q["unite"][1], z0 + q["chassis_m"], q["unite"][3], z0 + q["chassis_m"] + 1.02, "#4a5552")
    trace([(q["unite"][1] + 0.08, z0), (q["unite"][1] + 0.08, z0 + q["chassis_m"])], "#6f7f75", 2), trace([(q["unite"][3] - 0.08, z0), (q["unite"][3] - 0.08, z0 + q["chassis_m"])], "#6f7f75", 2)
    texte(8.62, 5.02, "Pompe à chaleur,", 12, "middle", NOIR, 700), texte(8.62, 4.76, "plus à l’ouest", 11.5, "middle", "#5c5344")
    trace([(D, plate), (D + 4.55, plate)], "#a98c5f", 1.4, ' stroke-dasharray="7 5"')
    texte(11.45, plate + 0.34, "plateforme de l’entrée", 12, "end", "#7b6238"), texte(11.45, plate + 0.11, "du 2e, plus à l’est", 12, "end", "#7b6238")
    # hauteurs
    cote(0.75, 0, B["atelier"]["plafond"], fr(B["atelier"]["plafond"]), False)
    cote(1.0, s1 - 0.10, V["n1"]["plafond"], fr(V["n1"]["plafond"] - s1 + 0.10), False, "plafond"), cote(1.0, s2, V["n2"]["plafond"], fr(V["n2"]["plafond"] - s2), False), cote(1.0, s3, fz, fr(fz - s3), False, "faitage")
    cote(3.32, s2, s3, fr(s3 - s2), False, "etage")
    cote(D + 0.32, s1, creux, f"{fr(creux - s1)} m de terre", True, "", 0.12), cote(D + 0.32, creux, r[2], f"{fr(r[2] - creux)}", False, "", 0.62)
    pastille(D + 1.62, (creux + r[2]) / 2, no["terre"]), pastille(D - 0.27, (r[2] + r[3]) / 2, no["fenetre"])
    trace([(D + 0.12, s1), (D + 0.5, s1)], NOIR, 0.8)
    # niveaux, à gauche ; altitudes prises depuis le sol de la cour
    for z, nom, su in ((0, "Rez-de-chaussée", True), (s1, "1er étage", True), (s2, "2e étage", True), (s3, "Combles", False), (fe, "Faîtage", True)):
        c = NOIR if su else OCRE
        trace([(Y0 + 0.1, z), (-0.1 if z != s1 else -1.6, z)], c, 0.7, ' stroke-dasharray="2 4"')
        texte(Y0 + 0.1, z + 0.09, f"{nom}  {fr(z)} m", 13.5, "start", c, 700)
    # détail des dalles
    y, z = -3.1, s2 - 0.62
    texte(y, z, "15 cm de dalle", 12.5, "start", OCRE, 600), texte(y, z - 0.24, "+ 10 cm de sol chauffant", 12.5, "start", OCRE, 600)
    trace([(-0.95, z + 0.0), (0.2, s2 - 0.05)], OCRE, 1.0), pastille(y - 0.2, z + 0.07, no["dalle"]), pastille(y - 0.2, z - 0.24, no["seuil"])
    # largeurs, en bas
    for a, b, s, su in ((0, D, f"{fr(D)} m", True),):
        trace([(a, -0.92), (b, -0.92)], NOIR, 1.3, ' marker-start="url(#n)" marker-end="url(#n)"'), texte((a + b) / 2 + 1.6, -0.86, s, 13, "middle", NOIR, 600)
    trace([(D - 0.25, 10.75), (D + 0.62, 10.98)], OCRE, 1.0), texte(D + 0.7, 10.95, "45 cm de pierre, 10 cm d’isolant", 12.5, "start", OCRE, 600), pastille(D + 4.25, 11.02, no["mur"])
    texte(D + 0.24, 1.35, "mur contre la terre", 12.5, "start", "#b3261e", 700), texte(D + 0.24, 1.10, "humidité à vérifier avant de doubler", 12, "start", "#b3261e")
    # échelle humaine
    for y, s in ((2.9, 0), (2.35, s1), (2.3, s2), (4.42, s3)):
        o.append(f'<g fill="#cbbfa8"><circle cx="{X(y)}" cy="{Z(s + 1.62)}" r="{0.115 * k:.1f}"/><path d="M{X(y - 0.2)} {Z(s + 0.75)}Q{X(y - 0.23)} {Z(s + 1.46)} {X(y)} {Z(s + 1.47)}Q{X(y + 0.23)} {Z(s + 1.46)} {X(y + 0.2)} {Z(s + 0.75)}L{X(y + 0.13)} {Z(s + 0.78)}L{X(y + 0.12)} {Z(s)}H{X(y + 0.02)}V{Z(s + 0.7)}H{X(y - 0.02)}V{Z(s)}H{X(y - 0.12)}L{X(y - 0.13)} {Z(s + 0.78)}Z"/></g>')
    w, h = X(13.2) + 40, Z(-1.25) + 104
    titre = f'<text x="60" y="40" font-size="23" font-weight="700" fill="{NOIR}">Coupe de la maison, du sud au nord</text><text x="60" y="62" font-size="13.5" fill="#4c5d56">Vue vers l’ouest : par la colonne technique aux étages, sous le faîtage dans les combles. Dessin de principe, tiré du modèle.</text>'
    L, x, y = [], 60.0, Z(-1.25) + 34
    for f, t in ((f'<path d="M0 -4h22" stroke="{NOIR}" stroke-width="1.6" marker-start="url(#n)" marker-end="url(#n)"/>', "mesuré de l’extérieur, à 10 à 30 cm près"), (f'<path d="M0 -4h22" stroke="{OCRE}" stroke-width="1.6" marker-start="url(#o)" marker-end="url(#o)"/>', "supposé, à mesurer"),
                 (f'<circle cx="11" cy="-4" r="8.5" fill="{OCRE}"/><text x="11" y="0" font-size="11" text-anchor="middle" fill="#fff" font-weight="700">1</text>', "numéro dans la fiche de relevé"), ('<rect y="-11" width="22" height="13" fill="#e2a27c"/>', "sol chauffant"), ('<rect y="-11" width="22" height="13" fill="url(#isolant)" stroke="#c9b27e" stroke-width=".8"/>', "isolant"),
                 (f'<path d="M0 -4h22" stroke="{C["evacuation"]}" stroke-width="5"/>', "eaux usées"), (f'<path d="M0 -4h22" stroke="{C["evacuation"]}" stroke-width="3" stroke-dasharray="8 4"/>', "leur évent"), (f'<path d="M0 -4h22" stroke="{C["ventilation"]}" stroke-width="3"/>', "air"),
                 (f'<path d="M0 -8h22" stroke="{C["froide"]}" stroke-width="2.4"/><path d="M0 -2h22" stroke="{C["chaude"]}" stroke-width="2.4"/>', "eau froide et chaude"), (f'<path d="M0 -4h22" stroke="{C["depart"]}" stroke-width="2.4"/>', "chauffage")):
        l = 32 + len(t) * 6.9 + 22
        if x + l > w - 30:
            x, y = 60.0, y + 27
        L.append(f'<g transform="translate({x:.0f} {y:.0f})">{f}<text x="30" y="0" font-size="13" fill="{NOIR}">{t}</text></g>')
        x += l
    fleche = lambda i, c: f'<marker id="{i}" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="7" markerHeight="7"><path d="M1 9L9 1" stroke="{c}" stroke-width="1.8"/></marker>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" font-family="system-ui,sans-serif"><defs>{fleche("n", NOIR)}{fleche("o", OCRE)}<marker id="v" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="4.5" markerHeight="4.5" orient="auto"><path d="M0 0L10 5L0 10z" fill="{C["ventilation"]}"/></marker>'
            '<pattern id="terre" width="14" height="14" patternUnits="userSpaceOnUse"><rect width="14" height="14" fill="#e9dcc0"/><path d="M-2 16L16 -2M-9 9L9 -9M5 23L23 5" stroke="#d3bd92" stroke-width="1.2"/></pattern><pattern id="isolant" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="#f7e7b4"/><path d="M0 8L4 0L8 8" fill="none" stroke="#d9bf72" stroke-width="1"/></pattern></defs>'
            f'<rect width="100%" height="100%" fill="#fffaf0"/>{titre}{"".join(o)}{"".join(L)}</svg>')


if __name__ == "__main__":
    os.makedirs(R + "docs/plans", exist_ok=True)
    for n in EMPRISES:
        open(R + f"docs/plans/plan-{n}.svg", "w", encoding="utf-8", newline="\n").write(plan(n))
    open(R + "docs/plans/coupe.svg", "w", encoding="utf-8", newline="\n").write(coupe())
    print(len(EMPRISES), "plans et une coupe")
