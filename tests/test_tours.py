"""Vues à 360 degrés (core/data/tours.json) : chaque point est à l'air libre, chaque trajet entre deux points passe par des portes et des sols, sans traverser ni mur ni meuble.
Même sol et mêmes obstacles que l'application, pour un marcheur de 12 cm de rayon : les trajets sont des lignes brisées, plus étroites que la marche libre."""
import io
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
from commun import R
sys.path.insert(0, R + "pipeline")
import cube360
from PIL import Image

RAYON, PAS = 0.12, 0.04
SITE = sys.argv[1].rstrip("/") + "/" if len(sys.argv) > 1 else R + "standalone/site/"
J = json.load(open(SITE + "maison.json", encoding="utf-8"))
D = json.load(open(R + "core/data/tours.json", encoding="utf-8"))
SOLS = [s for s in J["solids"] if isinstance(s, list)]


def hauteur(x, y, z):
    h = -9.0
    for f in J["floors"]:
        if f[0] <= x <= f[2] and f[1] <= y <= f[3]:
            q = f[4]
            if len(f) > 5:
                s = f[6] if len(f) > 6 else "x-"
                t = {"x-": (f[2] - x) / (f[2] - f[0]), "x+": (x - f[0]) / (f[2] - f[0]), "y+": (y - f[1]) / (f[3] - f[1]), "y-": (f[3] - y) / (f[3] - f[1])}[s]
                q += (f[5] - f[4]) * min(1, max(0, t))
            if h < q <= z + 0.45:
                h = q
    return h


def obstacle(x, y, z):
    return next((s for s in SOLS if x + RAYON > s[0] and x - RAYON < s[2] and y + RAYON > s[1] and y - RAYON < s[3] and s[4] < z + 1.5 and s[5] > z + 0.36), None)


fautes, Q, Z = [], {q["id"]: q for q in D["points"]}, {}
for k, q in Q.items():
    x, y = q["lieu"]
    haut = max((f[4] for f in J["floors"] if f[0] <= x <= f[2] and f[1] <= y <= f[3] and len(f) < 6), default=0) if q["zone"] == "X" else J["zh"][q["zone"]]
    Z[k] = hauteur(x, y, haut + 0.1)
    if Z[k] < -5 or obstacle(x, y, Z[k]):
        fautes.append(f"{k} : point pris dans un obstacle {obstacle(x, y, Z[k])}")
for p in D["passages"]:
    for a, b, par in ((p["de"], p["a"], p["par"]), (p["a"], p["de"], p["par"][::-1])):
        z, L = Z[a], [Q[a]["lieu"], *par, Q[b]["lieu"]]
        for (u, v), (s, t) in zip(L, L[1:]):
            n = max(1, math.ceil(math.hypot(s - u, t - v) / PAS))
            for i in range(n + 1):
                x, y = u + (s - u) * i / n, v + (t - v) * i / n
                h = hauteur(x, y, z)
                if h < z - 0.9:
                    fautes.append(f"{a} > {b} : vide en ({x:.2f}, {y:.2f}, {z:.2f})")
                    break
                z = h
                o = obstacle(x, y, z)
                if o:
                    fautes.append(f"{a} > {b} : obstacle en ({x:.2f}, {y:.2f}, {z:.2f}) {o[:6]}")
                    break
        if abs(z - Z[b]) > 0.05:
            fautes.append(f"{a} > {b} : arrivée à {z:.2f} m au lieu de {Z[b]:.2f}")
vus, L = {next(iter(Q))}, 1
while L:
    n = {b for p in D["passages"] for a, b in ((p["de"], p["a"]), (p["a"], p["de"])) if a in vus} - vus
    vus |= n
    L = len(n)
if set(Q) - vus:
    fautes.append(f"points sans passage depuis les autres : {sorted(set(Q) - vus)}")
# fichiers : six images carrées de même taille bout à bout, puis la force de l'étalement des teintes ; la version légère suit la vue entière (pipeline/cube360.py)
n = 0
for f in [f"tours/{k}" for k in J["tours"]["points"]] + [f"tours/{d}/{k}" for d in ("soir", "hiver", "soir-hiver") for k in J["tours"].get(d, [])]:
    formes = []
    for e in ("", "-l"):
        L, force = cube360.decoupe(f"{SITE}{f}{e}.webp")
        t = {Image.open(io.BytesIO(b)).size for b in L}
        n += len(L)
        if len(L) != 6 or len(t) != 1 or len(set(*t)) != 1 or not force >= 0:
            fautes.append(f"{f}{e}.webp : {len(L)} images de {sorted(t)}")
        formes.append(force)
    if formes[0] != formes[1]:
        fautes.append(f"{f} : teintes étalées de {formes[0]} dans la vue entière, de {formes[1]} dans la version légère")
print("\n".join(fautes) if fautes else f"{len(Q)} vues à 360 degrés, {len(D['passages'])} passages libres dans les deux sens, {n} faces en ordre")
sys.exit(bool(fautes))
