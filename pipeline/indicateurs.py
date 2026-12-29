"""Comparaison avant / après : core/data/etat-initial.json (version 1.0.0, figée) contre le modèle courant.

Appelé par donnees.py, écrit core/generated/indicateurs.json. En ligne de commande, affiche les mêmes tableaux en Markdown ; --ecrit les recopie
dans docs/refonte-2026-12.md, entre ses repères « indicateurs » (npm run build:docs). scripts/valider.py contrôle qu'ils y sont à jour :
  python3 pipeline/indicateurs.py [--ecrit]
"""
import json
import os
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_E = json.load(open(RACINE + "/core/data/building.json", encoding="utf-8"))
_d = (_E["enveloppe"]["faitage_z_interieur"] - _E["niveaux"]["combles"]["sol"] - 1.8) / _E["enveloppe"]["pente_toit"]
DEBOUT = (_E["enveloppe"]["faitage_x"] - _d, _E["enveloppe"]["faitage_x"] + _d)  # combles : bande où l'on dispose de 1,80 m sous le rampant ; même toit avant et après
COULOIRS = ("degagement", "palier", "mezzanine")
_t = _E["plan"]["escalier"]
MARCHES = (_t["tremie"][2] - _t["tremie"][0]) * (_t["tremie"][3] - _t["tremie"][1]) + (_t["depart_x"] - _t["tremie"][2]) * _t["largeur"]  # la loi ne compte ni les marches ni leur cage ; même trémie avant et après
DOCUMENT, REPERES = RACINE + "/docs/refonte-2026-12.md", ("<!-- indicateurs -->\n", "<!-- /indicateurs -->")
fr = lambda v, n=0: f"{v:.{n}f}".replace(".", ",")


def aire(rects: list, x0: float = -99.0, x1: float = 99.0) -> float:
    """surface de rectangles disjoints ou se recouvrant, limitée à une bande de x"""
    from shapely.geometry import box
    from shapely.ops import unary_union

    return unary_union([box(*r) for r in rects]).intersection(box(x0, -99, x1, 99)).area


def surfaces(pieces: dict[str, list], tremie: float = 0.0) -> dict[str, float]:
    """surfaces par usage ; tremie : vide encore compté dans une pièce des combles"""
    s = lambda f, **k: sum(aire(r, **k) for i, r in pieces.items() if f(i))
    haut = dict(x0=DEBOUT[0], x1=DEBOUT[1])
    n1, n2, c = (s(lambda i, n=n: i.startswith(n + "-")) for n in ("n1", "n2", "combles"))
    debout = s(lambda i: i.startswith("combles-"), **haut) - tremie
    couloir = lambda n: s(lambda i: i.startswith(n) and any(k in i for k in COULOIRS))
    return dict(sol1=n1, sol2=n2 + c - tremie, habitable2=n2 + debout, pente=c - tremie - debout, couloir1=couloir("n1"), couloir2=couloir("combles") - tremie, technique=s(lambda i: i == "rdc-technique"),
                garages=s(lambda i: "garage" in i), atelier=s(lambda i: "atelier" in i), ski=s(lambda i: "velos" in i), froid=s(lambda i: i.startswith("rdc-") and "velos" not in i), chaud=n1 + n2 + c - tremie)


def usages(objs: list[dict]) -> dict[str, dict[str, float]]:
    """additionne les usages déclarés dans le modèle, par logement"""
    T = dict(logement1={}, logement2={}, commun={})
    for o in objs:
        t = T[{"n1": "logement1", "n2": "logement2", "combles": "logement2"}.get(o["niveau"], "commun")]
        for k, v in (o.get("usage") or {}).items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                k = ("permanents" if o["usage"]["permanent"] else "appoint") if k == "couchages" else k
                t[k] = t.get(k, 0) + v
    return T


