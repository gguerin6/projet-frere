"""Images calculées (Blender Cycles) aux points de vue de la visite : lumière, matières et optique d'une vraie photographie.

Usage : python pipeline/photos.py --enregistre .cache/maison.blend            scène complète, une fois après chaque changement du modèle (2 minutes)
        python pipeline/photos.py A0 B0 … --scene .cache/maison.blend         images, sans rien reconstruire (--spp 64, --taille 1920x1080, --fils 4)

Un point de vue se nomme par sa zone et son rang dans plan.VIEWS. L'appareil est toujours de niveau (verticales droites) ; hauteur de l'œil, champ
vertical et décentrement viennent du point de vue. L'application prend le même cadrage, pose l'image sur la vue 3D quand on arrive et l'efface dès que
l'on bouge ; exposition, balance, contraste et saturation sont lus dans standalone/src/app.js. Les vitres et les miroirs, absents du précalcul de la
lumière, sont ajoutés ici, ainsi que le relief des matières, un léger arrondi des arêtes et les poils des tapis. Le ciel de scene.py n'éclaire que les
surfaces mates : ce que l'on voit par les fenêtres et dans les reflets est le paysage réel de Beuil (assets/paysage).
Sortie : core/lighting/photos/<zone><rang>.webp ; valeurs linéaires gardées dans .cache/photos pour redévelopper sans recalculer (--redeveloppe).
"""
import argparse
import json
import math
import os
import re
import sys
import time

_p = argparse.ArgumentParser()
_p.add_argument("vues", nargs="*")
_p.add_argument("--spp", type=int, default=64)
_p.add_argument("--taille", default="1920x1080")
_p.add_argument("--sortie", default="")
_p.add_argument("--scene", default="")
_p.add_argument("--enregistre", default="")
_p.add_argument("--redeveloppe", action="store_true")
_p.add_argument("--fils", type=int, default=int(os.environ.get("MAISON_THREADS", 0)) or 4)
_p.add_argument("--essai", action="store_true", help="sans arêtes adoucies ni poils : aperçu rapide")
_p.add_argument("--ev", type=float, default=0.0)
ARGS = _p.parse_args()
sys.argv = sys.argv[:1]
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
O = RACINE + "/.cache/"

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

if ARGS.scene or ARGS.redeveloppe:
    J_ = json.load(open((ARGS.scene or ARGS.enregistre or O + "maison.blend").replace(".blend", ".json"), encoding="utf-8"))
    VIEWS, ZH, ridge, sl, floors, MAT, TAPIS = (J_[k] for k in ("VIEWS", "ZH", "ridge", "sl", "floors", "MAT", "TAPIS"))
    s2l = lambda x: np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    if not ARGS.redeveloppe:
        import bpy
        from mathutils import Vector as V

        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(ARGS.scene))
        sc = bpy.context.scene
        C = sc.cycles
else:
    from scene import *  # noqa: E402,F403  (construit la scène et ses éclairages)

APP = open(RACINE + "/standalone/src/app.js", encoding="utf-8").read()
nombre = lambda motif: [float(v) for v in re.search(motif, APP).groups()]
EXPO = {z: nombre(rf"EXPO=\{{[^}}]*{z}:([\d.]+)")[0] for z in "GABCX"}
WB = {k: np.array(nombre(rf"{k}:\{{boxMin.*?wb:\{{value:V3\(([\d.]+),([\d.]+),([\d.]+)\)\}}"), "f4") for k in ("int", "ext")}
CONTRASTE, SATURATION = nombre(r"pow\(max\(color,0\.\),vec3\(([\d.]+)\)\)")[0], nombre(r"color=l\+\(color-l\)\*([\d.]+)")[0]
ENDUITS = {k: float(v) for k, v in re.findall(r"(\w+):\[([\d.]+),[01]\]", re.search(r"const ENDUITS=\{(.*?)\};", APP).group(1))}
LOIN = 2.2  # force du paysage derrière les vitres : clair sans être brûlé
PIECES = {}


