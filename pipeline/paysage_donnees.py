"""Données du paysage réel : relief, forêts, bâtiments et routes autour de la maison, par les services publics de l'IGN (Licence Ouverte 2.0).

Une seule requête par version des données : le résultat est enregistré dans assets/paysage/donnees.npz, puis dessiné hors ligne par
pipeline/paysage.py. Seules des coordonnées sont envoyées. Usage : python pipeline/paysage_donnees.py (connexion nécessaire, 2 minutes)
Ce qui entoure la maison à moins de 115 m est aussi écrit dans core/data/environs.json, pour le modèle 3D ; --environs : seulement cela, sans connexion.
"""
import datetime
import json
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import cv2
import numpy as np

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = json.load(open(R + "/core/data/building.json", encoding="utf-8"))["georeference"]
E0, N0, ROT = GEO["origine_est"], GEO["origine_nord"], math.radians(GEO["rotation_deg"])
CX, CY = 5.0, 3.5  # centre de la maison, repère de la maison
PRES, PAS = 320.0, 4.0  # grille fine : demi-côté et maille
AZ = 800  # azimuts de la grille polaire
RAYONS = np.concatenate([250 * 1.025 ** np.arange(113), np.arange(4150, 14000, 100), np.arange(14000, 26001, 300)])
LOT = 2000  # points par requête
ALTI = "https://data.geopf.fr/altimetrie/1.0/calcul/alti/rest/elevation.json"
WFS = "https://data.geopf.fr/wfs/ows?"
# essence dominante, d'après la BD Forêt V2 : 1 conifères sombres, 2 mélèzes, 3 pins, 4 feuillus et mélanges ; +8 si la forêt est ouverte ; 7 lande
ESSENCES = {"mélèze": 2, "pin": 3, "sapin": 1, "épicéa": 1, "douglas": 1, "conifères": 1, "feuillus": 4, "hêtre": 4, "chêne": 4, "châtaignier": 4, "mixte": 4}


def l93(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """repère de la maison → Lambert 93"""
    c, s = math.cos(ROT), math.sin(ROT)
    return E0 + x * c - y * s, N0 + x * s + y * c


def maison(e: np.ndarray, n: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Lambert 93 → repère de la maison"""
    c, s, e, n = math.cos(ROT), math.sin(ROT), np.asarray(e) - E0, np.asarray(n) - N0
    return e * c + n * s, -e * s + n * c


def wgs(e: np.ndarray, n: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Lambert 93 → longitude, latitude (degrés)"""
    ex, q, c, xs, ys = 0.0818191910428158, 0.7256077650532670, 11754255.426096, 700000.0, 12655612.049876
    iso = -np.log(np.hypot(e - xs, n - ys) / c) / q
    phi = 2 * np.arctan(np.exp(iso)) - np.pi / 2
    for _ in range(12):
        s = ex * np.sin(phi)
        phi = 2 * np.arctan(((1 + s) / (1 - s)) ** (ex / 2) * np.exp(iso)) - np.pi / 2
    return np.degrees(np.radians(3) + np.arctan((e - xs) / (ys - n)) / q), np.degrees(phi)


def requete(u: str, corps: dict | None = None) -> dict:
    h = {"User-Agent": "python-client", "Content-Type": "application/json"}
    for essai in range(6):  # le service répond parfois « indisponible » quelques secondes
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=h, data=json.dumps(corps).encode() if corps else None), timeout=90) as f:
                return json.load(f)
        except (urllib.error.URLError, TimeoutError) as e:
            print("nouvel essai", essai + 1, e, flush=True)
            time.sleep(4 * (essai + 1))
    raise SystemExit("service de l'IGN indisponible, à relancer plus tard")


