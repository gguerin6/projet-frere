"""Une image calculée montre-t-elle encore le modèle ? web.py n'emporte dans la visite que celles qui sont à jour, et dit ce qui a changé pour les autres.

core/lighting/releves.json garde, pour chaque image, une empreinte du fichier et l'état du modèle quand elle a été faite : pour chaque objet de l'étage, ses dimensions, sa
place, ses matières et ses lampes. Un objet compte comme changé s'il a bougé de plus de 2 cm : une géométrie refaite sur une autre machine, à peine différente, ne périme rien.
Une image dont l'empreinte n'est pas connue est neuve : on la croit faite avec le modèle du moment si elle est plus récente que core/geometry, et on la note. web.py le fait
à chaque assemblage, et la géométrie juste avant d'être remplacée (ecrire_geometrie) : les images de la nuit ne se périment pas quand une autre partie du modèle change.
Usage : python3 pipeline/releve.py     note les images neuves, et dit lesquelles ne montrent plus le modèle"""
import glob
import hashlib
import json
import os

import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FICHIER = RACINE + "/core/lighting/releves.json"
VOIT = dict(B="BC", C="CB")  # les combles se voient depuis le 2e, et l'inverse
ECART = 2  # centimètres


def etat(G: dict) -> dict:
    """état de chaque étage : {objet : [x0, y0, z0, x1, y1, z1 en centimètres, matières, puissance des lampes]}"""
    E = {z: {} for z in "GABCX"}
    base = [n.split("--")[0] for n in G["noms"]]
    for nom, o in G["obj"].items():
        z = nom[1:] if nom[0] == "A" else G["dyns"][nom[1:]]["zone"] if nom[1:] in G["dyns"] else nom[1]
        if z not in E:
            continue
        ob, P = o["ob"][o["tp"]], o["P"][o["T"]] + np.array(G["dyns"][nom[1:]]["pivot"] if nom[1:] in G["dyns"] else (0, 0, 0))
        a, b = P.min(1), P.max(1)
        for i in np.unique(ob):
            q = ob == i
            m = {o["mats"][k] for k in np.unique(o["mi"][o["tp"]][q])}
            e = E[z].setdefault(base[i], [*[9e9] * 3, *[-9e9] * 3, set(), 0.0])
            e[:6] = [*np.minimum(e[:3], a[q].min(0)), *np.maximum(e[3:6], b[q].max(0))]
            e[6] |= m
    for l in G["lights"]:
        for z in E:
            if l["objet"].split("--")[0] in E[z]:
                E[z][l["objet"].split("--")[0]][7] += float(l["power"])
    return {z: {k: [*(round(float(v) * 100) for v in e[:6]), " ".join(sorted(e[6])), round(e[7], 1)] for k, e in sorted(q.items())} for z, q in E.items()}


def changements(a: dict, b: dict) -> list:
    """objets ajoutés, retirés, déplacés ou changés de matière entre deux états d'un étage"""
    L = [f"+ {k}" for k in b if k not in a] + [f"- {k}" for k in a if k not in b]
    return L + [k for k in a if k in b and (max(abs(u - v) for u, v in zip(a[k][:6], b[k][:6])) > ECART or a[k][6:] != b[k][6:])]


class Releves:
    def __init__(self, G: dict) -> None:
        self.E, self.date = etat(G), os.path.getmtime(RACINE + "/core/geometry/geometrie.npz")
        self.J = json.load(open(FICHIER, encoding="utf-8")) if os.path.exists(FICHIER) else dict(images={}, etats={})
        self.cles = {z: hashlib.sha1(json.dumps(q).encode()).hexdigest()[:10] for z, q in self.E.items()}

    def juge(self, cle: str, z: str, f: str) -> list | None:
        """rien si l'image f est à jour, sinon la raison ; cle : son nom, z : étage d'où elle est prise"""
        with open(f, "rb") as h:
            e = hashlib.sha1(h.read()).hexdigest()[:10]
        n, vus = self.J["images"].get(cle), VOIT.get(z, z)
        if n and n[0] == e:
            return [c for v in vus for c in changements(self.J["etats"][n[1][v]], self.E[v])] or None
        if os.path.getmtime(f) < self.date:
            return ["faite avant la dernière géométrie"]
        self.J["images"][cle] = [e, {v: self.cles[v] for v in vus}]
        return None

    def enregistre(self) -> None:
        utiles = {c for n in self.J["images"].values() for c in n[1].values()}
        self.J["etats"].update({self.cles[z]: q for z, q in self.E.items()})
        J = dict(images=dict(sorted(self.J["images"].items())), etats={c: q for c, q in sorted(self.J["etats"].items()) if c in utiles})
        with open(FICHIER + ".neuf", "w", encoding="utf-8", newline="\n") as h:
            json.dump(J, h, ensure_ascii=False, separators=(",", ":"))
        os.replace(FICHIER + ".neuf", FICHIER)


def note_tout() -> dict:
    """relève toutes les images calculées ; rend celles qui sont périmées, avec la raison"""
    from sortie import lire_geometrie

    R, D = Releves(lire_geometrie()), RACINE + "/core/lighting/"
    Z = {q["id"]: q["zone"] for q in json.load(open(RACINE + "/core/data/tours.json", encoding="utf-8"))["points"]}
    F = {f[len(D) : -5]: f for f in sorted(glob.glob(D + "photos/*.webp") + glob.glob(D + "tours/**/*.webp", recursive=True)) if not f.endswith("-p.webp")}
    V = {k: R.juge(k, k[7] if k[:7] == "photos/" else Z.get(k.split("/")[-1], "X"), f) for k, f in F.items()}
    R.enregistre()
    return {k: v for k, v in V.items() if v}


if __name__ == "__main__":
    V = note_tout()
    for raison in dict.fromkeys(", ".join(v[:6]) for v in V.values()):
        print("ne montrent plus le modèle :", " ".join(k for k, v in V.items() if ", ".join(v[:6]) == raison), "(", raison, ")")
    print("images relevées ;", len(V), "à refaire")