def matieres() -> None:
    """relief des textures, arêtes adoucies, velouté des tissus"""
    for m in bpy.data.materials:
        M = MAT.get(m.name)
        if not M or not m.use_nodes:
            continue
        nt = m.node_tree
        p = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if p is None:
            continue
        if m.name.startswith("art"):  # tirages encadrés : image d'origine, non réduite
            for t in [n for n in nt.nodes if n.type == "TEX_IMAGE"]:
                t.image = bpy.data.images.load(f"{RACINE}/assets/art/{m.name}.png", check_existing=True)
        doux = nt.nodes.new("ShaderNodeBevel")
        doux.samples = 3
        doux.inputs["Radius"].default_value = 0.0025
        sortie = doux.outputs[0]
        if "nmap" in M:
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(O + f"t/{M['nmap']}.png", check_existing=True)
            t.image.colorspace_settings.name = "Non-Color"
            uv = nt.nodes.new("ShaderNodeUVMap")
            uv.uv_map = "u0"
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.uv_map = "u0"
            nm.inputs["Strength"].default_value = min(1.6, M.get("ns") or 1)
            nt.links.new(uv.outputs[0], t.inputs[0])
            nt.links.new(t.outputs[0], nm.inputs["Color"])
            sortie = nm.outputs[0]
        nt.links.new(sortie, p.inputs["Normal"])
        if m.name in ENDUITS:  # mêmes inégalités de teinte que dans l'application
            geo, bruit, gam, mul = (nt.nodes.new(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeVectorMath"))
            bruit.inputs["Scale"].default_value, bruit.inputs["Detail"].default_value = 1.4, 4
            gam.inputs["From Min"].default_value, gam.inputs["From Max"].default_value = 0.3, 0.7
            gam.inputs["To Min"].default_value, gam.inputs["To Max"].default_value = 1 - ENDUITS[m.name], 1 + ENDUITS[m.name]
            mul.operation = "MULTIPLY"
            base = p.inputs["Base Color"]
            if base.links:
                src = base.links[0].from_socket
                nt.links.new(src, mul.inputs[0])
            else:
                mul.inputs[0].default_value = tuple(base.default_value)[:3]
            nt.links.new(geo.outputs["Position"], bruit.inputs["Vector"])
            nt.links.new(bruit.outputs[0], gam.inputs[0])
            nt.links.new(gam.outputs[0], mul.inputs[1])
            nt.links.new(mul.outputs[0], base)
        if any(k in m.name for k in ("lin", "sofa", "teddy", "tartan", "tapis")) and M["metal"] == 0:
            p.inputs["Sheen Weight"].default_value = 0.06
            p.inputs["Sheen Roughness"].default_value = 0.5


def _matiere(nom: str, construit) -> object:
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    s = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(construit(nt), s.inputs[0])
    return m


def vitrages() -> None:
    """vitres, verre dépoli et miroirs"""
    def noeud(nt: object, t: str, **k):
        n = nt.nodes.new(t)
        for a, v in k.items():
            n.inputs[a].default_value = v
        return n

    def claire(nt: object):
        clair, voit = noeud(nt, "ShaderNodeBsdfTransparent", Color=(0.985, 0.99, 0.985, 1)), noeud(nt, "ShaderNodeBsdfTransparent", Color=(0.96, 0.975, 0.965, 1))
        ray, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(ray.outputs["Is Camera Ray"], mx.inputs[0])
        nt.links.new(clair.outputs[0], mx.inputs[1])
        nt.links.new(voit.outputs[0], mx.inputs[2])
        g, fr, m2 = noeud(nt, "ShaderNodeBsdfAnisotropic", Roughness=0.0), noeud(nt, "ShaderNodeFresnel", IOR=1.5), nt.nodes.new("ShaderNodeMixShader")
        x = nt.nodes.new("ShaderNodeMath")
        x.operation = "MULTIPLY"
        nt.links.new(fr.outputs[0], x.inputs[0])
        nt.links.new(ray.outputs["Is Camera Ray"], x.inputs[1])  # le reflet n'est vu que de la caméra : la lumière entre comme dans le précalcul
        nt.links.new(x.outputs[0], m2.inputs[0])
        nt.links.new(mx.outputs[0], m2.inputs[1])
        nt.links.new(g.outputs[0], m2.inputs[2])
        return m2.outputs[0]

    def givree(nt: object):
        a, t, mx = noeud(nt, "ShaderNodeBsdfTranslucent", Color=(0.92, 0.95, 0.95, 1)), noeud(nt, "ShaderNodeBsdfTransparent", Color=(0.97, 0.98, 0.98, 1)), noeud(nt, "ShaderNodeMixShader")
        d, m2 = noeud(nt, "ShaderNodeBsdfDiffuse", Color=(0.85, 0.89, 0.89, 1)), nt.nodes.new("ShaderNodeMixShader")
        ray = nt.nodes.new("ShaderNodeLightPath")
        m2.inputs[0].default_value = 0.45
        nt.links.new(a.outputs[0], m2.inputs[1])
        nt.links.new(d.outputs[0], m2.inputs[2])
        nt.links.new(ray.outputs["Is Camera Ray"], mx.inputs[0])
        nt.links.new(t.outputs[0], mx.inputs[1])
        nt.links.new(m2.outputs[0], mx.inputs[2])
        return mx.outputs[0]

    mats = {"glass": _matiere("vitre-claire", claire), "frost": _matiere("vitre-givree", givree), "mirror": _matiere("miroir-net", lambda nt: noeud(nt, "ShaderNodeBsdfAnisotropic", Color=(0.90, 0.92, 0.91, 1), Roughness=0.0).outputs[0])}
    for i, s in enumerate(specials):
        k = "frost" if s.get("frost") else s["kind"]
        if k not in mats or s["zone"] == "N":
            continue
        P = np.array(s["P"], float)
        if s.get("dyn"):  # vantail représenté dans sa position habituelle
            d = dyns[s["dyn"]]
            q = P - np.array(d["pivot"])
            if d["open"]:
                a = math.radians(d["ang"])
                q = np.c_[q[:, 0] * math.cos(a) - q[:, 1] * math.sin(a), q[:, 0] * math.sin(a) + q[:, 1] * math.cos(a), q[:, 2]]
                g = d.get("glisse")
                if g:
                    q[:, :2] += g[:2]
            P = q + np.array(d["pivot"])
        me = bpy.data.meshes.new(f"special-{i}")
        me.from_pydata([tuple(p) for p in P], [], [(0, 1, 2, 3)])
        me.materials.append(mats[k])
        o = bpy.data.objects.new(f"special-{i}", me)
        sc.collection.objects.link(o)


def rebonds_simples() -> None:
    """après un premier rebond, une surface mate n'est plus que sa couleur : relief, arêtes et brillance ne sont calculés que là où on les voit"""
    for m in bpy.data.materials:
        if not m.use_nodes or m.name.startswith(("vitre", "miroir")):
            continue
        nt = m.node_tree
        p, s = next((k for k in nt.nodes if k.type == "BSDF_PRINCIPLED"), None), next((k for k in nt.nodes if k.type == "OUTPUT_MATERIAL"), None)
        if p is None or s is None or not s.inputs[0].links or s.inputs[0].links[0].from_node != p or (p.inputs["Emission Strength"].default_value > 0 and max(p.inputs["Emission Color"].default_value[:3]) > 0):
            continue
        ray, mat, mx, ou = (nt.nodes.new(t) for t in ("ShaderNodeLightPath", "ShaderNodeBsdfDiffuse", "ShaderNodeMixShader", "ShaderNodeMath"))
        base = p.inputs["Base Color"]
        if base.links:
            nt.links.new(base.links[0].from_socket, mat.inputs[0])
        else:
            mat.inputs[0].default_value = base.default_value
        ou.operation = "MAXIMUM"
        nt.links.new(ray.outputs["Is Camera Ray"], ou.inputs[0])
        nt.links.new(ray.outputs["Is Glossy Ray"], ou.inputs[1])
        for a, b in ((ou.outputs[0], mx.inputs[0]), (mat.outputs[0], mx.inputs[1]), (p.outputs[0], mx.inputs[2]), (mx.outputs[0], s.inputs[0])):
            nt.links.new(a, b)


def lointain() -> None:
    """paysage réel (assets/paysage/ete.jpg) derrière les fenêtres et dans les reflets ; le ciel de scene.py n'éclaire plus que les surfaces mates"""
    im = np.asarray(Image.open(RACINE + "/assets/paysage/ete.jpg").convert("RGB"), "f4") / 255
    im = s2l(im)
    h, w = 2048, im.shape[1]
    e = 90 - (np.arange(h) + 0.5) / h * 180
    f = np.where(e > 50, (90 - e) / 400, np.where(e > -35, 0.1 + (50 - e) * 0.82 / 85, 0.92 - (e + 35) * 0.08 / 55)) * im.shape[0] - 0.5
    a = np.clip(f.astype(int), 0, im.shape[0] - 2)
    b = np.clip(f - a, 0, 1)[:, None, None]
    eq = im[a] * (1 - b) + im[a + 1] * b
    px = np.ones((h, w, 4), "f4")
    px[..., :3] = eq[::-1]  # mêmes colonnes dans l'application et dans une texture d'environnement de Blender ; lignes à partir du bas
    I = bpy.data.images.new("loin", w, h, float_buffer=True)
    I.colorspace_settings.name = "Linear Rec.709"
    I.pixels.foreach_set(px.ravel())
    I.pack()
    nt = sc.world.node_tree
    ciel, sortie = next(n for n in nt.nodes if n.type == "BACKGROUND"), next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
    tx, fond, ray, mx = (nt.nodes.new(t) for t in ("ShaderNodeTexEnvironment", "ShaderNodeBackground", "ShaderNodeLightPath", "ShaderNodeMixShader"))
    tx.image, fond.name, fond.inputs[1].default_value = I, "loin", LOIN
    vu = ray.outputs["Is Camera Ray"]
    for autre in ("Is Glossy Ray", "Is Transmission Ray"):
        ou = nt.nodes.new("ShaderNodeMath")
        ou.operation = "MAXIMUM"
        nt.links.new(vu, ou.inputs[0])
        nt.links.new(ray.outputs[autre], ou.inputs[1])
        vu = ou.outputs[0]
    for a, b in ((tx.outputs[0], fond.inputs[0]), (vu, mx.inputs[0]), (ciel.outputs[0], mx.inputs[1]), (fond.outputs[0], mx.inputs[2]), (mx.outputs[0], sortie.inputs[0])):
        nt.links.new(a, b)


def poils(m: str, x0: float, y0: float, x1: float, y1: float, z: float, long_: float = 0.017, larg: float = 0.00075) -> None:
    """laine d'un tapis : 55 000 brins au m², couleur prise dans la texture du tapis, penchés par touffes"""
    n = int((x1 - x0) * (y1 - y0) * 55000)
    g = np.random.default_rng(round(x0 * 100 + y0 * 1000))
    X, Y = g.uniform(x0 + 0.004, x1 - 0.004, n), g.uniform(y0 + 0.004, y1 - 0.004, n)
    img = next(k.image for k in bpy.data.materials[m].node_tree.nodes if k.type == "TEX_IMAGE" and "_n" not in k.image.name)
    a = np.empty(img.size[0] * img.size[1] * 4, "f4")
    img.pixels.foreach_get(a)
    a, s = a.reshape(img.size[1], img.size[0], 4), MAT[m]["scale"]
    col = s2l(a[((Y / s % 1) * img.size[1]).astype(int) % img.size[1], ((X / s % 1) * img.size[0]).astype(int) % img.size[0], :3]) * np.array(MAT[m]["col"][:3])
    if m == "berbere":  # motif net : fond écru, losanges bruns
        lum = col.mean(1, keepdims=True)
        col = np.where(lum > np.median(lum) * 0.55, np.array([[0.62, 0.55, 0.455]]), np.array([[0.055, 0.034, 0.022]]))
    col = col * g.uniform(0.82, 1.12, (n, 1))
    ph = np.sin(X * 61 + 3 * np.sin(Y * 37)) * 1.3 + np.cos(Y * 53 + 2 * np.sin(X * 29)) * 1.3 + g.normal(0, 0.8, n)
    pen, L = np.stack([np.cos(ph), np.sin(ph)], 1) * g.uniform(0.25, 0.95, (n, 1)) * long_ * 0.8, long_ * g.uniform(0.75, 1.15, n)
    P = np.empty((n, 4, 3), "f4")
    for i in range(4):
        t = i / 3
        P[:, i] = np.c_[X + pen[:, 0] * t**1.6 + g.normal(0, 0.0007, n) * i, Y + pen[:, 1] * t**1.6 + g.normal(0, 0.0007, n) * i, z + L * (t - 0.28 * t * t)]
    hc = bpy.data.hair_curves.new("poils")
    hc.add_curves([4] * n)
    hc.position_data.foreach_set("vector", P.ravel())
    r = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
    r.data.foreach_set("value", np.tile(np.array([1, 0.95, 0.8, 0.35], "f4") * larg, n))
    hc.attributes.new("teinte", "FLOAT_COLOR", "CURVE").data.foreach_set("color", np.c_[col, np.ones(n)].astype("f4").ravel())

    def laine(nt: object):
        c, d, t, mx = (nt.nodes.new(k) for k in ("ShaderNodeAttribute", "ShaderNodeBsdfDiffuse", "ShaderNodeBsdfTranslucent", "ShaderNodeMixShader"))
        c.attribute_name, mx.inputs[0].default_value = "teinte", 0.3
        for u, v in ((c.outputs["Color"], d.inputs[0]), (c.outputs["Color"], t.inputs[0]), (d.outputs[0], mx.inputs[1]), (t.outputs[0], mx.inputs[2])):
            nt.links.new(u, v)
        return mx.outputs[0]

    hc.materials.append(bpy.data.materials.get("laine") or _matiere("laine", laine))
    sc.collection.objects.link(bpy.data.objects.new("poils", hc))


def altitude(x: float, y: float, z: float) -> float:
    """sol sous le point de vue (même règle que l'application)"""
    h = -9.0
    for f in floors:
        if f[0] <= x <= f[2] and f[1] <= y <= f[3]:
            q = f[4]
            if len(f) > 5:
                s = f[6] if len(f) > 6 else "x-"
                t = {"x-": (f[2] - x) / (f[2] - f[0]), "x+": (x - f[0]) / (f[2] - f[0]), "y+": (y - f[1]) / (f[3] - f[1]), "y-": (f[3] - y) / (f[3] - f[1])}[s]
                q += (f[5] - f[4]) * min(1, max(0, t))
            if h < q <= z + 0.45:
                h = q
    return h


def reglages(vue: str) -> tuple:
    """nom, position, visée et réglages d'un point de vue"""
    v = VIEWS[vue[0]][int(vue[1:])]
    return v[0], v[1], v[2], v[3]


def prend(vue: str, w: int, h: int, spp: int) -> np.ndarray:
    """image linéaire d'un point de vue"""
    z = vue[0]
    nom, p, q, c_ = reglages(vue)
    dehors = z == "X" or (z == "G" and p[1] < 0)
    sol = altitude(p[0], p[1], ZH[z] + p[2] + 0.1)
    sol = sol if sol > -5 else ZH[z] + p[2]
    oeil = min(c_["oeil"], ridge - sl * abs(p[0] - 5) - 0.13 - sol) if z == "C" else c_["oeil"]
    cam = V((p[0], p[1], sol + max(0.8, oeil)))
    c = bpy.data.cameras.new("photo")
    o = bpy.data.objects.new("photo", c)
    sc.collection.objects.link(o)
    sc.camera = o
    c.sensor_fit, c.sensor_height, c.lens, c.clip_start, c.clip_end = "VERTICAL", 24, 12 / math.tan(math.radians(c_["champ"] / 2)), 0.03, 60000
    d = V((q[0] - p[0], q[1] - p[1], 0))
    o.location, o.rotation_euler, c.shift_y = cam, d.to_track_quat("-Z", "Y").to_euler(), -c_["bas"]
    c.dof.use_dof, c.dof.aperture_fstop, c.dof.focus_distance = True, c_.get("ouverture", 11 if dehors else 5.6), d.length
    next(n for n in sc.world.node_tree.nodes if n.name == "loin").inputs[1].default_value = c_.get("loin", 1.3 / 1.15 if dehors else LOIN)
    r = sc.render
    r.film_transparent, r.resolution_x, r.resolution_y, r.resolution_percentage, r.threads_mode, r.threads = False, w, h, 100, "FIXED", ARGS.fils
    C.samples, C.use_adaptive_sampling, C.adaptive_threshold = spp, True, 0.015 if spp > 40 else 0.04
    C.use_denoising, C.denoising_input_passes, C.denoising_prefilter = True, "RGB_ALBEDO_NORMAL", "ACCURATE"
    C.max_bounces, C.diffuse_bounces, C.glossy_bounces, C.transparent_max_bounces, C.transmission_bounces, C.sample_clamp_indirect = 12, 7, 4, 24, 4, 8
    r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = "OPEN_EXR", "RGBA", "32"
    f = O + f"photo-{vue}-{os.getpid()}.exr"
    r.filepath = f
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f, check_existing=False)
    a = np.empty(w * h * 4, "f4")
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    bpy.data.objects.remove(o)
    os.remove(f)
    return a.reshape(h, w, 4)[::-1, :, :3]


def habitude(vue: str) -> float:
    """exposition ajoutée dans une pièce sombre, la même que dans l'application"""
    from sortie import adaptation, lire_geometrie

    if not PIECES:
        G = lire_geometrie()
        PIECES.update(ev=adaptation(G), emprises=list(zip(G["ROOM_IDS"], G["ROOMS"])))
    x, y = reglages(vue)[1][:2]
    ici = [((r[4] - r[2]) * (r[5] - r[3]), i) for i, r in PIECES["emprises"] if r[0] == vue[0] and r[2] - 0.06 <= x <= r[4] + 0.06 and r[3] - 0.06 <= y <= r[5] + 0.06]
    return PIECES["ev"].get(min(ici)[1], 0.0) if ici else 0.0


def developpe(a: np.ndarray, vue: str, ev: float = 0.0) -> np.ndarray:
    """exposition, halo des fenêtres, courbe de l'application (AgX de three.js, contraste, saturation), vignettage et grain légers ; entrée linéaire"""
    import cv2

    dehors = vue[0] == "X" or (vue[0] == "G" and reglages(vue)[1][1] < 0)
    a = np.maximum(a.astype("f4"), 0) * WB["ext" if dehors else "int"] * EXPO["X" if dehors else vue[0]] * 2 ** (ev + habitude(vue) + reglages(vue)[3].get("ev", 0))
    H, W = a.shape[:2]
    haut = np.minimum(np.maximum(a - 1.6, 0), 6)
    a = a + sum(cv2.GaussianBlur(haut, (0, 0), W * s) * k for s, k in ((0.004, 0.10), (0.014, 0.05), (0.045, 0.030)))
    M = lambda m, v: v @ np.array(m, "f4").T
    vers2020 = [[0.6274, 0.3293, 0.0433], [0.0691, 0.9195, 0.0113], [0.0164, 0.0880, 0.8956]]
    de2020 = [[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]]
    entre = np.array([[0.856627153315983, 0.137318972929847, 0.11189821299995], [0.0951212405381588, 0.761241990602591, 0.0767994186031903], [0.0482516061458583, 0.101439036467562, 0.811302368396859]]).T
    sort = np.array([[1.1271005818144368, -0.1413297634984383, -0.14132976349843826], [-0.11060664309660323, 1.157823702216272, -0.11060664309660294], [-0.016493938717834573, -0.016493938717834257, 1.2519364065950405]]).T
    c = np.clip((np.log2(np.maximum(M(entre, M(vers2020, a)), 1e-10)) + 12.47393) / (4.026069 + 12.47393), 0, 1)
    x2 = c * c
    x4 = x2 * x2
    c = np.maximum(15.5 * x4 * x2 - 40.14 * x4 * c + 31.96 * x4 - 6.868 * x2 * c + 0.4298 * x2 + 0.1191 * c - 0.00232, 0) ** CONTRASTE
    l = (c @ np.array([0.2126, 0.7152, 0.0722], "f4"))[..., None]
    c = np.clip(M(de2020, np.maximum(M(sort, l + (c - l) * SATURATION), 0) ** 2.2), 0, 1)
    s = np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
    y, x = np.mgrid[-1 : 1 : H * 1j, -1 : 1 : W * 1j]
    s = s * (1 - 0.09 * np.clip(x * x + y * y * (H / W) ** 2 - 0.25, 0, None))[..., None]
    g = cv2.GaussianBlur(np.random.default_rng(5).normal(0, 1, (H, W)).astype("f4"), (0, 0), 0.7)
    return (s + (g / g.std() * 0.0065 * (1.1 - s.mean(2)))[..., None]).clip(0, 1)


def enregistre(f: str) -> None:
    """scène complète, matières et vitrages compris, dans un .blend et sa fiche .json"""
    neige(False)
    matieres()
    vitrages()
    lointain()
    json.dump(dict(VIEWS=VIEWS, ZH=ZH, ridge=ridge, sl=sl, floors=[list(q) for q in floors], TAPIS=TAPIS, MAT={k: {a: b for a, b in v.items() if a in ("scale", "col", "map")} for k, v in MAT.items()}), open(f.replace(".blend", ".json"), "w", encoding="utf-8"), ensure_ascii=False, default=float)
    bpy.ops.file.make_paths_absolute()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(f), compress=False)
    print("SCENE", f, os.path.getsize(f) >> 20, "Mo", flush=True)


