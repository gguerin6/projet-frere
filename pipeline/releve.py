"""Une image calculée montre-t-elle encore le modèle ? web.py n'emporte dans la visite que celles qui sont à jour, et dit ce qui a changé pour les autres.

core/lighting/releves.json garde, pour chaque image, une empreinte du fichier et l'état du modèle quand elle a été faite : pour chaque objet de l'étage, ses dimensions, sa
place, ses matières et ses lampes. Un objet compte comme changé s'il a bougé de plus de 2 cm : une géométrie refaite sur une autre machine, à peine différente, ne périme rien.
Un objet changé qui ne se voit pas de l'endroit où l'image est prise, ni droit devant, ni par une porte ouverte, ni dans un miroir, n'y change rien non plus (Regard) : une
porte de douche ne périme pas la photo du salon. Sauf si ses lampes ont changé : leur lumière va plus loin que le regard.
Une image dont l'empreinte n'est pas connue est neuve : on la croit faite avec le modèle du moment si elle est plus récente que core/geometry, et on la note. web.py le fait
à chaque assemblage, et la géométrie juste avant d'être remplacée (ecrire_geometrie) : les images de la nuit ne se périment pas quand une autre partie du modèle change.
Usage : python3 pipeline/releve.py     note les images neuves, et dit lesquelles ne montrent plus le modèle"""
import glob
import hashlib
import json
import math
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


class Regard:
    """ce que l'on voit d'un point de la maison, portes dans leur position habituelle ; les vitres laissent passer le regard, dépolies comprises : dans le doute, l'image est à refaire"""

    def __init__(self, G: dict) -> None:
        import bpy  # noqa: F401  (donne mathutils)
        from mathutils.bvhtree import BVHTree

        self.noms = [n.split("--")[0] for n in G["noms"]]
        P, T, O, n = [], [], [], 0
        for nom, o in G["obj"].items():
            if nom[1:2] == "N" or nom == "AN":
                continue
            p, d = o["P"].astype("f8"), G["dyns"].get(nom[1:])
            if d:
                if d["open"]:
                    a = np.radians(d["ang"])
                    p = np.c_[p[:, 0] * np.cos(a) - p[:, 1] * np.sin(a), p[:, 0] * np.sin(a) + p[:, 1] * np.cos(a), p[:, 2]]
                    p[:, :2] += (d.get("glisse") or (0, 0))[:2]
                p = p + np.array(d["pivot"])
            P.append(p)
            T.append(o["T"].reshape(-1, 3) + n)
            O.append(o["ob"][o["tp"]])
            n += len(p)
        self.P, self.T, self.O = np.concatenate(P), np.concatenate(T), np.concatenate(O)
        self.arbre = BVHTree.FromPolygons(self.P.tolist(), self.T.tolist(), all_triangles=True)
        self.miroirs = [np.array(q["P"], float) for q in G["specials"] if q["kind"] == "mirror"]

    def points(self, objet: str, boite: list | None) -> np.ndarray:
        """points répartis sur un objet, ou sur la boîte qu'il occupait s'il n'est plus là"""
        r, i = np.random.default_rng(1798), np.flatnonzero(np.isin(self.O, [k for k, n in enumerate(self.noms) if n == objet]))
        if len(i):
            t = self.P[self.T[i]]
            aire = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) + 1e-9
            t = t[r.choice(len(t), 700, p=aire / aire.sum())]
            w = r.dirichlet((1, 1, 1), 700)
            return np.einsum("ij,ijk->ik", w, t)
        a, b = np.array(boite[:3]) / 100, np.array(boite[3:6]) / 100
        return a + (b - a) * r.random((700, 3))

    def libre(self, a: np.ndarray, b: np.ndarray) -> bool:
        """rien entre a et b, à deux centimètres près du but"""
        d = b - a
        n = float(np.linalg.norm(d))
        return n < 0.03 or self.arbre.ray_cast(a.tolist(), (d / n).tolist(), n - 0.02)[0] is None

    def voit(self, oeil: np.ndarray, vers: tuple | None, objet: str, boite: list | None) -> bool:
        """vers : direction et demi-largeur du champ, en radians ; rien pour une vue à 360 degrés"""
        Q = self.points(objet, boite)

        def cadre(q: np.ndarray) -> bool:
            return vers is None or abs((np.arctan2(q[1] - oeil[1], q[0] - oeil[0]) - vers[0] + np.pi) % (2 * np.pi) - np.pi) < vers[1]

        if any(cadre(q) and self.libre(oeil, q) for q in Q):
            return True
        for m in self.miroirs:
            u, v = m[1] - m[0], m[3] - m[0]
            n = np.cross(u, v)
            n /= np.linalg.norm(n)
            h = float((oeil - m[0]) @ n)
            if abs(h) > 7:
                continue
            e = oeil - 2 * h * n  # l'œil de l'autre côté du miroir
            for q in Q:
                k = float((q - m[0]) @ n)
                if k * h <= 0:
                    continue
                c = e + (q - e) * (h / (h + k))
                s, t = (c - m[0]) @ u / (u @ u), (c - m[0]) @ v / (v @ v)
                if 0 <= s <= 1 and 0 <= t <= 1 and cadre(c) and self.libre(oeil, c + n * np.sign(h) * 0.03) and self.libre(c + n * np.sign(h) * 0.03, q):
                    return True
        return False


