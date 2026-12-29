"""Calques de l'application : données des vues à thème de la maquette, calculées depuis le modèle et les fichiers de référence.

Appelé par donnees.py, écrit core/generated/calques.json. Un thème contient, par zone (G, A, B, C ; X = maison entière vue de
l'extérieur), un texte, une légende et des éléments en coordonnées du repère maison :
  ["b", couleur, x0,y0,z0, x1,y1,z1]            volume translucide
  ["s", couleur, x0,y0, x1,y1, z]               surface au sol
  ["l", couleur, rayon, [[x,y,z],...], flèche]  tracé (réseau, parcours) ; flèche = 1 si le sens compte
  ["c", x0,y0,z0, x1,y1,z1, texte]              cote
  ["t", x,y,z, titre, détail]                   étiquette
"""
import json, math
from sortie import RACINE

VERT, AMBRE, OCRE, BLEU, VIOLET, SABLE, ROUGE = "#2f7d5b", "#d98a1f", "#c8501c", "#2374c6", "#7a5aa6", "#e3b04b", "#b3261e"
NIVEAUX = {"rdc": "G", "n1": "A", "n2": "B", "combles": "C", "ext": "X"}
THEMES = [
    # identifiant, nom, aide, part de grisé du modèle, mobilier visible
    ("amenagee", "Meublée", "", 0, True),
    ("architecture", "Vide", "Murs, ouvertures et escaliers, sans les meubles.", 0, False),
    ("existant", "Existant et projet", "Ce qui est là aujourd’hui, ce que le projet ajoute, ce qu’il retire.", 0.75, False),
    ("cotes", "Dimensions", "Distances libres entre cloisons, en mètres.", 0.55, False),
    ("couchages", "Couchages", "", 0.72, True),
    ("rangements", "Rangements", "Volumes utiles en mètres cubes.", 0.72, True),
    ("circulations", "Passages", "", 0.72, True),
    ("souspente", "Hauteur sous toit", "Hauteur libre sous la pente du toit.", 0.72, True),
    ("reseaux", "Eau, électricité et air", "Tracés indicatifs, à dimensionner par les entreprises.", 0.8, True),
    ("chauffage", "Chauffage", "Une seule pompe à chaleur, réglage et comptage par logement.", 0.8, False),
    ("evolution", "Autres usages", "Si le ski disparaît, ou si une pièce manque.", 0.6, True),
    ("verifier", "À vérifier", "Ce que le projet suppose, à mesurer ou à calculer avant travaux.", 0.75, True),
]
fr = lambda v, n=2: f"{v:.{n}f}".replace(".", ",")
r3 = lambda v: [round(float(x), 3) for x in v]


def serpentin(rect: list[float], pas: float) -> list[tuple[float, float]]:
    """tracé d'une boucle de chauffage : allers-retours parallèles au grand côté"""
    x0, y0, x1, y1 = rect
    long_x = x1 - x0 >= y1 - y0
    a0, a1, b0, b1 = (x0, x1, y0, y1) if long_x else (y0, y1, x0, x1)
    n = max(1, round((b1 - b0) / pas))
    L = []
    for i in range(n + 1):
        b = b0 + (b1 - b0) * i / n
        L += [(a0, b), (a1, b)] if i % 2 == 0 else [(a1, b), (a0, b)]
    return L if long_x else [(y, x) for x, y in L]


def longueur(P: list) -> float:
    return sum(math.dist(p, q) for p, q in zip(P, P[1:]))


def libre(rects: list, axe: int, v: float, m: float) -> tuple[float, float]:
    """d'une cloison à l'autre : segment libre d'une pièce sur la ligne axe = v (0 : le long de x, 1 : le long de y), autour du point m"""
    a = b = m
    for _ in rects:  # une pièce est faite de rectangles accolés : on passe de l'un à l'autre jusqu'à ne plus avancer
        for r in rects:
            if r[1 - axe] - 0.01 <= v <= r[3 - axe] + 0.01 and r[axe] <= b + 0.01 and r[axe + 2] >= a - 0.01:
                a, b = min(a, r[axe]), max(b, r[axe + 2])
    return a, b


def tirets(P: list, trait: float = 0.26, vide: float = 0.17) -> list[list]:
    """ligne brisée coupée en tirets : ce que le projet retire"""
    L = []
    for p, q in zip(P, P[1:]):
        d = math.dist(p, q)
        n = max(1, round((d + vide) / (trait + vide)))
        t = (d - (n - 1) * vide) / n
        L += [[[a + (b - a) * u / d for a, b in zip(p, q)] for u in (i * (t + vide), i * (t + vide) + t)] for i in range(n)]
    return L


