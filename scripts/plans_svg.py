"""Plans cotés par niveau (SVG) depuis core/generated : python3 scripts/plans_svg.py -> docs/plans/*.svg"""
import math
import re

from commun import R, lire, os

K, M = 100, 1.0  # pixels par mètre, marge autour du plan
EMPRISES = {"rdc": (0.0, -3.95, 15.3, 7.05), "n1": (0, 0, 10, 9.45), "n2": (0, 0, 10, 7.05), "combles": (0, 0, 10, 7.05)}
TEINTES = {"sanitaire": "#e3eef0", "technique": "#ece7ee", "exterieur": "#eef0e4", "autre": "#f6f1e7"}
SIGLES = {"lave-vaisselle": "LV", "micro-ondes": "MO", "colonne-froid": "Réfr."}
MACHINES = {"rdc-fraiseuse": "Fraiseuse Z1C", "rdc-etabli": "Établi", "rdc-perceuse": "Perceuse", "rdc-touret": "Touret", "rdc-visserie": "Visserie", "rdc-bac-laver": "Bac à laver", "rdc-borne-recharge": "Borne", "rdc-entretien-velos": "Établi des vélos"}
DECALE = {"n1-sejour-cuisine": (6.45, 2.95), "n1-chambre1": (2.4, 3.05), "n1-chambre2": (5.45, 4.75), "n2-salon": (2.35, 3.62), "n2-sejour-cuisine": (7.45, 2.05), "n2-entree": (7.3, 5.45), "combles-chambre1": (3.85, 1.95), "combles-chambre2": (7.85, 1.95),
          "combles-chambre3": (6.25, 5.37), "combles-palier": (5.0, 4.42), "combles-bagagerie": (1.55, 4.9), "rdc-garage": (7.9, 1.25), "rdc-garages-terrasse": (11.2, 4.80), "rdc-atelier-bricolage": (13.52, 2.62), "rdc-local-evolutif": (3.0, 3.12), "rdc-technique": (2.6, 4.75), "rdc-abri-velos": (2.2, -1.9)}  # centre du titre, hors des meubles
fr = lambda v, n=2: f"{v:.{n}f}".replace(".", ",")


def genre(p: dict) -> str:
    if any(k in p["id"] for k in ("salle-", "wc", "suite")):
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
    if n == "n1":  # derrière la maison : le bûcher existant et la pompe à chaleur
        b, pc = B["abords"]["bucher"]["rect"], B["abords"]["bucher"]["pompe_a_chaleur"]
        rect(b, TEINTES["exterieur"], "#8d8371", 1.0, ' stroke-dasharray="6 4"')
        rect(pc["rect"], "none", "#8d8371", 1.0)
        rect(pc["unite"], "#5b6660", "#33473e", 0.9, ' rx="3"')
        notes += [((pc["rect"][0] + pc["rect"][2]) / 2, pc["unite"][3] + 0.45, "Pompe à chaleur", 13.0, False), ((pc["rect"][2] + b[2]) / 2, b[3] - 0.75, "Bûcher existant", 13.0, False)]
    if n in ("n2", "combles"):
        e = lire("core/generated/escaliers.json")["escaliers"][0]
        for m in e["marches"]:
            if n == "n2" or m["x1"] <= e["tremie"][2] + 0.02:
                rect((m["x0"], m["y0"], m["x1"], m["y1"]), "none", "#9a8f80", 0.8)
        ym = (e["marches"][0]["y0"] + e["marches"][0]["y1"]) / 2  # l'escalier monte vers l'ouest
        o.append(f'<path d="M{X(e["depart"][0] if n == "n2" else e["tremie"][2])} {Y(ym)}H{X(e["arrivee"][0])}m12 -7l-12 7l12 7" fill="none" stroke="#9a8f80" stroke-width="1.6"/>')
    zs = niveau["z_sol"]
    obstacles = sorted((q for q in nav["obstacles"] if q["niveau"] == n), key=lambda q: q["classe"] in ("mur-exterieur", "cloison"))
    for q in obstacles:
        b = q["boite"]
        if q["classe"] in ("mur-exterieur", "cloison"):
            rect(b, "#33473e")
        elif b[4] < zs + 1.6 and "escalier" not in q["objet"]:
            rect(b, "#e4d8c3", "#a99c85", 0.8, ' rx="3"')
    for q in sorted(objets, key=lambda q: -(q["boite"][3] - q["boite"][0]) * (q["boite"][4] - q["boite"][1])):
        b, i, u = q["boite"], q["id"], q.get("usage") or {}
        b = (b[0], b[1], b[3], b[4])
        partie = i.split("--")[-1]
        if re.fullmatch(r"chaise-\d+|tabouret|plateau|douche|meuble-vasque|lave-mains|evier|plaque", partie) or "pouf" in i or "suite-douche" in i or "salle-eau-vasque" in i or "suite-vasque" in i:
            rect(b, "#cfe3ea" if partie in ("douche", "evier") or "suite-douche" in i else "#5b6660" if partie == "plaque" else "#fbf8f1", "#8d8371", 0.8, ' rx="3"')
        if u.get("wc"):
            rect(b, "#fff", "#8d8371", 0.9, ' rx="14"')
        t = SIGLES.get(partie) or ("Lits superposés" if "superposés" in str(u.get("literie")) else f"Lit {u['literie'].split(' ')[0]}" if u.get("permanent") else "Convertible 2 pl." if u.get("couchages") else "Voiture" if u.get("voitures") or u.get("voitures_cour") else
                                    "Lave-linge, sèche-linge" if u.get("lave_linge") else "17 vélos" if u.get("velos") else "20 casiers" if u.get("casiers") else "20 skis, 4 surfs" if u.get("skis") else "Banc" if u.get("places_banc") else MACHINES.get(i, ""))
        if t:
            v = b[3] - b[1] > (b[2] - b[0]) * 1.25 and len(t) > 3
            notes.append(((b[0] + b[2]) / 2, -0.65 if u.get("velos") else (b[1] + b[3]) / 2 - (0.03 if not v else 0), t, min(11.0, max(b[2] - b[0], b[3] - b[1]) * K / max(len(t), 3) * 1.7), v))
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
        s = f"{fr(p['surface_m2'], 1)} m²" + (f", {fr(debout, 1)} debout" if debout is not None and p["surface_m2"] - debout > 0.3 else "")
        z = min(17.0, max(9.5, l * K / max(len(p["nom"]), 8) * 1.75))
        halo = lambda y, t, zz, g=400, c="#20302b": o.append(f'<text x="{X(cx)}" y="{Y(y)}" font-size="{zz:.1f}" text-anchor="middle" fill="{c}" font-weight="{g}" stroke="#fffaf0" stroke-width="4" stroke-linejoin="round" paint-order="stroke">{t}</text>')
        if p["id"] in DECALE:
            cx, cy = DECALE[p["id"]]
        halo(cy + z / 170, p["nom"], z, 700)
        halo(cy - z / 90, s, z * 0.82)
        if l > 1.9 and h > 1.5:
            halo(cy - z / 42, f"{fr(l)} × {fr(h)} m", z * 0.72, c="#4c5d56")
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
        '<path d="M1 9L9 1" stroke="#a8552a" stroke-width="1.6"/></marker></defs><rect width="100%" height="100%" fill="#faf8f3"/>' + "".join(o) + "</svg>"
    )


if __name__ == "__main__":
    os.makedirs(R + "docs/plans", exist_ok=True)
    for n in EMPRISES:
        open(R + f"docs/plans/plan-{n}.svg", "w", encoding="utf-8", newline="\n").write(plan(n))
    print(len(EMPRISES), "plans")
