"""Murs, cloisons, sols, plafonds, plinthes et appareillage mural, construits depuis building.json et pieces.py.

Chaque face de mur est découpée en bandes visibles : une portion cachée derrière un autre mur n'est pas créée,
et la matière est celle de la pièce qui la regarde (ou celle de FINITIONS).
"""
from shapely.geometry import box as _bx
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from equipements import interrupteur, prise
from house import *
from pieces import FINITIONS, PIECES, REVETEMENTS, SOLS, TRAMES

CLO = BAT["plan"]["cloisons"]
GAR = BAT["garages"]
ZONE = dict(rdc="G", n1="A", n2="B", combles="C")
NIV = {v: k for k, v in ZONE.items()}
cG = BAT["niveaux"]["rdc"]["plafond"]
g_ = 0.45  # épaisseur des murs du rez-de-chaussée
HAUT = dict(G=cG, A=cA, B=cB)
PAR_ID = {p["id"]: p for p in PIECES}
PLINTHES: dict[str, list] = dict(A=[], B=[], C=[])  # pieds des murs peints : (axe, plan, début, fin, normale), baies déduites


def zone_de(id: str) -> str:
    return ZONE[id.split("-")[0]]


def praticable(objet: str, *f: float | str) -> None:
    """surface où l'on marche : [x0,y0,x1,y1,z] ou rampe [x0,y0,x1,y1,z départ,z arrivée,sens de montée], rattachée à l'objet indiqué"""
    floors.append(list(f))
    floors.tags[-1] = objet


def F(z: str, objet: str, x0: float, y0: float, x1: float, y1: float, h: float = 0) -> None:
    """surface praticable horizontale, à la hauteur h au-dessus du niveau"""
    praticable(objet, x0, y0, x1, y1, ZH[z] + h)


def murs(zone: str) -> list[tuple]:
    """rectangles de tous les murs du niveau, en plan"""
    T = g_ if zone == "G" else t
    L = [(0, 0, W, T), (0, DP - T, W, DP), (0, T, T, DP - T), (W - T, T, W, DP - T)]
    if zone == "G":
        (gx0, gx1), (gy0, gy1), e = GAR["x"], GAR["y"], GAR["murs"]
        L += [(gx0, gy0, gx1, gy0 + e), (gx0, gy1 - e, gx1, gy1), (gx1 - e, gy0 + e, gx1, gy1 - e)]
    return L + [tuple(c["rect"]) for k, c in CLO.items() if zone_de(k) == zone]


def matiere_mur(zone: str, normale: str, x: float, y: float) -> str | None:
    for z, n, r, m in FINITIONS:
        if z == zone and normale in n and r[0] <= x <= r[2] and r[1] <= y <= r[3]:
            return m
    for p in PIECES:
        if p["zone"] == zone and any(r[0] - 0.01 <= x <= r[2] + 0.01 and r[1] - 0.01 <= y <= r[3] + 0.01 for r in p["rects"]):
            return p["mur"]
    return None