def yeux(G: dict) -> dict:
    """d'où chaque image est prise, et vers où"""
    Y = {}
    for z, L in G["VIEWS"].items():
        for i, v in enumerate(L):
            p, q, k = v[1], v[2], v[3] if len(v) > 3 and v[3] else {}
            large = math.atan(math.tan(math.radians(k.get("champ", 75) / 2)) * 16 / 9) + 0.06  # champ vertical, images en 16/9 ; un peu de marge
            Y[f"photos/{z}{i}"] = np.array([p[0], p[1], G["ZH"][z] + p[2] + k.get("oeil", 1.62)]), (math.atan2(q[1] - p[1], q[0] - p[0]), large)
    for d in ("", "soir/", "hiver/", "soir-hiver/"):
        f = RACINE + f"/core/lighting/tours/{d}tours.json"
        if os.path.exists(f):
            Y.update({f"tours/{d}{k}": (np.array(v[:3], float), None) for k, v in json.load(open(f, encoding="utf-8")).items()})
    return Y


class Releves:
    def __init__(self, G: dict) -> None:
        self.G, self.regard, self.yeux = G, None, yeux(G)
        self.E, self.date = etat(G), os.path.getmtime(RACINE + "/core/geometry/geometrie.npz")
        self.J = json.load(open(FICHIER, encoding="utf-8")) if os.path.exists(FICHIER) else dict(images={}, etats={})
        self.cles = {z: hashlib.sha1(json.dumps(q).encode()).hexdigest()[:10] for z, q in self.E.items()}

    def juge(self, cle: str, z: str, f: str) -> list | None:
        """rien si l'image f est à jour, sinon la raison ; cle : son nom, z : étage d'où elle est prise"""
        with open(f, "rb") as h:
            e = hashlib.sha1(h.read()).hexdigest()[:10]
        n, vus = self.J["images"].get(cle), VOIT.get(z, z)
        if n and n[0] == e:
            L = []
            for v in vus:
                avant = self.J["etats"][n[1][v]]
                L += [c for c in changements(avant, self.E[v]) if self.se_voit(cle, c.lstrip("+- "), avant, self.E[v])]
            if L:
                return L
            self.J["images"][cle] = [e, {v: self.cles[v] for v in vus}]
            return None
        if os.path.getmtime(f) < self.date:
            return ["faite avant la dernière géométrie"]
        self.J["images"][cle] = [e, {v: self.cles[v] for v in vus}]
        return None

    def se_voit(self, cle: str, objet: str, avant: dict, apres: dict) -> bool:
        a, b = avant.get(objet), apres.get(objet)
        if cle not in self.yeux or (a or [0])[-1] != (b or [0])[-1]:  # lampes changées, ou apparues, ou retirées
            return True
        try:
            self.regard = self.regard or Regard(self.G)
        except ImportError:
            return True
        return self.regard.voit(*self.yeux[cle], objet, a)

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
