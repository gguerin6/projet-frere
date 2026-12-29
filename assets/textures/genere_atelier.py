"""Images dessinées pour l'atelier et le garage, sans source extérieure :
- boisdebout : bout d'une pièce de chêne, cernes en arcs tous les 2 à 4 mm, rayons et pores ; 30 cm de motif, un quart plus sombre que chene ;
- etiquettes : planche de 1 024 points, 100 points pour 6 cm : consigne et panneau d'extincteur, plaques de machine, étiquettes de bacs, repères de disjoncteurs.
  Ni marque ni nom. La place de chaque étiquette est dans etiquettes.json, lu par colle() (core/model/equipements.py) ;
- tapis : caoutchouc à pastilles de 25 mm tous les 35 mm ; 28 cm de motif.
Usage : python assets/textures/genere_atelier.py [boisdebout] [etiquettes] [tapis]   (toutes par défaut, une dizaine de secondes)
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter as flou

ICI = os.path.dirname(os.path.abspath(__file__))
l2s = lambda x: np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - 0.055)
POLICES = ("/usr/share/fonts/truetype/liberation/LiberationSans-%s.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf", "C:/Windows/Fonts/arial%s.ttf")


def police(t: int, gras: bool = True) -> ImageFont.FreeTypeFont:
    for f, (g, m) in zip(POLICES, (("Bold", "Regular"), ("-Bold", ""), ("bd", ""))):
        if os.path.exists(f % (g if gras else m)):
            return ImageFont.truetype(f % (g if gras else m), t)
    raise FileNotFoundError("aucune police sans empattement")


def garde(nom: str, couleur: np.ndarray, relief: np.ndarray | None = None, force: float = 1.0, q: int = 90) -> None:
    os.makedirs(f"{ICI}/{nom}", exist_ok=True)
    Image.fromarray(np.clip(couleur, 0, 255).astype("u1")).save(f"{ICI}/{nom}/Diffuse.jpg", quality=q, subsampling=0)
    if relief is not None:
        gx, gy = (np.roll(relief, -1, 1) - np.roll(relief, 1, 1)) * force, (np.roll(relief, -1, 0) - np.roll(relief, 1, 0)) * force
        v = np.stack([-gx, gy, np.ones_like(relief)], 2)
        v /= np.linalg.norm(v, axis=2, keepdims=True)
        Image.fromarray(((v * 0.5 + 0.5) * 255).astype("u1")).save(f"{ICI}/{nom}/nor_gl.jpg", quality=90)
    print(nom, "couleur moyenne", np.round(np.asarray(couleur, float).mean((0, 1))))


def boisdebout() -> None:
    """les cernes sont les courbes de niveau d'une hauteur ondulée : raccordables, et courbées différemment d'un endroit à l'autre"""
    n, rng = 1024, np.random.default_rng(21)
    y, x = np.mgrid[0:n, 0:n].astype("f4") / n
    b = lambda s: (lambda z: (z - z.mean()) / z.std())(flou(rng.standard_normal((n, n)).astype("f4"), s, mode="wrap"))
    h = y + 0.17 * np.cos(2 * np.pi * x) + 0.05 * np.cos(4 * np.pi * x + 1.3) + 0.004 * b(26)  # en motifs de 30 cm
    N = 96  # cernes sur 30 cm, 3 mm en moyenne
    e = np.exp(0.30 * rng.standard_normal(N))
    p = np.r_[0, np.cumsum(e)] / e.sum()
    f = h % 1
    i = np.clip(np.searchsorted(p, f.ravel(), side="right") - 1, 0, N - 1).reshape(f.shape)
    t = (f - p[i]) / (p[i + 1] - p[i])  # 0 au printemps, 1 à la fin de l'été
    ton = (rng.normal(0, 0.10, N))[i]
    d = 0.17 * np.exp(-(((t - 0.10) % 1) / 0.13) ** 2) - 0.10 * t + ton * 0.6  # bois de printemps poreux, donc sombre
    pores = flou((rng.random((n, n)) < 0.10 * np.exp(-(((t - 0.08) / 0.12) ** 2)) + 0.006).astype("f4"), 0.75, mode="wrap")  # points de 0,25 mm, serrés au printemps
    gy, gx = np.gradient(h)
    u = x * n + np.arctan2(gx, gy) * 160  # rayons médullaires : traits clairs qui coupent les cernes
    ray = flou(rng.standard_normal(4096).astype("f4"), 1.1)
    ray = np.interp((u * 1.6) % 4096, np.arange(4096), ray)
    d = d + 1.1 * pores - 0.055 * np.clip(ray * 2.2, 0, 2) + 0.030 * b(1.0) + 0.045 * b(60)
    c = np.exp(-(d[..., None]) * np.array((0.80, 1.0, 1.24)))
    c = c / c.mean((0, 1)) * np.array((0.3596, 0.2115, 0.0984)) * np.exp(-0.29 * np.array((0.80, 1.0, 1.24)))
    garde("projet_boisdebout", l2s(c) * 255)


