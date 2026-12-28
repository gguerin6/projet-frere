"""Lumière d'une seule pièce, après une modification qui ne touche qu'elle.
Usage : python3 pipeline/bake_piece.py G 0.45,4.05,4.35,6.6 72 256 32 ; python3 pipeline/bake.py G 72 256 32 --metaux --affine (ses métaux) ;
puis python3 pipeline/lumiere.py G
(zone, emprise x0,y0,x1,y1 en mètres, mêmes échantillons que bake.py)
Les faces de la pièce sont recalculées avec toutes les lumières de la maison ; le reste est repris du dernier calcul complet de la zone
(.cache/bk). La modification ne doit changer ni le nombre de sommets, ni la taille des faces planes : déplacer un objet convient."""
import os
import shutil
import sys
import time

ZONE, (X0, Y0, X1, Y1) = sys.argv[1], (float(v) for v in sys.argv[2].split(","))
SPP, VS, SOL = (int(v) for v in (sys.argv[3:6] or (72, 256, 32)))
sys.argv = [sys.argv[0], "", "0", "0", "0"]  # bake.py fournit la scène et ses fonctions, sans rien calculer
from bake import *  # noqa: E402,F403

import bmesh  # noqa: E402


def coins(me: object, quoi: str) -> np.ndarray:
    """normales ou couleurs des coins de faces"""
    n = 3 if quoi == "normales" else 4
    a = np.empty(len(me.loops) * n, "f4")
    (me.corner_normals.foreach_get("vector", a) if quoi == "normales" else me.color_attributes["L"].data.foreach_get("color", a))
    return a.reshape(-1, n)[:, :3]


def scinde(o: object) -> np.ndarray:
    """l'objet ne garde que les faces de la pièce, une copie garde les autres pour les ombres et les rebonds ; renvoie le rang d'origine des coins gardés"""
    me = o.data
    me.attributes.new("coin", "INT", "CORNER").data.foreach_set("value", np.arange(len(me.loops), dtype="i4"))
    avant, c = coins(me, "normales").copy(), np.empty(len(me.polygons) * 3, "f4")
    me.polygons.foreach_get("center", c)
    c = c.reshape(-1, 3)
    dedans = (c[:, 0] > X0) & (c[:, 0] < X1) & (c[:, 1] > Y0) & (c[:, 1] < Y1)
    reste = o.copy()
    reste.data = me.copy()
    sc.collection.objects.link(reste)
    for q, garde in ((o, dedans), (reste, ~dedans)):
        bm = bmesh.new()
        bm.from_mesh(q.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if not garde[f.index]], context="FACES")
        bm.to_mesh(q.data)
        bm.free()
    i = np.empty(len(me.loops), "i4")
    me.attributes["coin"].data.foreach_get("value", i)
    part = (np.abs(coins(me, "normales") - avant[i]).max(1) > 0.02).mean() if len(i) else 0  # seulement au droit des coupes, dans l'épaisseur des murs
    assert part < 0.03, f"{o.name} : normales modifiées par la découpe ({part:.1%} des coins)"
    print(f"{o.name} : {dedans.sum()} faces sur {len(dedans)}, normales retouchées {part:.2%}", flush=True)
    return i


def garde(f: str) -> np.ndarray:
    """dernier calcul complet, mis de côté avant d'être complété"""
    os.makedirs(BK + "avant", exist_ok=True)
    shutil.copy(BK + f, BK + "avant/" + f)
    return np.load(BK + f)


def carte(suites: list) -> None:
    """recalcule les points de la pièce dans la carte de la zone"""
    vieux = {q[0]: garde(f"L{ZONE}.{q[0]}.npy") for q in suites}
    cartes(ZONE, suites)
    for suf, v in vieux.items():
        n = np.load(BK + f"L{ZONE}.{suf}.npy")
        m = n[..., 3] > 0
        v[m] = n[m]
        np.save(BK + f"L{ZONE}.{suf}.npy", v)
        print(f"carte {suf} : {m.mean():.1%} de la carte refaite", flush=True)


def sommets(suf: str, n: int) -> None:
    """recalcule la lumière des objets de la pièce, portes comprises"""
    for k, (o, i) in OBJETS.items():
        v = garde(f"D{k}{suf}.npy")
        sel(o)
        ca = o.data.color_attributes.get("L") or o.data.color_attributes.new("L", "FLOAT_COLOR", "CORNER")
        o.data.color_attributes.active_color = ca
        C.samples = n
        bpy.ops.object.bake(type="DIFFUSE", target="VERTEX_COLORS")
        v[i] = coins(o.data, "couleurs")
        np.save(BK + f"D{k}{suf}.npy", v)


t = time.time()
scinde(ARCH[ZONE][0])
OBJETS = {}
for k, o in DENSE.items():
    if k in dyns:
        p = o.matrix_world @ (sum((V(q) for q in o.bound_box), V()) / 8)
        if dyns[k]["zone"] == ZONE and X0 - 0.1 < p.x < X1 + 0.1 and Y0 - 0.1 < p.y < Y1 + 0.1:
            OBJETS[k] = o, np.arange(len(o.data.loops))
    elif k[0] == ZONE:
        i = scinde(o)
        if len(i):
            OBJETS[k] = o, i
print("objets :", {k: len(i) for k, (_, i) in OBJETS.items()}, f"préparation {time.time() - t:.0f} s", flush=True)
if SPP:
    carte([(i, SPP // 2, i) for i in (1, 2)])
    print(f"cartes {time.time() - t:.0f} s", flush=True)
if VS:
    sommets("", VS)
    print(f"objets {time.time() - t:.0f} s", flush=True)
if SOL:
    soleil_seul(True)
    carte([("s", SOL, 3)])
    sommets(".s", SOL * 2)
print(f"PIECE {ZONE} {time.time() - t:.0f} s", flush=True)