if __name__ == "__main__":
    L_, H_ = (int(v) for v in ARGS.taille.split("x"))
    lineaire = O + ("essais/" if ARGS.essai else "photos/")
    dossier = ARGS.sortie or RACINE + "/core/lighting/photos/"
    os.makedirs(lineaire, exist_ok=True)
    os.makedirs(dossier, exist_ok=True)
    if not ARGS.redeveloppe:
        if ARGS.enregistre:
            enregistre(ARGS.enregistre)
        elif not ARGS.scene:
            neige(False)
            matieres()
            vitrages()
            lointain()
        if ARGS.vues:
            for m_ in bpy.data.materials if ARGS.essai else ():
                for n_ in [n for n in m_.node_tree.nodes if n.type == "BEVEL"] if m_.use_nodes else ():
                    m_.node_tree.nodes.remove(n_)
            if "loin" not in sc.world.node_tree.nodes:
                lointain()
            rebonds_simples()
            for t_ in TAPIS if not ARGS.essai else ():
                if any(v[0] == t_[0] for v in ARGS.vues):
                    poils(*t_[1:])
    for v_ in ARGS.vues:
        t0 = time.time()
        if not ARGS.redeveloppe:
            np.save(lineaire + v_ + ".npy", prend(v_, L_, H_, ARGS.spp).astype("f2"))
        img = developpe(np.load(lineaire + v_ + ".npy"), v_, ARGS.ev)
        f_ = dossier + v_ + (".jpg" if ARGS.essai else ".webp")
        Image.fromarray((img * 255 + 0.5).astype("uint8")).save(f_, quality=92, **({} if ARGS.essai else dict(method=6)))
        print("PHOTO", v_, reglages(v_)[0], round(time.time() - t0), "s", os.path.getsize(f_) // 1024, "Ko, moyenne", round(float(img.mean()), 3), flush=True)