def bandes(zone: str, axe: str, plan: float, a0: float, a1: float, normale: str, op: list = (), cadre: float = 0.05) -> list[tuple]:
    """bandes visibles (début, fin, matière) d'une face. axe : grand axe du mur ; plan : cote de la face ; normale : N, S, E ou O ;
    cadre : largeur de l'encadrement des portes, où la plinthe s'arrête"""
    s, i = 0.03 if normale in "NE" else -0.03, 0 if axe == "x" else 1
    M = murs(zone)
    coupes = {a0, a1}
    for r in [*M, *(r for p in PIECES if p["zone"] == zone for r in p["rects"]), *(f[2] for f in FINITIONS if f[0] == zone)]:
        coupes |= {v for v in (r[i], r[i + 2]) if a0 < v < a1}

    def cale(v: float) -> float:
        # un changement de matière ne tombe jamais au milieu d'une baie
        for p, q, *_ in op:
            if p < v < q:
                return p if v - p < q - v else q
        return v

    out: list[tuple] = []
    C = sorted({cale(v) for v in coupes})
    for p, q in zip(C, C[1:]):
        if q - p < 0.004:
            continue
        m_ = (p + q) / 2
        x, y = (m_, plan + s) if axe == "x" else (plan + s, m_)
        if any(r[0] < x < r[2] and r[1] < y < r[3] for r in M):
            continue
        m = matiere_mur(zone, normale, x, y)
        if m is None:
            continue
        if out and out[-1][2] == m and abs(out[-1][1] - p) < 0.002:
            out[-1] = (out[-1][0], q, m)
        else:
            out.append((p, q, m))
    if zone in PLINTHES:
        bas = sorted((a - cadre, b + cadre) for a, b, z0, *_ in op if z0 < ZH[zone] + 0.05)
        tr = BAT["plan"]["escalier"]["tremie"]
        for p, q, m in out:
            u, v = (((p + q) / 2, plan + s) if axe == "x" else (plan + s, (p + q) / 2))
            if zone == "C" and tr[0] < u < tr[2] and tr[1] < v < tr[3]:
                continue  # au-dessus du vide de l'escalier
            for a, b in [*bas, (q, q)] if m in ("mur", "teinte") else []:
                if min(a, q) - p > 0.02:
                    PLINTHES[zone].append((axe, plan, p, min(a, q), normale))
                p = max(p, b)
    return out


def plinthes(zone: str, h: float = 0.07, e: float = 0.010, pas: float = 0.16) -> None:
    """plinthes laquées au pied des murs peints du niveau ; aux angles sortants, la bande d'axe x couvre le coin"""
    M, z = murs(zone), ZH[zone]
    vs, fs = [], []
    for axe, plan, a, b, n in PLINTHES[zone]:
        s = 1 if n in "NE" else -1
        P = (lambda u, v: (u, plan + s * v)) if axe == "x" else (lambda u, v: (plan + s * v, u))
        dans = lambda u, v: any(r[0] <= P(u, v)[0] <= r[2] and r[1] <= P(u, v)[1] <= r[3] for r in M)
        if axe == "x":
            a, b = (u if dans(u + d, -0.02) or dans(u + d, 0.02) else u + d / 0.004 * e for u, d in ((a, -0.004), (b, 0.004)))
        k, o = max(1, math.ceil((b - a) / pas)), len(vs)
        zh = z + h - (0 if axe == "x" else 0.0004)  # dans les angles, la bande d'axe x passe au-dessus de l'autre
        for i in range(k + 1):
            u = a + (b - a) * i / k
            vs += [(*P(u, e), z), (*P(u, e), zh), (*P(u, 0), zh)]
        vs += [(*P(a, 0), z), (*P(b, 0), z)]
        # sens des faces : vers la pièce, vers le haut, et vers l'extérieur aux deux bouts
        direct = (axe == "x") == (s < 0)
        F_ = [q for i in range(k) for q in ((o + 3 * i, o + 3 * i + 3, o + 3 * i + 4, o + 3 * i + 1), (o + 3 * i + 1, o + 3 * i + 4, o + 3 * i + 5, o + 3 * i + 2))]
        m = o + 3 * k
        F_ += [(o, o + 1, o + 2, m + 3), (m, m + 4, m + 2, m + 1)]
        fs += F_ if direct else [q[::-1] for q in F_]
    if vs:
        ob(f"{NIV[zone]}-plinthes", f"Plinthes, {BAT['niveaux'][NIV[zone]]['nom'].split(' : ')[0].lower()}", "revetement")
        add(zone, "laque", vs, fs, ang=30)


# ---------------------------------------------------------------- appareils fixés aux murs
def mur_derriere(zone: str, k: int, x: float, y: float, h: float) -> bool:
    """vrai si un appareil posé par place(k, x, y) à la hauteur h a un mur derrière lui, hors baies et encadrements"""
    dx, dy = ((0, 1), (-1, 0), (0, -1), (1, 0))[k % 4]
    p, z = (x + 0.03 * dx, y + 0.03 * dy), ZH[zone] + h
    u = p[1] if dx else p[0]
    dans = lambda r: r[0] <= p[0] <= r[2] and r[1] <= p[1] <= r[3]
    if not any(dans(r) for r in murs(zone)):
        return False
    for i, c in CLO.items():
        if zone_de(i) == zone and dans(c["rect"]) and any(a - 0.05 < u < b + 0.05 and h < H_ + 0.05 for a, b, H_ in c["passages"]):
            return False
    if 0 <= x <= W and 0 <= y <= DP:
        for i, o in BAT["ouvertures"].items():
            a, b, z0, z1 = o["rect"]
            if zone_de(i) == zone and o["mur"] == ("nord", "ouest", "sud", "est")[k % 4] and (0 <= p[1] <= t or 0 <= W - p[0] <= t or 0 <= DP - p[1] <= t) and a < u < b and z0 < z < z1:
                return False
    return True