def comparer(R: dict, objs: list[dict]) -> list[dict]:
    """trois tableaux [libellé, avant, après] : logement 1, logement 2, maison entière"""
    A = json.load(open(RACINE + "/core/data/etat-initial.json", encoding="utf-8"))
    U = usages(objs)
    s0, s1 = surfaces(A["pieces"], A["tremie_m2"]), surfaces({i: p["rectangles"] for i, p in R.items() if p["niveau"] != "ext"})
    nc = {n: len({i for i in R if i.startswith(n) and "chambre" in i}) for n in ("n1", "combles")}
    U["logement1"]["chambres"], U["logement2"]["chambres"] = nc["n1"], nc["combles"]
    T = []
    for k, titre, n in (("logement1", "Logement 1 : 1er étage", "1"), ("logement2", "Logement 2 : 2e étage et combles", "2")):
        a, b = A[k], U[k]
        v = lambda c, d=0, u="": [fr(a.get(c, 0), d) + u, fr(b.get(c, 0), d) + u]
        L = [["Couchages permanents", *v("permanents")], ["Couchages au plus, appoint compris", fr(a["permanents"] + a["appoint"]), fr(b["permanents"] + b["appoint"])], ["Chambres", *v("chambres")],
             ["Places à table", *v("places_table")], ["Places au salon", *v("places_salon")], ["Douches", *v("douche")], ["WC", *v("wc")], ["Lave-vaisselle", *v("lave_vaisselle")], ["Micro-ondes", *v("micro_ondes")],
             ["Lave-linge et sèche-linge", fr(a["lave_linge"]) + " + " + fr(a["seche_linge"]), fr(b["lave_linge"]) + " + " + fr(b["seche_linge"])], ["Plan de travail libre", *v("plan_travail_m", 1, " m")], ["Rangements", *v("rangement_m3", 1, " m³")],
             ["Surface au sol", fr(s0["sol" + n], 1) + " m²", fr(s1["sol" + n], 1) + " m²"]]
        if n == "2":
            L.insert(5, ["Baignoire", *v("baignoire")])
            L += [["dont 1,80 m de hauteur et plus", fr(s0["habitable2"], 1) + " m²", fr(s1["habitable2"], 1) + " m²"], ["Surface habitable au sens de la loi", *(fr(s["habitable2"] - MARCHES, 1) + " m²" for s in (s0, s1))], ["Mezzanine, puis simple palier", fr(s0["couloir2"], 1) + " m²", fr(s1["couloir2"], 1) + " m²"]]
        T.append(dict(titre=titre, lignes=L))
    a, b = A["commun"], U["commun"]
    tot = lambda D, c: sum(D[k].get(c, 0) for k in ("logement1", "logement2"))
    deux = lambda c: [fr(tot(A, c)), fr(tot(U, c))]
    seul = lambda c: [fr(a.get(c, 0)), fr(b.get(c, 0))]
    aires = lambda c: [fr(s0[c], 1) + " m²", fr(s1[c], 1) + " m²"]
    T.append(dict(titre="Maison", lignes=[
        ["Couchages permanents", *deux("permanents")], ["Couchages au plus", *(fr(tot(D, "permanents") + tot(D, "appoint")) for D in (A, U))], ["Douches", *deux("douche")], ["Baignoire", *deux("baignoire")], ["WC", *deux("wc")],
        ["Lave-linge au garage", *seul("lave_linge")], ["Paires de skis", *seul("skis")], ["Paires de chaussures au séchage", *seul("chaussures")], ["Vélos à l’abri", *seul("velos")],
        ["Places de voiture, cour comprise", *(fr(D.get("voitures", 0) + D.get("voitures_cour", 0)) for D in (a, b))], ["dont à l’abri", *seul("voitures")], ["Bornes de recharge", *seul("recharge")],
        ["Garage", *aires("garages")], ["Atelier de bricolage", *aires("atelier")], ["Local technique", *aires("technique")], ["Local vélos et skis, dans l’abri existant", *aires("ski")],
        ["Surface chauffée des logements", *aires("chaud")], ["Surface habitable au sens de la loi", *(fr(s["sol1"] + s["habitable2"] - MARCHES, 1) + " m²" for s in (s0, s1))], ["Garages, atelier et local technique", *aires("froid")]]))
    return T


def generer(R: dict, objs: list[dict], W) -> None:
    W("indicateurs", dict(reference="1.0.0", tableaux=comparer(R, objs)), "Comparaison avant / après. Avant : core/data/etat-initial.json ; après : usages déclarés dans le modèle et surfaces des pièces")


def markdown() -> str:
    """les trois tableaux de indicateurs.json"""
    T = json.load(open(RACINE + "/core/generated/indicateurs.json", encoding="utf-8"))["tableaux"]
    return "\n".join(f"| {t['titre']} | Avant | Après |\n|---|---|---|\n" + "".join("| " + " | ".join(l) + " |\n" for l in t["lignes"]) for t in T)


def document() -> tuple[str, str, str]:
    """le document coupé en trois : avant les tableaux, les tableaux, après"""
    s = open(DOCUMENT, encoding="utf-8").read()
    a, b = s.index(REPERES[0]) + len(REPERES[0]), s.index(REPERES[1])
    return s[:a], s[a:b], s[b:]


if __name__ == "__main__":
    if "--ecrit" in sys.argv:
        avant, _, apres = document()
        open(DOCUMENT, "w", encoding="utf-8", newline="\n").write(avant + markdown() + apres)
        print("tableau avant et après :", DOCUMENT)
    else:
        print(markdown())
