"""Textures d'objets dessinées ici, sans source extérieure autre que la photo aérienne IGN (assets/ortho, Licence Ouverte 2.0) :
reliures de livres, tapis berbère, vannerie, dessus de skis, photographies encadrées, couvertures de beaux livres.
Usage : python assets/textures/genere_objets.py [reliures] [berbere] [osier] [skis] [cadres] [couvertures]   (toutes par défaut)
"""
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + "/assets/"
Image.MAX_IMAGE_PIXELS = None


def police(taille: int, serif: bool = False, gras: bool = False) -> ImageFont.FreeTypeFont:
    """police du système, sinon celle de Pillow : seuls des titres de quelques millimètres en dépendent"""
    for n in (("georgiab.ttf", "georgia.ttf") if serif else ("arialbd.ttf", "arial.ttf")) if gras else (("georgia.ttf",) if serif else ("arial.ttf",)):
        for d in ("C:/Windows/Fonts/", "/usr/share/fonts/truetype/dejavu/", ""):
            try:
                return ImageFont.truetype(d + n, taille)
            except OSError:
                pass
    return ImageFont.load_default(taille)


def reliures() -> None:
    """64 dos de livres (16 × 4) : toile, papier ou cuir ; titres inventés, faits de mots de montagne"""
    rnd = random.Random(1798)
    np.random.seed(1798)
    MOTS = "ALPES,NEIGE,SENTIERS,VALLÉE,LE COL,MÉLÈZES,REFUGE,ALTITUDE,LA CRÊTE,HIVER,TORRENT,BERGERS,LUMIÈRE,LES CIMES,FORÊTS,GÉOLOGIE,FLORE,OISEAUX,CUISINE,JARDINS,ATLAS,VOYAGES,LE LAC,PIERRES,CARNETS,NUAGES".split(",")
    FONDS = ["#e9e3d6", "#d9d0bd", "#f2efe8", "#22303c", "#35463f", "#7c2f27", "#a4552f", "#c89a4b", "#1f1f21", "#5a6a72", "#8b8573", "#b9ab93", "#46382e", "#dcdad4", "#6d7f6b", "#93a3a8", "#efe6cf", "#54303a"]
    im = Image.new("RGB", (2048, 2048))
    W, H = 128, 512
    for k in range(64):
        fond = FONDS[rnd.randrange(len(FONDS))]
        c = Image.new("RGB", (W, H), fond)
        d = ImageDraw.Draw(c)
        clair = sum(int(fond[i : i + 2], 16) for i in (1, 3, 5)) > 380
        encre = rnd.choice(["#2a2622", "#5b2a20", "#23364a"]) if clair else rnd.choice(["#e8dcc0", "#d8b873", "#f0eee8"])
        style = rnd.random()
        if style < 0.35:
            for y in (34, 42, H - 46, H - 38):
                d.line([(14, y), (W, y)], fill=encre, width=3)
        elif style < 0.6:
            y = rnd.randrange(60, 130)
            d.rectangle([14, y, W, y + rnd.randrange(60, 150)], fill=rnd.choice(FONDS))
        t = Image.new("L", (H - 150, W - 14), 0)
        dt = ImageDraw.Draw(t)
        titre = rnd.choice(MOTS) + (" " + rnd.choice(MOTS) if rnd.random() < 0.35 else "")
        f = police(rnd.choice([34, 42, 50]), rnd.random() < 0.5, rnd.random() < 0.5)
        l = dt.textbbox((0, 0), titre, font=f)
        while l[2] > t.size[0] - 8:
            f = police(max(12, f.size - 4)) if hasattr(f, "size") else f
            l = dt.textbbox((0, 0), titre, font=f)
        dt.text(((t.size[0] - l[2]) / 2, (t.size[1] - l[3] - l[1]) / 2), titre, 255, font=f)
        t = t.rotate(-90, expand=True)
        c.paste(Image.new("RGB", t.size, encre), (14, 60), t)
        a = np.asarray(c, "f4")
        toile = np.random.normal(0, 1, (H, W)) * (5 if rnd.random() < 0.6 else 2)
        usure = 1 - 0.16 * np.exp(-((np.arange(W) - W / 2) ** 2) / 900.0)[None, :] * -0.4 - 0.10 * (np.minimum(np.arange(H), H - 1 - np.arange(H))[:, None] < 10)
        a = a * usure[..., None] + toile[..., None]
        im.paste(Image.fromarray(a.clip(0, 255).astype("uint8")), ((k % 16) * W, (k // 16) * H))
    enregistre(im, "projet_reliures")


def enregistre(im: Image.Image, nom: str, relief: Image.Image | None = None) -> None:
    d = f"{R}textures/{nom}/"
    os.makedirs(d, exist_ok=True)
    im.save(d + "Diffuse.jpg", quality=92)
    if relief is not None:
        relief.save(d + "nor_gl.jpg", quality=92)


def berbere() -> None:
    """laine écrue bouclée et losanges de laine brune, deux motifs par carreau (0,90 m)"""
    n = 1024
    b = np.asarray(Image.open(R + "textures/curly_teddy_natural/Diffuse.jpg").convert("RGB").resize((n // 2, n // 2), Image.LANCZOS), "f4") / 255
    b = np.tile(b, (2, 2, 1))
    nor = Image.open(R + "textures/curly_teddy_natural/nor_gl.jpg").convert("RGB").resize((n // 2, n // 2), Image.LANCZOS)
    rel = Image.new("RGB", (n, n))
    for i in range(4):
        rel.paste(nor, ((i % 2) * n // 2, (i // 2) * n // 2))
    y, x = np.mgrid[0:n, 0:n] / n
    g = np.random.default_rng(7)
    onde = lambda a, b_, p: np.sin(2 * np.pi * (a * x + b_ * y) + p)
    ex = 0.010 * onde(1, 2, 0.4) + 0.006 * onde(3, -1, 1.7) + 0.004 * onde(2, 5, 2.1)
    ey = 0.010 * onde(2, 1, 2.9) + 0.005 * onde(-1, 4, 0.8)
    u, v = (x + ex) * 1, (y + ey) * 1
    a = np.abs(((u + v) * 1.0) % 1 - 0.5)
    c = np.abs(((u - v) * 1.0) % 1 - 0.5)
    lum = b.mean(2)
    bruit = (lum - lum.mean()) * 0.05 + 0.0016 * g.normal(size=(n, n))
    trait = np.minimum(a, c) + bruit
    m = 1 - np.clip((trait - 0.0125) / 0.006, 0, 1)
    coeur = np.hypot(((u + 0.5) % 1) - 0.5, ((v + 0.0) % 1) - 0.5)
    m = np.maximum(m, 1 - np.clip((np.abs(coeur - 0.055) + bruit - 0.008) / 0.006, 0, 1))
    brun = np.array([0.215, 0.155, 0.115]) * (0.55 + 0.75 * (lum / lum.mean())[..., None])
    sable = (b * 0.35 + lum[..., None] * 0.65) / lum.mean() * np.array([0.80, 0.755, 0.68]) * (1 - 0.05 * onde(1, 0, 0.3)[..., None] * 0.5)
    enregistre(Image.fromarray(((sable * (1 - m[..., None]) + brun * m[..., None]).clip(0, 1) * 255).astype("uint8")), "projet_berbere", rel)


def osier() -> None:
    """vannerie : brins horizontaux de 12,5 mm passant devant et derrière des montants espacés de 25 mm ; carreau de 0,20 m"""
    n, g = 512, np.random.default_rng(12)
    y, x = np.mgrid[0:n, 0:n] / n
    rang, mont = y * 16, x * 8
    r = np.floor(rang).astype(int) % 16
    passe = np.cos(np.pi * (mont + r))
    brin = np.sqrt(np.clip(1 - (2 * (rang % 1) - 1) ** 2, 0, 1))
    fil = 0.5 + 0.5 * np.sin(2 * np.pi * ((rang % 1) * 4 + 0.15 * np.sin(2 * np.pi * mont / 4)))
    h = brin * (0.62 + 0.38 * passe) + 0.05 * fil * brin
    montant = np.sqrt(np.clip(1 - ((((mont + 0.5) % 1) - 0.5) * 3.4) ** 2, 0, 1)) * 0.55
    h = np.maximum(h, montant)
    ton = np.array([0.66, 0.50, 0.31]) * (1 + 0.10 * g.normal(size=16))[r][..., None]
    k = (0.30 + 0.78 * np.clip(h, 0, 1) ** 0.8)[..., None] * (1 + 0.05 * g.normal(size=(n, n)))[..., None]
    dy, dx = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 7, (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 7
    v = np.dstack([-dx, dy, np.ones_like(h)])
    v /= np.linalg.norm(v, axis=2, keepdims=True)
    enregistre(Image.fromarray(((ton * k).clip(0, 1) * 255).astype("uint8")), "projet_osier", Image.fromarray(((v * 0.5 + 0.5) * 255).astype("uint8")))


def skis() -> None:
    """dessus de skis et de snowboards, huit décors côte à côte (talon en bas, spatule en haut) ; bords sombres = chants"""
    n, w = 1024, 128
    g = np.random.default_rng(21)
    im = Image.new("RGB", (n, n), (24, 24, 26))
    T = [  # fond, second ton, trait
        ((26, 27, 30), (200, 98, 46), (226, 224, 218)), ((34, 52, 74), (112, 148, 170), (232, 230, 224)), ((122, 38, 34), (30, 30, 33), (230, 226, 218)), ((222, 220, 213), (60, 62, 66), (178, 74, 48)),
        ((86, 104, 92), (214, 206, 188), (34, 38, 36)), ((190, 142, 62), (32, 32, 34), (236, 230, 216)), ((152, 112, 72), (28, 28, 30), (228, 222, 208)), ((118, 124, 130), (38, 96, 104), (232, 232, 230)),
    ]
    for k, (a, b, c) in enumerate(T):
        d = Image.new("RGB", (w * 4, n * 2), a)
        q = ImageDraw.Draw(d)
        W, H = d.size
        p = lambda u, v: (u * W, (1 - v) * H)
        e = 0.10 if k % 2 else -0.10
        if k == 6:  # placage de bois
            y, x = np.mgrid[0:H, 0:W]
            r = np.sin(x * 0.10 + 3.0 * np.sin(y / 420) + 1.5 * np.sin(y / 170 + x * 0.01)) * 0.5 + g.normal(0, 0.25, (H, W))
            d = Image.fromarray((np.array(a) * (1 + 0.09 * r)[..., None]).clip(0, 255).astype("u1"))
            q = ImageDraw.Draw(d)
        q.polygon([p(0, 0.80), p(1, 0.80 + e), p(1, 1), p(0, 1)], fill=b)  # spatule
        q.polygon([p(0, 0), p(1, 0), p(1, 0.10 - e / 2), p(0, 0.10)], fill=b)  # talon
        for v, l in ((0.775, 0.006), (0.755, 0.003), (0.118, 0.004)):
            q.polygon([p(0, v), p(1, v + (e if v > 0.5 else -e / 2)), p(1, v + l + (e if v > 0.5 else -e / 2)), p(0, v + l)], fill=c)
        if k in (0, 3, 7):  # longue bande en biais
            q.polygon([p(0.10, 0.16), p(0.24, 0.16), p(0.90, 0.72), p(0.76, 0.72)], fill=b)
            q.polygon([p(0.28, 0.16), p(0.31, 0.16), p(0.97, 0.72), p(0.94, 0.72)], fill=c)
        elif k in (1, 5):  # chevrons serrés
            for i in range(9):
                v = 0.55 + i * 0.022
                q.line([p(0, v), p(0.5, v + 0.03), p(1, v)], fill=b, width=9 - i // 2)
        elif k in (2, 4):  # filet central et bloc
            q.rectangle([*p(0.46, 0.74), *p(0.54, 0.62)], fill=c)
            q.rectangle([*p(0.20, 0.61), *p(0.80, 0.585)], fill=b)
        d = d.resize((w, n), Image.LANCZOS)
        im.paste(d, (k * w, 0))
    q = ImageDraw.Draw(im)
    for k in range(8):
        for u in (k * w, (k + 1) * w - 5):
            q.rectangle([u, 0, u + 5, n], fill=(20, 20, 22))
    a = np.asarray(im, "f4") + g.normal(0, 1.0, (n, n, 1))
    enregistre(Image.fromarray(a.clip(0, 255).astype("uint8")), "projet_skis")


def tirage(nom: str, boite: tuple, taille: tuple, sat: float, contraste: float, lum: float, teinte: tuple = (1, 1, 1)) -> Image.Image:
    """extrait de la photo aérienne développé comme un tirage : contraste, tons chauds, léger piqué"""
    im = Image.open(R + f"ortho/{nom}.jpg").convert("RGB").crop(boite).resize(taille, Image.LANCZOS)
    a = np.asarray(im, "f4") / 255
    bas, haut = np.percentile(a, 0.6), np.percentile(a, 99.6)
    a = ((a - bas) / (haut - bas)).clip(0, 1) ** lum * np.array(teinte)
    im = Image.fromarray((a.clip(0, 1) * 255).astype("uint8"))
    return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(sat)).enhance(contraste).filter(ImageFilter.UnsharpMask(2, 60, 2))


def encadre(im: Image.Image, taille: tuple, marge: float) -> Image.Image:
    """passe-partout blanc cassé à biseau autour du tirage"""
    W, H = taille
    m = round(marge * H)
    f = Image.new("RGB", (W, H), (240, 238, 232))
    a = np.asarray(f, "f4") + np.random.default_rng(3).normal(0, 1.2, (H, W, 1))
    f = Image.fromarray(a.clip(0, 255).astype("uint8"))
    d = ImageDraw.Draw(f)
    d.rectangle([m - 5, m - 5, W - m + 4, H - m + 4], fill=(222, 219, 211))
    d.line([(m - 5, m - 5), (W - m + 4, m - 5)], fill=(196, 192, 184), width=2)
    d.line([(m - 5, m - 5), (m - 5, H - m + 4)], fill=(205, 201, 193), width=2)
    f.paste(im.resize((W - 2 * m, H - 2 * m), Image.LANCZOS), (m, m))
    return f


def cadres() -> None:
    """art1 : gorges du Cians ; art2 : massif du Mounier ; art3 : prairies et mélèzes autour de Beuil"""
    for k, (nom, boite, sat, con, lum, t) in enumerate((("loin", (430, 1830, 2130, 2960), 1.25, 1.10, 0.86, (1.04, 1.0, 0.94)), ("loin", (330, 120, 1830, 1040), 0.55, 1.12, 0.84, (1.02, 1.0, 0.96)), ("moyen", (900, 2050, 2350, 3000), 0.95, 1.08, 0.80, (1.03, 1.0, 0.92))), 1):
        encadre(tirage(nom, boite, (1536, 1024), sat, con, lum, t), (1536, 1024), 0.105).save(R + f"art/art{k}.png")


def couvertures() -> None:
    """deux couvertures de beaux livres, côte à côte"""
    im = Image.new("RGB", (2048, 1024), "#d8cfbf")
    g = tirage("loin", (60, 1500, 1500, 2940), (1024, 1024), 1.15, 1.12, 0.82, (1.05, 1.0, 0.93))
    d = ImageDraw.Draw(g)
    d.text((70, 70), "MERCANTOUR", "#f6f2ea", font=police(104, gras=True))
    d.text((74, 190), "vu du ciel", "#f6f2ea", font=police(52, serif=True))
    im.paste(g, (0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([1024, 0, 2047, 1023], fill="#b5653f")
    d.rectangle([1024 + 90, 90, 2047 - 90, 1023 - 90], outline="#f0e4d2", width=5)
    d.text((1024 + 150, 170), "La maison\nde montagne", "#f0e4d2", font=police(112, serif=True), spacing=18)
    enregistre(im, "projet_couverture")


if __name__ == "__main__":
    for f in sys.argv[1:] or ("reliures", "berbere", "osier", "skis", "cadres", "couvertures"):
        globals()[f]()
        print("textures d'objets :", f)