def mural(zone: str, k: int, x: float, y: float, h: float) -> place:
    """place(k, x, y) pour un appareil mural ; refuse une position sans mur derrière"""
    if not mur_derriere(zone, k, x, y, h):
        raise ValueError(f"appareil sans mur derrière lui : {NIV[zone]}, x {x:.2f}, y {y:.2f}, hauteur {h:.2f}")
    return place(k, x, y)


def appareillage(zone: str, liste: list[tuple]) -> None:
    """commandes et prises d'un niveau : (type, k, x, y, hauteur, nombre, épaisseur du revêtement, sur un meuble) ; type = i (commande), p (prise), u (prise avec ports de charge)"""
    pre = NIV[zone]
    ob(f"{pre}-appareillage", f"Interrupteurs et prises, {BAT['niveaux'][pre]['nom'].split(' : ')[0].lower()}", "equipement")
    for ty, k, x, y, h, n, *r in liste:
        dy, meuble = r + [0.0, False][len(r):]
        with place(k, x, y) if meuble else mural(zone, k, x, y, h):
            if ty == "i":
                interrupteur(zone, 0, ZH[zone] + h, n, dy)
            else:
                prise(zone, 0, ZH[zone] + h, n, dy, ty == "u")


def about(zone: str, r: tuple, axe: str, fin: bool) -> bool:
    """vrai si le bout de la cloison est libre (visible)"""
    s = 0.02 if fin else -0.02
    x, y = ((r[2] if fin else r[0]) + s, (r[1] + r[3]) / 2) if axe == "x" else ((r[0] + r[2]) / 2, (r[3] if fin else r[1]) + s)
    return not any(q[0] < x < q[2] and q[1] < y < q[3] for q in murs(zone))


def cloison(cid: str, jamb: str = "mur") -> None:
    """cloison décrite dans building.json, niveaux à plafond plat ; « hauteur » si elle s'arrête sous un plafond plus bas"""
    c = CLO[cid]
    zone, r = zone_de(cid), tuple(c["rect"])
    x0, y0, x1, y1 = r
    axe = "x" if x1 - x0 > y1 - y0 else "y"
    a0, a1 = (x0, x1) if axe == "x" else (y0, y1)
    z0 = ZH[zone]
    op = [(a, b, z0, z0 + h) for a, b, h in c["passages"]]
    neg = bandes(zone, axe, y0 if axe == "x" else x0, a0, a1, "S" if axe == "x" else "O", op)
    pos = bandes(zone, axe, y1 if axe == "x" else x1, a0, a1, "N" if axe == "x" else "E", op)
    ob(cid, c["nom"], "cloison")
    wall(zone, x0, y0, x1, y1, z0, z0 + c["hauteur"] if "hauteur" in c else HAUT[zone], op=op, neg=neg, pos=pos, jamb=jamb, ends=tuple(jamb if about(zone, r, axe, f) else None for f in (False, True)))