def etiquettes() -> None:
    im = Image.new("RGB", (1024, 1024), (236, 234, 226))
    d, P = ImageDraw.Draw(im), {}
    noir, rouge, bleu, bl = (32, 32, 34), (176, 34, 30), (24, 76, 140), (248, 248, 246)

    def place(nom: str, x: int, y: int, w: int, h: int, fond: tuple) -> tuple:
        P[nom] = (x, y, x + w, y + h)
        d.rectangle((x - 2, y - 2, x + w + 1, y + h + 1), fill=fond)
        return x, y, w, h

    def centre(s: str, x: float, y: float, w: float, t: int, c: tuple, gras: bool = True) -> None:
        f = police(t, gras)
        while f.getlength(s) > w - 6 and t > 8:
            t -= 1
            f = police(t, gras)
        d.text((x + w / 2, y), s, font=f, fill=c, anchor="mm")

    # extincteur : consigne, et panneau posé au-dessus
    x, y, w, h = place("consigne", 8, 8, 200, 290, (240, 239, 234))
    d.rectangle((x, y, x + w, y + 52), fill=rouge)
    centre("EXTINCTEUR", x, y + 27, w, 27, bl)
    centre("Poudre ABC 6 kg", x, y + 70, w, 17, noir)
    for i, (a, b) in enumerate((("Tirer la goupille", "vers soi"), ("Appuyer d'un coup", "sur la poignée"), ("Viser le bas", "des flammes"))):
        q = y + 92 + i * 50
        d.ellipse((x + 10, q, x + 42, q + 32), fill=rouge)
        d.text((x + 26, q + 16), str(i + 1), font=police(21), fill=bl, anchor="mm")
        d.text((x + 52, q + 9), a, font=police(15), fill=noir, anchor="lm")
        d.text((x + 52, q + 25), b, font=police(15, False), fill=noir, anchor="lm")
    d.line((x + 8, y + 246, x + w - 8, y + 246), fill=(150, 150, 146))
    centre("À faire contrôler chaque année", x, y + 262, w, 13, noir, False)
    centre("Feux A, B et C", x, y + 278, w, 13, noir, False)
    x, y, w, h = place("panneau", 224, 8, 200, 200, rouge)
    d.rounded_rectangle((x + 70, y + 62, x + 118, y + 172), 14, fill=bl)
    d.polygon([(x + 78, y + 66), (x + 110, y + 66), (x + 102, y + 46), (x + 86, y + 46)], fill=bl)
    d.line((x + 82, y + 40, x + 128, y + 30), fill=bl, width=8)
    d.arc((x + 96, y + 34, x + 152, y + 130), 250, 60, fill=bl, width=7)
    d.polygon([(x + 128, y + 112), (x + 152, y + 126), (x + 138, y + 152), (x + 118, y + 138)], fill=bl)
    # plaques de machine : tôle grise gravée ; aucune caractéristique inventée, seulement la tension et des consignes
    for i, (nom, T) in enumerate({"fraiseuse": ("FRAISEUSE", "380 V  triphasé", "Couper avant de régler", "Porter des lunettes"), "perceuse": ("PERCEUSE", "230 V", "Serrer la pièce", "Pas de gants"), "tour": ("TOUR À BOIS", "230 V", "Régler à l'arrêt", "Porter un écran"), "touret": ("TOURET", "230 V", "Porter des lunettes", "Pas de gants")}.items()):
        x, y, w, h = place(nom, 440 + (i % 2) * 290, 8 + (i // 2) * 150, 270, 132, (168, 169, 168))
        d.rectangle((x + 6, y + 6, x + w - 7, y + h - 7), outline=(70, 70, 72), width=2)
        for a, b in ((14, 14), (w - 15, 14), (14, h - 15), (w - 15, h - 15)):
            d.ellipse((x + a - 5, y + b - 5, x + a + 5, y + b + 5), fill=(96, 96, 98))
        centre(T[0], x + 20, y + 28, w - 40, 21, noir)
        for j, s in enumerate(T[1:]):
            d.line((x + 26, y + 60 + 26 * j, x + w - 26, y + 60 + 26 * j), fill=(110, 110, 112))
            centre(s, x + 20, y + 50 + 26 * j, w - 40, 16, noir, False)
    # vitesses de la perceuse
    x, y, w, h = place("vitesses", 224, 224, 200, 150, (238, 236, 228))
    centre("VITESSES  tr/min", x, y + 16, w, 17, noir)
    for j, L in enumerate((("Foret", "Acier", "Bois"), ("3 mm", "2 500", "3 000"), ("5 mm", "1 800", "3 000"), ("8 mm", "1 100", "2 400"), ("12 mm", "700", "1 600"))):
        for k, s in enumerate(L):
            d.rectangle((x + 8 + 62 * k, y + 30 + 23 * j, x + 70 + 62 * k, y + 53 + 23 * j), outline=(120, 120, 118))
            centre(s, x + 8 + 62 * k, y + 42 + 23 * j, 62, 14, noir, j == 0 or k == 0)
    # pictogrammes
    x, y, w, h = place("lunettes", 8, 314, 150, 150, (240, 239, 234))
    d.ellipse((x + 6, y + 6, x + w - 7, y + h - 7), fill=bleu)
    d.ellipse((x + 45, y + 32, x + 105, y + 118), fill=bl)
    for a in (44, 80):
        d.rounded_rectangle((x + a, y + 56, x + a + 27, y + 78), 8, fill=bleu, outline=bl, width=3)
    d.line((x + 71, y + 66, x + 80, y + 66), fill=bleu, width=5)
    x, y, w, h = place("danger", 8, 480, 150, 136, (236, 234, 226))
    d.polygon([(x + 75, y + 4), (x + 146, y + 130), (x + 4, y + 130)], fill=noir)
    d.polygon([(x + 75, y + 18), (x + 134, y + 123), (x + 16, y + 123)], fill=(232, 184, 40))
    d.polygon([(x + 82, y + 44), (x + 58, y + 86), (x + 74, y + 84), (x + 66, y + 114), (x + 94, y + 72), (x + 78, y + 74)], fill=noir)
    # bacs de visserie, puis grandes caisses
    for i, s in enumerate(("M 4", "M 5", "M 6", "M 8", "M 10", "Vis 4 x 40", "Vis 5 x 60", "Vis 6 x 80", "Chevilles 6", "Chevilles 8", "Chevilles 10", "Rondelles", "Écrous", "Clous", "Pitons", "Équerres", "Colliers", "Cosses", "Fusibles", "Ressorts")):
        x, y, w, h = place(f"bac{i}", 176 + (i % 6) * 140, 400 + (i // 6) * 56, 128, 44, (244, 243, 238))
        centre(s, x, y + 22, w, 25, noir)
    for i, s in enumerate(("Décorations", "Bâches", "Chambres à air", "Chiffons", "Graisse, huile", "Jeux d'été")):
        x, y, w, h = place(f"caisse{i}", 8 + (i % 4) * 252, 640 + (i // 4) * 88, 236, 72, (244, 243, 238))
        d.rectangle((x + 4, y + 4, x + w - 5, y + h - 5), outline=(120, 120, 118))
        centre(s, x, y + 36, w, 32, noir)
    # repères de disjoncteurs : une bande par rangée de tableau
    R = (("Général", "Éclairage", "Prises", "Fraiseuse", "Tour", "Compresseur", "Aspiration", "Portes"), ("Général", "Chauffe-eau 1", "Chauffe-eau 2", "Pompe à chaleur", "VMC", "Circulateurs", "Réseau", "Secours"),
         ("Logement 1", "Cuisson", "Four", "Lave-linge", "Prises", "Éclairage", "Volets", "Réserve"), ("Logement 2", "Cuisson", "Four", "Lave-linge", "Prises", "Éclairage", "Combles", "Réserve"), ("Dehors", "Borne auto", "Borne 2", "Éclairage", "Prises cour", "Local vélos", "Déneigement", "Réserve"))
    for j, L in enumerate(R):
        x, y, w, h = place(f"rang{j}", 8, 824 + j * 38, 1004, 30, (243, 241, 233))
        for k, s in enumerate(L):
            centre(s, x + k * w / 8, y + 15, w / 8, 19, noir, k == 0)
            d.line((x + k * w / 8, y, x + k * w / 8, y + h), fill=(150, 150, 146))
    a, rng = np.asarray(im, float), np.random.default_rng(4)
    g = flou(rng.standard_normal((1024, 1024)), 1.0) * 2.2 + flou(rng.standard_normal((1024, 1024)), 22) * 40
    garde("projet_etiquettes", a + g[..., None] - np.array((0, 1.5, 5)), q=93)
    json.dump({k: [round(q / 1024, 6) for q in v] for k, v in P.items()}, open(f"{ICI}/projet_etiquettes/etiquettes.json", "w", encoding="utf-8"), indent=0)


def tapis() -> None:
    n, m = 512, 8
    rng = np.random.default_rng(6)
    y, x = np.mgrid[0:n, 0:n] / n * m % 1 - 0.5
    k = np.clip((12.5 - np.hypot(x, y) * 35) / 1.2, 0, 1)  # 1 sur la pastille
    b = lambda s: (lambda z: (z - z.mean()) / z.std())(flou(rng.standard_normal((n, n)), s, mode="wrap"))
    c = 33 + 13 * k + (1 - k) * 9 * np.clip(0.5 + 0.35 * b(14), 0, 1) + 2.5 * b(0.8)  # la poussière reste entre les pastilles, l'usure lustre leur dessus
    garde("projet_tapis", np.stack([c * 1.02, c, c * 0.965], 2), k * 0.9 + 0.02 * b(1.0), 1.1)


if __name__ == "__main__":
    for f in sys.argv[1:] or ("boisdebout", "etiquettes", "tapis"):
        globals()[f]()
