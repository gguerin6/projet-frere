"""Géométrie de l'application (pipeline/maillage.py) : relit chaque étage du site assemblé et le compare au modèle, coin de triangle par coin de triangle.
Positions : écart d'au plus un seizième de millimètre. Normales, coordonnées dans les cartes de lumière et lumière : identiques. Si Node est installé, la lecture
écrite dans app.js doit rendre exactement les mêmes nombres que celle d'ici."""
import json
import os
import shutil
import subprocess
import sys
import zlib

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/") + "/"
sys.path.insert(0, R + "pipeline")
import maillage  # noqa: E402
import meubles  # noqa: E402
import numpy as np  # noqa: E402
from sortie import lire_geometrie, lire_lumiere, lire_portes  # noqa: E402

SITE = sys.argv[1].rstrip("/") + "/" if len(sys.argv) > 1 else R + "standalone/site/"
J = json.load(open(SITE + "maison.json", encoding="utf-8"))
G = lire_geometrie()
CLASSE = maillage.classes(G["noms"], G["OBJ"], set(json.load(open(R + "core/data/building.json", encoding="utf-8"))["local_evolutif"]["fond"]))
assert J["pas"] == [maillage.PAS_P, maillage.PAS_U], "site assemblé avec une autre version de maillage.py : relancer pipeline/web.py"

lus, sommes = {}, {}
for z, g in J["geo"].items():
    b = zlib.decompress(open(SITE + g["f"].split("?")[0], "rb").read(), -15)
    assert len(b) == g["o"], f"{g['f']} : {len(b)} octets au lieu de {g['o']}"
    L = maillage.lit(b, g["parts"])
    lus.update({(p["z"], p["g"], p["q"], p["m"], "v" in p): r for p, r in zip(g["parts"], L)})  # v : lot éclairé par une carte
    sommes[z] = [int(sum(np.abs(np.round(r["P"] * maillage.PAS_P)).sum() for r in L)), *(int(sum(np.asarray(r.get(a, 0)).astype("i8").sum() for r in L)) for a in ("N", "V", "l", "l2", "I"))]

n, dp, du, fautes = 0, 0.0, 0.0, []
for z, f, c in maillage.lots(G, lire_lumiere(G, facultatif="N"), lire_portes(G), CLASSE, "" if "N" in J["geo"] else "N", meubles.pretes(G)):  # sans la neige si sa lumière est périmée
    cle = (f["z"], f["g"], f["q"], f["m"], "V" in c)
    r = lus.pop(cle, None)
    if r is None or len(r["I"]) != len(c["P"]) or set(c) != set(r) - {"I"}:
        fautes.append(f"{cle} : absent ou de forme différente")
        continue
    v = {k: r[k][r["I"]] for k in c}
    n += len(r["I"])
    dp = max(dp, float(np.abs(v["P"] - c["P"]).max()))
    if "U" in c:
        du = max(du, float(np.abs(v["U"] - c["U"]).max()))
    fautes += [f"{cle} : {k} différent" for k in ("N", "V", "l", "l2") if k in c and not (v[k] == c[k]).all()]
fautes += [f"{k} : en trop dans le site" for k in lus]
if dp > 0.51 / maillage.PAS_P or du > 0.51 / maillage.PAS_U:
    fautes.append(f"écart de {dp * 1000:.3f} mm ou de {du:.6f} motif")

if shutil.which("node") and not fautes:  # le lecteur de l'application, repris de son source
    s = open(R + "standalone/src/app.js", encoding="utf-8").read()
    js = s[s.index("// <lecture des maillages>") : s.index("// </lecture des maillages>")]
    prog = js + """
import fs from 'fs';import zlib from 'zlib';const S=process.argv[1],J=JSON.parse(fs.readFileSync(S+'maison.json')),O={};
for(const z in J.geo){const g=J.geo[z],t=[0,0,0,0,0,0],som=(a,q,f)=>{if(a)for(let i=0;i<a.length;i++)if(!(f==4&&i%4==3))t[q]+=q?a[i]:Math.abs(Math.round(a[i]*J.pas[0]))};
  for(const r of lisLots(new Uint8Array(zlib.inflateRawSync(fs.readFileSync(S+g.f.split('?')[0]))),g.parts,J.pas)){som(r.P,0);som(r.N,1,4);som(r.V,2);som(r.l,3,4);som(r.l2,4,4);som(r.I,5)}O[z]=t}
console.log(JSON.stringify(O));"""
    q = subprocess.run(["node", "--input-type=module", "-e", prog, SITE], capture_output=True, text=True)
    if q.returncode or json.loads(q.stdout) != sommes:
        fautes.append("app.js ne lit pas la géométrie comme maillage.py : " + (q.stderr.strip()[-300:] or q.stdout[:300]))
else:
    print("Node absent : lecture d'app.js non contrôlée") if not fautes else None

for x in fautes[:20]:
    print("FAUTE", x)
print(f"{len(J['geo'])} étages, {n} coins de triangles comparés au modèle : écart d'au plus {dp * 1000:.3f} mm, normales et lumière identiques" if not fautes else f"{len(fautes)} fautes")
sys.exit(bool(fautes))