def coque(zone: str, S: list = (), N: list = (), E: list = (), jamb: str = "mur") -> None:
    """faces intérieures des quatre murs extérieurs"""
    T = g_ if zone == "G" else t
    k = dict(z0=ZH[zone], z1=HAUT[zone], ends=None, jamb=jamb)
    pre = NIV[zone]
    ob(f"{pre}-mur-sud", "Mur sud, face intérieure", "mur-exterieur")
    wall(zone, 0, 0, W, T, op=S, neg=None, pos=bandes(zone, "x", T, T, W - T, "N", S, 0), **k)
    ob(f"{pre}-mur-nord", "Mur nord, face intérieure", "mur-exterieur")
    wall(zone, 0, DP - T, W, DP, op=N, neg=bandes(zone, "x", DP - T, T, W - T, "S", N, 0), pos=None, **k)
    ob(f"{pre}-mur-ouest", "Mur ouest, face intérieure", "mur-exterieur")
    wall(zone, 0, T, T, DP - T, neg=None, pos=bandes(zone, "y", T, T, DP - T, "E"), **k)
    ob(f"{pre}-mur-est", "Mur est, face intérieure", "mur-exterieur")
    wall(zone, W - T, T, W, DP - T, op=E, neg=bandes(zone, "y", W - T, T, DP - T, "O", E, 0), pos=None, **k)


def surface(zone: str, m: str, geom, z: float, dessus: bool = True, **k) -> None:
    """surface horizontale d'emprise quelconque ; dessus=False : vue de dessous (plafond)"""
    for q in [geom] if geom.geom_type == "Polygon" else geom.geoms:
        q = orient(q.simplify(0.0005))
        L = [list(h.coords)[:-1] for h in (q.exterior, *q.interiors)]
        if not dessus:
            L = [[(x, -y) for x, y in h] for h in L]
        poly(zone, m, (0, 0, z), (1, 0, 0), (0, 1, 0) if dessus else (0, -1, 0), L[0], L[1:], **k)


def emprise(id: str):
    return unary_union([_bx(*r) for r in PAR_ID[id]["rects"]])


def sols(zone: str, rot: bool = False, extra: list = ()) -> None:
    """un polygone par revêtement : pièces, zones particulières et passages de porte compris. extra : [(id du sol, rectangle)]"""
    par: dict[str, list] = {}
    for p in PIECES:
        if p["zone"] == zone and p["sol"]:
            par.setdefault(p["sol"], []).append(emprise(p["id"]))
    for k, c in CLO.items():
        if zone_de(k) != zone:
            continue
        x0, y0, x1, y1 = c["rect"]
        for a, b, _h in c["passages"]:
            lx = x1 - x0 > y1 - y0
            r = (a, y0, b, y1) if lx else (x0, a, x1, b)
            m = (a + b) / 2
            cotes = [(m, y0 - 0.05), (m, y1 + 0.05)] if lx else [(x0 - 0.05, m), (x1 + 0.05, m)]
            s = [p["sol"] for x, y in cotes for p in PIECES if p["zone"] == zone and p["sol"] and any(q[0] <= x <= q[2] and q[1] <= y <= q[3] for q in p["rects"])]
            if s:  # le parquet passe sous la porte ; sinon le premier revêtement trouvé
                par[next((v for v in s if REVETEMENTS[v][1] == "parquet"), s[0])].append(_bx(*r))
    for sid, r in extra:
        par.setdefault(sid, []).append(_bx(*r))
    G = {k: unary_union(v).buffer(0.0002, join_style=2).buffer(-0.0002, join_style=2) for k, v in par.items()}
    for z, sid, r in SOLS:
        if z == zone:
            for k in G:
                if k != sid:
                    G[k] = G[k].difference(_bx(*r))
            G[sid] = unary_union([G[sid], _bx(*r)]) if sid in G else _bx(*r)
    for sid, geom in G.items():
        nom, m = REVETEMENTS[sid]
        ob(sid, nom, "sol")
        surface(zone, m, geom, ZH[zone], rot=rot if MAT[m]["grain"] else False, off=tuple(-d / MAT[m]["scale"] for d in TRAMES[sid]) if sid in TRAMES else None)


def plafonds(zone: str, m: str = "plafond") -> None:
    pre = NIV[zone]
    for p in PIECES:
        if p["zone"] == zone and p["sol"]:
            ob(f"{pre}-plafond", f"Plafond du {BAT['niveaux'][pre]['nom'].split(' : ')[0].lower()}", "plafond")
            surface(zone, "betonmur" if p["mur"] == "betonmur" else m, emprise(p["id"]), ZH[zone] + p["h"] if p["h"] else HAUT[zone], False, grp="plaf")
