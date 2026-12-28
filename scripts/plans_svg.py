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
           "n2-bibliotheque": "Écran", "n2-fauteuil-lecture": "Fauteuil", "n2-table-repas--plateau": "Table pour 7", "n2-vestiaire": "Vestiaire", "n2-banc-entree": "Banc", "n2-distribution": "Technique", "n2-cellier-etageres": "Linge",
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
                                    "Lave-linge" if u.get("lave_linge") else f"{u['velos']} vélos" if u.get("velos") else f"{u['skis']} skis, {u.get('snowboards', 0)} surfs" if u.get("skis") else "Banc" if u.get("places_banc") else MACHINES.get(i) or MEUBLES.get(i, ""))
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


if __name__ == "__main__":
    os.makedirs(R + "docs/plans", exist_ok=True)
    for n in EMPRISES:
        open(R + f"docs/plans/plan-{n}.svg", "w", encoding="utf-8", newline="\n").write(plan(n))
    print(len(EMPRISES), "plans")