def altitudes(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    lon, lat = wgs(*l93(x.ravel(), y.ravel()))
    z = []
    for i in range(0, len(lon), LOT):
        d = requete(ALTI, dict(lon="|".join(f"{v:.6f}" for v in lon[i : i + LOT]), lat="|".join(f"{v:.6f}" for v in lat[i : i + LOT]), resource="ign_rge_alti_wld", delimiter="|", indent="false", measures="false", zonly="true"))
        z += d["elevations"]
        time.sleep(0.2)
    return np.array(z, "f4").reshape(x.shape)


def objets(couche: str, rayon: float) -> list[dict]:
    L: list[dict] = []
    while True:
        d = requete(WFS + urllib.parse.urlencode(dict(SERVICE="WFS", VERSION="2.0.0", REQUEST="GetFeature", TYPENAMES=couche, SRSNAME="EPSG:2154", OUTPUTFORMAT="application/json", COUNT="1000", STARTINDEX=str(len(L)), BBOX=f"{E0-rayon},{N0-rayon},{E0+rayon},{N0+rayon},EPSG:2154")))
        L += d["features"]
        if len(d["features"]) < 1000:
            return L


def anneaux(g: dict) -> list[list[np.ndarray]]:
    """polygones d'une géométrie, en repère de la maison : [[contour, trou, …], …]"""
    P = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    return [[np.stack(maison(*np.array(a, float)[:, :2].T), 1) for a in p] for p in P]


def raster(L: list, demi: float, pas: float) -> np.ndarray:
    """carte de codes (y vers le nord) : les derniers éléments recouvrent les premiers"""
    n = round(2 * demi / pas)
    out = np.zeros((n, n), "u1")
    for code, polys in L:
        for p in polys:
            q = [np.round((a + demi) / pas * 16).astype(np.int32) for a in p]
            if q[0].max() < 0 or q[0].min() > n * 16:
                continue
            m = np.zeros((n, n), "u1") if len(q) > 1 else None
            if m is None:
                cv2.fillPoly(out, q, int(code), shift=4)
            else:  # contour percé
                cv2.fillPoly(m, q, 1, shift=4)
                out[m > 0] = code
    return out


def essence(p: dict) -> int:
    t = (p.get("tfv") or p.get("nature") or "").lower()
    if "lande" in t:
        return 7
    if "herbac" in t:
        return 0
    k = next((v for m, v in ESSENCES.items() if m in (p.get("essence") or "").lower()), None) or next((v for m, v in ESSENCES.items() if m in t), 4)
    return k + (8 if "ouverte" in t else 0)


def main() -> None:
    n = round(2 * PRES / PAS) + 1
    g = np.linspace(-PRES, PRES, n)
    X, Y = np.meshgrid(CX + g, CY + g)
    pres = altitudes(X, Y)
    a = 2 * np.pi * np.arange(AZ) / AZ
    loin = altitudes(CX + RAYONS[:, None] * np.cos(a), CY + RAYONS[:, None] * np.sin(a))
    print("relief", pres.shape, loin.shape, float(loin.min()), float(loin.max()))
    foret = [(essence(o["properties"]), anneaux(o["geometry"])) for o in objets("LANDCOVER.FORESTINVENTORY.V2:formation_vegetale", 12000)]
    foret = [f for f in foret if f[0]]
    loin_v = raster(foret, 12000, 15.0)
    veg = [(o["properties"].get("nature") or "", anneaux(o["geometry"])) for o in objets("BDTOPO_V3:zone_de_vegetation", 1800)]
    pres_v = raster(foret, 1800, 2.0)
    # la BD TOPO dessine plus finement haies et bosquets : elle décide de la présence d'arbres, la BD Forêt de l'essence
    bois = raster([(1 if "ouverte" not in k.lower() else 2, p) for k, p in veg if "lande" not in k.lower()], 1800, 2.0)
    pres_v = np.where(bois == 0, np.where(pres_v == 7, 7, 0), np.where((pres_v > 0) & (pres_v != 7), pres_v, np.where(bois == 2, 10, 2))).astype("u1")
    print("forêt", len(foret), "végétation", len(veg), sorted({k for k, _ in veg}))
    bat = []
    for o in objets("BDTOPO_V3:batiment", 1500):
        p = o["properties"]
        for q in anneaux(o["geometry"]):
            bat.append(dict(c=np.round(q[0], 2).tolist(), sol=p.get("altitude_minimale_sol"), bas=p.get("altitude_minimale_toit"), haut=p.get("altitude_maximale_toit"), h=p.get("hauteur"), leger=bool(p.get("construction_legere"))))
    voies = []
    for o in objets("BDTOPO_V3:troncon_de_route", 2000):
        p, c = o["properties"], o["geometry"]["coordinates"]
        for q in [c] if o["geometry"]["type"] == "LineString" else c:
            voies.append(dict(l=p.get("largeur_de_chaussee") or 0, n=p.get("nature"), p=np.round(np.stack(maison(*np.array(q, float)[:, :2].T), 1), 1).tolist()))
    print("bâtiments", len(bat), "voies", len(voies), sorted({v["n"] for v in voies}))
    fiche = dict(source="IGN, Géoplateforme : RGE ALTI, BD Forêt V2, BD TOPO V3", licence="Licence Ouverte 2.0 (Etalab)", date=datetime.date.today().isoformat())
    os.makedirs(R + "/assets/paysage", exist_ok=True)
    np.savez_compressed(R + "/assets/paysage/donnees.npz", pres=pres.astype("f4"), loin=loin.astype("f4"), rayons=RAYONS, pres_v=pres_v, loin_v=loin_v, bati=json.dumps(bat), voies=json.dumps(voies, ensure_ascii=False), fiche=json.dumps(fiche, ensure_ascii=False))
    print("assets/paysage/donnees.npz", os.path.getsize(R + "/assets/paysage/donnees.npz") >> 10, "Ko")


def environs() -> None:
    """extrait de donnees.npz : relief, routes et maisons à moins de 115 m, en repère de la maison (altitudes au-dessus du sol du garage)"""
    D, S = np.load(R + "/assets/paysage/donnees.npz"), GEO["origine_altitude"]
    demi = 124.0
    k = np.abs(np.linspace(-PRES, PRES, D["pres"].shape[0])) <= demi
    ab = json.load(open(R + "/core/data/building.json", encoding="utf-8"))["abords"]
    connus = [np.array(v["contour"], "f4") for v in ab["voisins"] + ab["voisins_nord"]] + [np.array([(0, 0), (15.3, 0), (15.3, 7), (0, 7)], "f4")]
    B = []
    for b in json.loads(str(D["bati"])):
        r = cv2.minAreaRect(np.array(b["c"], "f4"))
        (cx, cy), (w, h), _ = r
        if max(abs(cx - CX), abs(cy - CY)) > 112 or min(w, h) < 2.2:
            continue
        q = cv2.boxPoints(r)
        if any(cv2.intersectConvexConvex(q, cv2.convexHull(c)[:, 0])[0] > 0.12 * w * h for c in connus):
            continue  # déjà décrit dans building.json, d'après les vues de rue
        sol = b["sol"] - S if b["sol"] else None
        B.append(dict(contour=np.round(q, 1).tolist(), sol_z=sol and round(sol, 1), egout_z=b["bas"] and round(b["bas"] - S, 1), faitage_z=b["haut"] and round(b["haut"] - S, 1), hauteur=b["h"], leger=b["leger"]))
    V = [v for v in json.loads(str(D["voies"])) if (np.abs(np.array(v["p"]) - (CX, CY)).max(1) < 118).any()]
    z = D["pres"][np.ix_(k, k)] - S
    out = dict(_doc="Généré par pipeline/paysage_donnees.py --environs, ne pas modifier. Relief, maisons et routes autour de la maison, en repère de la maison ; altitudes au-dessus du sol du garage.",
               **json.loads(str(D["fiche"])), relief=dict(x0=CX - demi, y0=CY - demi, pas=PAS, z=np.round(z, 2).tolist()), batiments=B, voies=[dict(nature=v["n"], largeur=v["l"], points=v["p"]) for v in V])
    with open(R + "/core/data/environs.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("core/data/environs.json", os.path.getsize(R + "/core/data/environs.json") >> 10, "Ko", len(B), "maisons", len(V), "routes", z.shape)


if __name__ == "__main__":
    if "--environs" not in sys.argv:
        main()
    environs()