def volumes(G: dict, i: str) -> list[list[float]]:
    """boîtes d'un objet en L : ses volumes d'encombrement, sous-parties comprises"""
    return [[*b[:2], b[4], *b[2:4], b[5]] for b, o in zip(G["solids"], G["solids_ob"]) if isinstance(b, list) and (o == i or o.startswith(i + "--"))]


def generer(G: dict, B: dict, R: dict, objs: list[dict], W) -> None:
    """calcule tous les thèmes ; W(nom, contenu, description) écrit le fichier"""
    lire = lambda f: json.load(open(f"{RACINE}/core/data/{f}", encoding="utf-8"))
    N, V = lire("reseaux.json"), lire("validations.json")
    O = {o["id"]: o for o in objs}
    ZH = G["ZH"]
    ep, larg, prof = (B["enveloppe"][k] for k in ("epaisseur_murs", "largeur", "profondeur"))
    D = {t[0]: {} for t in THEMES}

    def zone(theme: str, z: str) -> dict:
        return D[theme].setdefault(z, dict(texte="", legende=[], el=[]))

    def boite(q: dict, c: str, b: list, marge: float = 0.015) -> None:
        q["el"].append(["b", c, *r3([b[0] - marge, b[1] - marge, b[2], b[3] + marge, b[4] + marge, b[5] + marge])])

    def etiquette(q: dict, b: list, titre: str, detail: str = "", dz: float = 0.12) -> None:
        q["el"].append(["t", *r3([(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, b[5] + dz]), titre, detail])

    def baie(o: dict) -> list[float]:
        """boîte d'une ouverture de building.json, sur toute l'épaisseur du mur"""
        a, b, z0, z1 = o["rect"]
        return [a, -0.08, z0, b, ep, z1] if o["mur"] == "sud" else [a, prof - ep, z0, b, prof + 0.08, z1] if o["mur"] == "nord" else [larg - ep, a, z0, larg + 0.08, b, z1]

    # ------------------------------------------------ fiche de chaque étage
    for nom, niveaux in (("Commun", ("rdc",)), ("Logement 1", ("n1",)), ("Logement 2", ("n2", "combles"))):
        t = {}
        for o in objs:
            if o["niveau"] in niveaux:
                for k, v in (o.get("usage") or {}).items():
                    if isinstance(v, (int, float)) and not isinstance(v, bool):
                        c = ("permanents" if o["usage"]["permanent"] else "appoint") if k == "couchages" else k
                        t[c] = t.get(c, 0) + v
        def liste(*L: tuple[str, str, str]) -> str:
            m = [f"{t[k]} {a if t[k] == 1 else b}" for k, a, b in L if t.get(k)]
            return (", ".join(m[:-1]) + " et " + m[-1] if len(m) > 1 else m[0]) + "."
        texte = (liste(("voitures", "voiture à l’abri", "voitures à l’abri"), ("voitures_cour", "dans la cour", "dans la cour"), ("atelier", "atelier de bricolage", "ateliers de bricolage"), ("velos", "vélo", "vélos"), ("skis", "paire", "paires de skis"), ("chaussures", "paire", "paires de chaussures au séchage"), ("casiers", "casier", "casiers")) if nom == "Commun" else
                      liste(("permanents", "couchage permanent", "couchages permanents"), ("appoint", "d’appoint", "d’appoint"), ("places_table", "place", "places à table"), ("places_salon", "place", "places au salon"),
                            ("douche", "douche", "douches"), ("baignoire", "baignoire", "baignoires"), ("wc", "WC", "WC"), ("lave_vaisselle", "lave-vaisselle", "lave-vaisselle"), ("micro_ondes", "micro-ondes", "micro-ondes"), ("lave_linge", "lave-linge", "lave-linge")))
        # une ligne sous le nom de l'étage : surface, chambres, couchages ; en bas, ce qui s'y range
        P = [p for p in R.values() if p["niveau"] in niveaux]
        bref = (f"{t['voitures']} voitures · atelier de {fr(sum(p['surface_m2'] for p in P if 'atelier' in p['id']), 1)} m² · {t['velos']} vélos, {t['skis']} paires de skis" if nom == "Commun" else
                f"{round(sum(p['surface_m2'] for p in P))} m²{' au sol' if len(niveaux) > 1 else ''} · {sum('chambre' in p['id'] for p in P)} chambres · {t['permanents']} couchages, {t['appoint']} d’appoint")
        for n in niveaux:
            zone("amenagee", NIVEAUX[n]).update(texte=f"{nom} : {texte}", bref=bref)

    # ------------------------------------------------ couchages
    for z, n in (("A", "n1"), ("B", "n2"), ("C", "combles")):
        q, p, a = zone("couchages", z), 0, 0
        for o in objs:
            u = o.get("usage") or {}
            if o["niveau"] != n or not u.get("couchages"):
                continue
            k, perm = u["couchages"], u["permanent"]
            boite(q, VERT if perm else AMBRE, o["boite"])
            lit = u["literie"].replace(" × ", "×")
            nom = f"Lit {lit.split('×')[0]}" if perm and "superposés" not in lit else ("Lits superposés" if perm else "Canapé convertible")
            etiquette(q, o["boite"], nom, f"{k} personne{'s' if k > 1 else ''}" + ("" if perm else ", d’appoint"))
            p, a = p + k * perm, a + k * (not perm)
        q["texte"] = f"{p} couchages permanents" + (f", {a} d’appoint" if a else "") + "." if p else f"{a} couchages d’appoint, dans le salon."
        q["legende"] = ([[VERT, "Lit permanent"]] if p else []) + ([[AMBRE, "Couchage d’appoint"]] if a else [])

    # ------------------------------------------------ rangements
    familles = dict(vetements=[BLEU, "Vêtements, chaussures, bagages"], cuisine=[OCRE, "Cuisine et repas"], maison=[VERT, "Linge, ménage, séjour"], sport=[VIOLET, "Ski, vélo, neige, auto"], outils=[AMBRE, "Outils et matériaux"])
    for n in ("rdc", "n1", "n2", "combles"):
        q, vus, total = zone("rangements", NIVEAUX[n]), [], 0.0
        for o in objs:
            u, i = o.get("usage") or {}, o["id"]
            if o["niveau"] != n or not (u.get("rangement") or u.get("skis") or u.get("chaussures") or u.get("velos")):
                continue
            f = ("outils" if n == "rdc" and any(k in i for k in ("outils-tour", "planches", "rdc-etabli", "panneau", "barres", "visserie", "etagere")) else "sport" if n == "rdc" else "cuisine" if any(k in i for k in ("cuisine", "banquette", "cellier")) else
                 "vetements" if any(k in i for k in ("penderie", "coffre", "casiers", "vestiaire", "bagagerie", "chaussures", "banc")) else "maison")
            vus.append(f)
            for b in (volumes(G, i) if "cuisine" in i or "banquette" in i else []) or [o["boite"]]:
                boite(q, familles[f][0], b)
            m3 = u.get("rangement_m3")
            total += m3 or 0
            if m3 and m3 >= 0.3:
                etiquette(q, o["boite"], f"{fr(m3, 1)} m³")
            elif n == "rdc":
                t = (f"{u['skis']} paires de skis, {u['snowboards']} snowboards" if u.get("skis") else f"{u['chaussures']} paires de chaussures" if u.get("chaussures") else
                     f"{u['velos']} vélos" if u.get("velos") else "")
                if t:
                    etiquette(q, o["boite"], t)
        q["texte"] = f"{fr(total, 1)} m³ de rangements fermés ou intégrés." if total else "Vélos, skis et chaussures dans l’appentis, pneus au garage ; l’atelier garde ses outils, sa visserie, ses planches et ses barres, les cartons et le matériel de neige."
        q["legende"] = [familles[f] for f in familles if f in vus]

    # ------------------------------------------------ circulations
    P = N["parcours"]
    couloirs = {"n1": ["n1-degagement"], "n2": ["n2-entree", "n2-cage-escalier"], "combles": ["combles-palier"]}
    for n, L in couloirs.items():
        q, z = zone("circulations", NIVEAUX[n]), ZH[NIVEAUX[n]]
        s = 0.0
        for i in L:
            for x0, y0, x1, y1 in R[i]["rectangles"]:
                q["el"].append(["s", SABLE, *r3([x0, y0, x1, y1, z + 0.02])])
            s += R[i]["surface_m2"]
        total = sum(p["surface_m2"] for p in R.values() if p["niveau"] == n)
        for L_ in P["interieurs"][n]:
            q["el"].append(["l", P["l1" if n == "n1" else "l2"]["couleur"], 0.03, [r3([x, y, z + h]) for x, y, h in L_], 1])
        quoi = {"n1": "Dégagement", "n2": "Entrée et escalier", "combles": "Palier, placards compris"}[n]
        q["texte"] = f"{quoi} : {fr(s, 1)} m², soit {round(100 * s / total)} % de l’étage."
        q["legende"] = [[SABLE, "Passage"], [P["l1" if n == "n1" else "l2"]["couleur"], "Trajet depuis l’entrée"]]
    q = zone("circulations", "G")
    for k in ("ski", "velo"):
        q["el"].append(["l", P[k]["couleur"], 0.035, [r3(p) for p in P[k]["points"]], 1])
        q["legende"].append([P[k]["couleur"], P[k]["nom"]])
    q["texte"] = P["ski"]["etapes"] + "."
    b = O["rdc-banc"]["boite"]
    etiquette(q, b, "Banc commun", "chaussures au séchoir, à côté")
    q = zone("circulations", "X")
    for k in ("l1", "l2", "ski", "velo"):
        q["el"].append(["l", P[k]["couleur"], 0.06, [r3(p) for p in P[k]["points"]], 1])
        q["legende"].append([P[k]["couleur"], P[k]["nom"]])
    q["texte"] = "Tous les accès suivent l’existant : cour, escalier est, passage, route du Camp."
    seuils = {}  # noms lus dans integration.json, au-dessus de chaque porte : garage et atelier ont déjà changé de place une fois
    for s in lire("integration.json")["entrees"]:
        if not s.get("secondaire"):
            seuils.setdefault(s["nom"].split(",")[0], []).append([*s["seuil"][:2], s["seuil"][2] + s["hauteur"] + 0.35])
    q["el"] += [["t", *r3([sum(c) / len(c) for c in zip(*L)]), nom, ""] for nom, L in seuils.items()]

    # ------------------------------------------------ hauteurs sous rampant
    q, z = zone("souspente", "C"), ZH["C"]
    d = lambda h: (G["ridge"] - z - h) / G["sl"]  # demi-largeur où la hauteur dépasse h
    bandes = [(0.0, d(1.8), VERT), (d(1.8), d(1.5), AMBRE), (d(1.5), 9.0, OCRE)]
    aires = [0.0, 0.0, 0.0]
    for p in R.values():
        if p["niveau"] != "combles":
            continue
        for x0, y0, x1, y1 in p["rectangles"]:
            for k, (a, e, c) in enumerate(bandes):
                for u0, u1 in ((G["xf"] - e, G["xf"] - a), (G["xf"] + a, G["xf"] + e)):
                    v0, v1 = max(x0, u0), min(x1, u1)
                    if v1 - v0 > 0.004:
                        q["el"].append(["s", c, *r3([v0, y0, v1, y1, z + 0.02])])
                        aires[k] += (v1 - v0) * (y1 - y0)
    tot = sum(aires)
    q["texte"] = f"Debout sur {round(aires[0])} m² des {round(tot)} m² au sol. Lits, coffres et bagages occupent les parties basses."
    q["legende"] = [[VERT, f"1,80 m et plus : {fr(aires[0], 1)} m²"], [AMBRE, f"de 1,50 à 1,80 m : {fr(aires[1], 1)} m²"], [OCRE, f"moins de 1,50 m : {fr(aires[2], 1)} m²"]]
    for x in (1.0, G["xf"] - d(1.8), G["xf"], G["xf"] + d(1.8), 9.0):
        h = G["ridge"] - z - abs(x - G["xf"]) * G["sl"]
        q["el"].append(["c", *r3([x, 0.62, z, x, 0.62, z + h]), f"{fr(h)} m"])

    # ------------------------------------------------ cotes
    for n in ("rdc", "n1", "n2", "combles"):
        q, z = zone("cotes", NIVEAUX[n]), ZH[NIVEAUX[n]]
        for p in R.values():
            if p["niveau"] != n or p["id"] == "n2-cage-escalier":
                continue
            S = sorted(p["rectangles"], key=lambda r: (r[2] - r[0]) * (r[3] - r[1]), reverse=True)
            (x0, y0, x1, y1), h = S[0], z + 0.05
            traits = [(0, y0 + (y1 - y0) * 0.24, (x0 + x1) / 2), (1, x0 + (x1 - x0) * 0.20, (y0 + y1) / 2)]
            if len(S) > 1 and (S[1][2] - S[1][0]) * (S[1][3] - S[1][1]) > 4:  # pièce en L : la profondeur de l'autre aile
                traits.append((1, (S[1][0] + S[1][2]) / 2, (S[1][1] + S[1][3]) / 2))
            for axe, v, m in traits:
                a, b = libre(p["rectangles"], axe, v, m)
                q["el"].append(["c", *r3([a, v, h, b, v, h] if axe == 0 else [v, a, h, v, b, h]), fr(b - a)])
        plein, bas = (B["niveaux"][n]["plafond"] - z, O[f"{n}-plafond"]["boite"][2] - z) if n in ("n1", "n2") else (0, 0)  # sous dalle, puis sous le plus bas des faux plafonds
        haut = {"rdc": f"Hauteur libre {fr(B['atelier']['plafond'])} m dans l’atelier, sous un faux plafond isolant, {fr(B['garages']['plafond'])} m dans le garage (hypothèses).", "n1": f"Hauteur libre {fr(plein)} m, {fr(bas)} m dans les pièces d’eau et le dégagement.",
                "n2": f"Hauteur libre {fr(plein)} m, {fr(bas)} m dans les pièces d’eau et le passage qui y mène.", "combles": f"Hauteur libre de {fr(G['ridge'] - z - (G['xf'] - B['plan']['combles']['pied_droit_ouest_x']) * G['sl'])} m au pied de la pente à {fr(G['ridge'] - z)} m au faîtage, à mesurer sur place."}[n]
        q["texte"] = haut
        q["legende"] = [[OCRE, "Distance libre entre cloisons"]]
    e, q, g, W_, P_ = B["enveloppe"], zone("cotes", "X"), B["garages"], larg, prof
    fz = B["enveloppe_info"]["faitage_exterieur_z"]["valeur"]
    q["el"] = [["c", 0, -1.6, 0.1, W_, -1.6, 0.1, f"{fr(W_)} m"], ["c", W_, -1.6, 0.1, g["x"][1], -1.6, 0.1, f"{fr(g['x'][1] - W_)} m"], ["c", -0.5, 0, 6.4, -0.5, P_, 6.4, f"{fr(P_)} m"],
               ["c", e["faitage_x"], -1.2, 0, e["faitage_x"], -1.2, fz, f"{fr(fz)} m"], ["c", 15.7, 0, 0, 15.7, 0, g["dessus_terrasse"], f"{fr(g['dessus_terrasse'])} m"]]
    q["texte"], q["legende"] = "Façades recoupées entre vues de rue, relevé laser et cadastre, avec 10 à 30 cm d’incertitude.", [[OCRE, "Distance extérieure"]]

    # ------------------------------------------------ réseaux
    C = N["couleurs"]
    for n, L in N["lignes"].items():
        q, z, vus = zone("reseaux", NIVEAUX[n]), ZH[NIVEAUX[n]], []
        for t, pts in L:
            q["el"].append(["l", C[t][0], 0.05 if t == "ventilation" else 0.04 if t == "evacuation" else 0.012 if t == "bouclage" else 0.018, [r3([x, y, z + h]) for x, y, h in pts], 0])
            vus.append(t)
        q["legende"] = [C[t] for t in C if t in vus]
    zone("reseaux", "G")["texte"] = "Compteurs, coupures et tableau dans le local technique ; deux colonnes montent dans la maison, avec des départs séparés pour chaque logement. L’évier du 1er s’évacue par un tuyau apparent, sous le plafond de l’atelier, qui a son tableau, à clé, et sa prise réseau."
    zone("reseaux", "A")["texte"] = "Salle de bains et WC regroupés autour de la gaine. Air neuf soufflé dans les chambres et le séjour, air vicié repris dans les pièces d’eau et à l’entrée de la cuisine, à confirmer ; la hotte filtre et rend l’air."
    zone("reseaux", "B")["texte"] = "Mêmes colonnes. Le WC et la baignoire s’évacuent le long du mur nord, au-dessus de la dalle ; le reste passe dans le faux plafond du 1er, la cuisine sur la seconde chute. Les conduits d’air passent dans le faux plafond de la salle de bains ; l’air neuf du logement 1 entre par la façade nord."
    zone("reseaux", "C")["texte"] = "Salle d’eau au-dessus de la salle de bains du 2e. Ventilation dans le rangement bas. L’air neuf entre en façade nord ; les deux rejets et l’évent montent par une gaine derrière la douche, puis rejoignent la souche au-dessus de la penderie de la chambre 3."
    for i, t in (("rdc-tableau-electrique", "Tableaux et réseau"), ("rdc-arrivee-eau", "Compteurs d’eau"), ("rdc-gaine-technique", "Gaine principale"), ("rdc-borne-recharge", "Borne de recharge"), ("rdc-seche-chaussures", "Séchoir, sur minuterie"),
                 ("rdc-vmc", "Ventilation du logement 1"), ("n1-gaine-technique", "Gaine principale"), ("n2-gaine-technique", "Gaine principale"), ("n1-gaine-cuisine", "Chute des cuisines"), ("combles-vmc", "Ventilation du logement 2"),
                 ("n1-distribution", "Coupures d’eau et chauffage"), ("n1-tableau-electrique", "Tableau du logement 1"), ("n2-distribution", "Tableau du logement 2"), ("n2-vestiaire", "Coupures d’eau et chauffage"), ("n1-corniche", "Conduit de la cuisine, dans la corniche"), ("n2-coffre-ventilation", "Conduit de la cuisine"), ("combles-coffrage-ventilation", "Rejets d’air et évent, vers la souche"), ("rdc-ventilation-garages", "Aération haute du garage"), ("rdc-tableau-atelier", "Tableau de l’atelier"), ("rdc-extraction-atelier", "Extraction de l’atelier"), ("rdc-bac-laver", "Bac à laver"), ("rdc-evacuation-evier", "Évacuation de l’évier du 1er"),
                 ("n1-wifi", "Wi-Fi"), ("n2-wifi", "Wi-Fi"), ("combles-wifi", "Wi-Fi"), ("rdc-wifi", "Wi-Fi")):
        if i in O:
            etiquette(zone("reseaux", NIVEAUX[i.split("-")[0]]), O[i]["boite"], t)

    # ------------------------------------------------ chauffage
    H = N["chauffage"]
    tons, m_tube, m_boucles, m2 = [OCRE, AMBRE, "#b0476a"], {}, {}, {}
    for n, L in H["distribution"].items():
        q, z = zone("chauffage", NIVEAUX[n]), ZH[NIVEAUX[n]]
        for pts in L:
            for k, t in enumerate(("depart", "retour")):
                q["el"].append(["l", C[t][0], 0.025, [r3([x + 0.07 * k, y - 0.07 * k, z + h]) for x, y, h in pts], 0])
    for k, b in enumerate(H["boucles"]):
        n = b["niveau"]
        q, z = zone("chauffage", NIVEAUX[n]), ZH[NIVEAUX[n]]
        c = tons[k % 3]
        for rect in b["rects"]:
            pts = serpentin(rect, b["pas"])
            q["el"].append(["l", c, 0.016, [r3([x, y, z + 0.03]) for x, y in pts], 0])
            m_tube[n] = m_tube.get(n, 0) + longueur(pts)
            m2[n] = m2.get(n, 0) + (rect[2] - rect[0]) * (rect[3] - rect[1])
        q["el"].append(["l", c, 0.016, [r3([x, y, z + 0.03]) for x, y in b["alimentation"]], 0])
        m_boucles[n] = m_boucles.get(n, 0) + 1
    for n, c in H["collecteurs"].items():
        q, z, b = zone("chauffage", NIVEAUX[n]), ZH[NIVEAUX[n]], list(c["boite"])
        b[2], b[5] = b[2] + z, b[5] + z
        boite(q, OCRE, b)
        etiquette(q, b, c["nom"])
    for zz, k in (("X", "dehors"), ("G", "dedans")):
        for j, t in enumerate(("depart", "retour")):
            zone("chauffage", zz)["el"].append(["l", C[t][0], 0.03, [r3([x + 0.12 * j, y, h]) for x, y, h in H["liaison_pac"][k]], 0])
    q = zone("chauffage", "X")
    boite(q, OCRE, O["rdc-pompe-a-chaleur"]["boite"])
    etiquette(q, O["rdc-pompe-a-chaleur"]["boite"], "Pompe à chaleur air-eau", "surélevée, soufflage vers le nord", 0.75)
    q["texte"] = "Pompe à chaleur derrière la maison, dans un petit abri en bois : invisible de la route des Launes et de la cour, cachée de la route du Camp par des lames de bois. Écran acoustique du côté de la chambre. Puissance à fixer après bilan thermique."
    q["legende"], q["az"] = [C["depart"], C["retour"]], 2.6  # la maquette se tourne vers l'arrière de la maison
    q = zone("chauffage", "G")
    for i, t, det in (("rdc-module-hydraulique", "Module hydraulique", "et appoint électrique"), ("rdc-ballon-tampon", "Ballon tampon", ""),
                      ("rdc-ballon-eau-1", "Eau chaude, logement 1", "300 L"), ("rdc-ballon-eau-2", "Eau chaude, logement 2", "300 L"), ("rdc-panoplie", "Circulateurs et compteurs", "un départ par logement, un pour les combles"), ("rdc-vases", "Vases d’expansion", "")):
        boite(q, BLEU if "eau" in i and "ballon" in i else OCRE, O[i]["boite"])
        etiquette(q, O[i]["boite"], t, det)
    textes = {"rdc": f"La pompe à chaleur est dehors, derrière la maison, un étage au-dessus du local technique : environ {round(sum(longueur(H['liaison_pac'][k]) for k in ('dehors', 'dedans')))} m de tuyaux, par la gaine. Puissance à fixer après bilan thermique. Aucune pièce du rez-de-chaussée n’est chauffée ; l’atelier a des panneaux rayonnants électriques, à la demande.", "n1": "", "n2": "", "combles": ""}
    for n, t in textes.items():
        q = zone("chauffage", NIVEAUX[n])
        if n not in m_boucles:  # aucune boucle au sol à cet étage
            q["texte"], q["legende"] = t, [C["depart"], C["retour"], [BLEU, "Eau chaude sanitaire"]]
            continue
        nb = f"{m_boucles[n]} boucle{'s' if m_boucles[n] > 1 else ''} réglable{'s' if m_boucles[n] > 1 else ''}, {round(m2[n])} m² chauffants sur {round(sum(p['surface_m2'] for p in R.values() if p['niveau'] == n))}, environ {round(m_tube[n] / 5) * 5} m de tube."
        q["texte"] = t or {"n1": "Chape chauffante. ", "n2": "Chape chauffante. ", "combles": "Système sec et mince sous le parquet. "}[n] + nb + " Tracé indicatif."
        q["legende"] = [[tons[0], "Boucles au sol, une couleur par zone"], C["depart"], C["retour"]]

    # ------------------------------------------------ autres usages du local vélos et skis et du fond de l'atelier
    q, L = zone("evolution", "G"), B["local_evolutif"]
    q["texte"], q["legende"] = "Choisissez un usage : le mobilier s’échange, l’eau et l’évacuation sont en attente.", [[VIOLET, "Mobilier de l’usage choisi"]]
    q["usages"] = []
    for i, u in L["usages"].items():
        el = []
        for nom, x0, y0, x1, y1, h in u.get("meubles", []):
            el.append(["b", VIOLET, *r3([x0, y0, 0.0, x1, y1, max(h, 0.03)])])
            if nom:
                el.append(["t", *r3([(x0 + x1) / 2, (y0 + y1) / 2, h + 0.12]), nom, ""])
        q["usages"].append(dict(id=i, nom=u["nom"], travaux=u["travaux"], el=el, retire=dict(skis="s", atelier="r").get(u.get("retire"), "")))

    # ------------------------------------------------ existant et projet : la couleur suit la provenance notée dans building.json
    MESURE, FAMILLE, SUPPOSE, AJOUT, RETIRE = STATUTS = [[BLEU, "Existe, mesuré de l’extérieur"], [VERT, "Existe, indiqué par la famille"], [VIOLET, "Existe, place ou taille supposée"], [AMBRE, "Ajouté par le projet"], [ROUGE, "Retiré par le projet"]]
    statut = lambda p: {"proposition_claude": AJOUT, "utilisateur": FAMILLE, "hypothese": SUPPOSE}.get(p, MESURE)

    def marque(z: str, s: list, b: list, titre: str = "", detail: str = "") -> None:
        """entoure un élément de la couleur de son statut et complète la légende"""
        q = zone("existant", z)
        boite(q, s[0], b, 0.03)
        if titre:
            etiquette(q, b, titre, detail, 0.05)
        q["legende"] = [t for t in STATUTS if t in q["legende"] or t is s]

    noms = {"rdc-porte-garage": ("Porte vitrée", "au sud, dans la baie existante"), "rdc-passage-garages": ("Porte à percer", ""), "n1-fenetre-nord": ("Petite fenêtre nord", "signalée par la famille, taille supposée"),
            "combles-fenetre-pignon-se": ("Fenêtre à percer", "au sud"), "combles-fenetre-pignon-ne": ("Fenêtre à percer", "au nord")}  # le côté est dit : une étiquette se voit aussi à travers la maison
    for i, o in B["ouvertures"].items():
        s = AJOUT if i == "rdc-porte-garage" else statut(o["provenance"])  # la baie existe, sa porte vitrée est nouvelle
        for z in (NIVEAUX[o["niveau"]],) if i == "rdc-passage-garages" else (NIVEAUX[o["niveau"]], "X"):
            marque(z, s, baie(o), *noms.get(i, ()))
    toit = lambda x: G["ridge"] - abs(x - G["xf"]) * G["sl"]
    for o in objs:
        if o["categorie"] == "cloison" and "--" not in o["id"] and o["niveau"] in ("rdc", "n1", "n2", "combles"):
            b = list(o["boite"])
            if o["niveau"] == "combles":  # une cloison des combles suit la pente : entourée jusqu'à sa partie la plus basse
                b[5] = min(b[5], toit(b[0]), toit(b[3]))
            marque(NIVEAUX[o["niveau"]], AJOUT, b)
    m, t = B["plan"]["escalier"], B["plan"]["escalier"]["tremie"]
    zone("existant", "B")["el"].append(["l", AJOUT[0], 0.05, [r3([m["depart_x"], (t[1] + t[3]) / 2, ZH["B"]]), r3([t[0], (t[1] + t[3]) / 2, ZH["C"]])], 1])
    for z, z0, z1 in (("B", B["niveaux"]["n2"]["plafond"], ZH["C"]), ("C", ZH["C"], ZH["C"] + 0.08)):
        marque(z, statut(m["tremie_provenance"]), [t[0], t[1], z0, t[2], t[3], z1], "Trémie existante", "place et sens indiqués par la famille")
    marque("C", SUPPOSE, O["combles-panne-ouest"]["boite"], "Poutres", "leurs bouts se voient dehors")
    marque("C", SUPPOSE, O["combles-panne-est"]["boite"])
    x0, y0, x1, y1 = B["appentis"]["rect"]
    marque("G", MESURE, [x0, y0, 0.0, x1, y1, B["appentis"]["z_sol"] + 0.02], "Appentis existant")
    x0, y0, x1, y1 = R["rdc-garage"]["rectangles"][0]
    marque("G", SUPPOSE, [x0, y0, 0.0, x1, y1, 0.02], "Garage existant", "intérieur jamais vu")
    marque("G", SUPPOSE, O["rdc-garages-poutre"]["boite"])
    marque("G", statut(B["atelier"]["fraiseuse"]["existence"]), O["rdc-fraiseuse"]["boite"], "Fraiseuse", "elle existe, sa place est proposée")
    for i, *nom in (("ext-auvent-n1", "Auvent", "entrée du logement 1"), ("ext-auvent-n2", "Auvent", "entrée du logement 2"), ("ext-coffre-hiver-1",), ("ext-coffre-hiver-2",), ("ext-abri-pac", "Abri de la pompe à chaleur")):
        marque("X", AJOUT, O[i]["boite"], *nom)
    b = B["abords"]["bucher"]
    if b.get("projet") == "retire":
        (x0, y0, x1, y1), z0, (z1, z2), q = b["rect"], b["z_sol"], b["z_toit"], zone("existant", "X")
        coins = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z2), (x0, y1, z2)]  # toit en pente, haut contre la maison
        for P in ([*coins, coins[0]], [(x, y, z0) for x, y, _ in [*coins, coins[0]]], *([c, (*c[:2], z0)] for c in coins)):
            q["el"] += [["l", RETIRE[0], 0.03, [r3(p) for p in t], 0] for t in tirets(P)]
        etiquette(q, [x0, y0, z0, x1, y1, z1], "Bûcher", "existe, retiré", 0.05)
        q["legende"].append(RETIRE)
        q["az"] = 2.75  # la maquette se tourne vers l'arrière : c'est là que le projet change le plus de choses
    n_baies = lambda n: sum(o["niveau"] == n and statut(o["provenance"]) is not AJOUT for o in B["ouvertures"].values())
    for z, t in dict(X="Murs, toit, balcon, terrasse, escaliers et appentis existent, mesurés de l’extérieur ; l’épaisseur des murs est supposée. Arrêts de neige, éclairage, mobilier et petits équipements du dehors sont proposés eux aussi.",
                     G="Existent la dalle, les murs, l’appentis et le garage. Faux plafond, réseaux, machines et mobilier sont proposés.",
                     A=f"Existent la dalle, les murs et {n_baies('n1')} ouvertures. Tout le reste est proposé.",
                     B=f"Existent la dalle, les murs, {n_baies('n2')} ouvertures et la trémie. Tout le reste est proposé, escalier compris.",
                     C=f"Existent la dalle, sa trémie, le toit et la petite fenêtre du sud. Hauteur : relevé laser du toit, moins {round(100 * (B['enveloppe_info']['faitage_exterieur_z']['valeur'] - e['faitage_z_interieur']))} cm de toiture supposés. Tout le reste est proposé.").items():
        zone("existant", z)["texte"] = t

    # ------------------------------------------------ points à valider
    for p in V["points"]:
        z = NIVEAUX[p["niveau"]]
        c = V["types"][p["type"]][0]
        L = ([list(p["boite"])] if p.get("boite") else []) + [baie(B["ouvertures"][i]) for i in p.get("ouvertures", [])] + [list(O[i]["boite"]) for i in p.get("objets", [])]
        for zz in dict.fromkeys((z, "X")) if p.get("ouvertures") or p["niveau"] == "ext" or p["id"] == "val-appentis" else (z,):  # ordre fixe : le fichier est le même d'un calcul à l'autre
            q = zone("verifier", zz)
            for b in L:
                boite(q, c, b, 0.03)
            etiquette(q, L[0], p["titre"], "", 0.05)
            q.setdefault("points", []).append([c, p["titre"], p["detail"]])
            if V["types"][p["type"]] not in q["legende"]:
                q["legende"].append(V["types"][p["type"]])
    themes = [dict(id=i, nom=nom, aide=aide, fantome=f, meubles=m, zones=D[i]) for i, nom, aide, f, m in THEMES]
    W("calques", dict(themes=themes, aires={i: [p["surface_m2"], p.get("surface_180_m2")] for i, p in R.items()}), "Vues à thème de la maquette : volumes, tracés, cotes et étiquettes")
