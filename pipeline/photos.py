"""Images calculées (Blender Cycles) aux points de vue de la visite. Usage : python3 pipeline/photos.py A0 A2 B0 … [--spp 96] [--taille 1920x914]

Un point de vue se nomme par sa zone et son rang dans plan.VIEWS. Même caméra que l'application (œil à 1,62 m, champ vertical de 70 degrés), mêmes
réglages d'exposition et de couleur (lus dans standalone/src/app.js) et même lointain : l'application pose l'image sur la vue 3D quand on arrive sur le
point de vue et l'efface dès que l'on bouge. Les vitres et les miroirs, absents du précalcul de la lumière, sont ajoutés ici, ainsi que le relief des
matières et un léger arrondi des arêtes. Plusieurs processus peuvent se partager les points de vue (MAISON_THREADS = fils par processus).
Sortie : core/lighting/photos/<zone><rang>.webp
"""
import argparse
import math
import re
import sys
import time

_p = argparse.ArgumentParser()
_p.add_argument("vues", nargs="+")
_p.add_argument("--spp", type=int, default=40)
_p.add_argument("--taille", default="1920x914")
_p.add_argument("--sortie", default="")
ARGS = _p.parse_args()
sys.argv = sys.argv[:1]
from scene import *  # noqa: E402,F403  (construit la scène et ses éclairages)

APP = open(RACINE + "/standalone/src/app.js", encoding="utf-8").read()
nombre = lambda motif: [float(v) for v in re.search(motif, APP).groups()]
EXPO = {z: nombre(rf"EXPO=\{{[^}}]*{z}:([\d.]+)")[0] for z in "GABCX"}
WB = {k: np.array(nombre(rf"{k}:\{{boxMin.*?wb:\{{value:V3\(([\d.]+),([\d.]+),([\d.]+)\)\}}"), "f4") for k in ("int", "ext")}
CONTRASTE, SATURATION = nombre(r"pow\(max\(color,0\.\),vec3\(([\d.]+)\)\)")[0], nombre(r"color=l\+\(color-l\)\*([\d.]+)")[0]
GAIN_EXT = nombre(r"else ge=([\d.]+);")[0]  # exposition du dehors vu de l'intérieur
CIEL_DEHORS, CIEL_DEDANS = nombre(r"g\.value=ici\.ext\?([\d.]+):([\d.]+)")
FOV = 70
ENDUITS = {k: float(v) for k, v in re.findall(r"(\w+):\[([\d.]+),[01]\]", re.search(r"const ENDUITS=\{(.*?)\};", APP).group(1))}


def agx(c: np.ndarray, expo: float) -> np.ndarray:
    """courbe de l'application : AgX de three.js et contraste ajouté ; entrée linéaire, sortie linéaire bornée à 0-1"""
    M = lambda m, v: v @ np.array(m, "f4").T
    vers2020 = [[0.6274, 0.3293, 0.0433], [0.0691, 0.9195, 0.0113], [0.0164, 0.0880, 0.8956]]
    de2020 = [[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]]
    entre = np.array([[0.856627153315983, 0.137318972929847, 0.11189821299995], [0.0951212405381588, 0.761241990602591, 0.0767994186031903], [0.0482516061458583, 0.101439036467562, 0.811302368396859]]).T
    sort = np.array([[1.1271005818144368, -0.1413297634984383, -0.14132976349843826], [-0.11060664309660323, 1.157823702216272, -0.11060664309660294], [-0.016493938717834573, -0.016493938717834257, 1.2519364065950405]]).T
    c = M(entre, M(vers2020, np.maximum(c, 0) * expo))
    c = np.clip((np.log2(np.maximum(c, 1e-10)) + 12.47393) / (4.026069 + 12.47393), 0, 1)
    x2 = c * c
    x4 = x2 * x2
    c = 15.5 * x4 * x2 - 40.14 * x4 * c + 31.96 * x4 - 6.868 * x2 * c + 0.4298 * x2 + 0.1191 * c - 0.00232
    c = np.maximum(c, 0) ** CONTRASTE
    l = (c @ np.array([0.2126, 0.7152, 0.0722], "f4"))[..., None]
    c = M(sort, l + (c - l) * SATURATION)
    return np.clip(M(de2020, np.maximum(c, 0) ** 2.2), 0, 1)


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
    """vitres, verre dépoli et miroirs ; vu de l'intérieur, le dehors traverse la vitre assombri comme dans l'application"""
    def noeud(nt: object, t: str, **k):
        n = nt.nodes.new(t)
        for a, v in k.items():
            n.inputs[a].default_value = v
        return n

    def claire(nt: object):
        clair, voit = noeud(nt, "ShaderNodeBsdfTransparent", Color=(0.985, 0.99, 0.985, 1)), noeud(nt, "ShaderNodeBsdfTransparent", Color=(FILTRE[0],) * 3 + (1,))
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


def lointain(c: object, w: int, h: int, force: float) -> np.ndarray:
    """panorama derrière la maison, vu par la caméra c : même projection que le dôme de l'application ; valeurs linéaires 0-1"""
    im = np.asarray(Image.open(RACINE + "/assets/paysage/ete.jpg").convert("RGB"), "f4") / 255
    im = s2l(im)
    k = math.tan(math.radians(FOV / 2))
    u, v = np.meshgrid(((np.arange(w) + 0.5) / w * 2 - 1) * k * w / h, (1 - (np.arange(h) + 0.5) / h * 2) * k)
    d = np.stack([u, v, -np.ones_like(u)], 2) @ np.array(c.matrix_world.to_3x3()).T
    d /= np.linalg.norm(d, axis=2, keepdims=True)
    e = np.degrees(np.arcsin(np.clip(d[..., 2], -1, 1)))
    f = np.where(e > 50, (90 - e) / 400, np.where(e > -35, 0.1 + (50 - e) * 0.82 / 85, 0.92 - (e + 35) * 0.08 / 55))
    a = np.arctan2(-d[..., 1], d[..., 0]) / (2 * math.pi) + 0.5
    import cv2

    x = cv2.remap(np.concatenate([im, im[:, :8]], 1), (a * im.shape[1] - 0.5).astype("f4"), (f * im.shape[0] - 0.5).astype("f4"), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return np.clip(x * force, 0, 1)


def photo(vue: str, w: int, h: int, spp: int, sortie: str) -> None:
    z, i = vue[0], int(vue[1:])
    nom, p, q = VIEWS[z][i]
    dehors = z == "X"
    FILTRE_N.default_value = (1, 1, 1, 1) if dehors else (GAIN_EXT, GAIN_EXT, GAIN_EXT, 1)
    sol = altitude(p[0], p[1], ZH[z] + p[2] + 0.1)
    sol = sol if sol > -5 else ZH[z] + p[2]
    oeil = min(1.62, ridge - sl * abs(p[0] - 5) - 0.13 - sol) if z == "C" else 1.62
    cam = V((p[0], p[1], sol + max(0.8, oeil)))
    vise = V((q[0], q[1], ZH[z] + q[2] + (max(0.8, oeil) - oeil)))
    c = bpy.data.cameras.new("photo")
    o = bpy.data.objects.new("photo", c)
    sc.collection.objects.link(o)
    sc.camera = o
    c.sensor_fit, c.angle, c.clip_start, c.clip_end = "VERTICAL", math.radians(FOV), 0.03, 900
    o.location, o.rotation_euler = cam, (vise - cam).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    r = sc.render
    r.film_transparent, r.resolution_x, r.resolution_y, r.resolution_percentage = True, w, h, 100
    C.samples, C.use_adaptive_sampling, C.adaptive_threshold = spp, True, 0.02
    C.use_denoising, C.denoising_input_passes, C.denoising_prefilter = True, "RGB_ALBEDO_NORMAL", "ACCURATE"
    C.max_bounces, C.diffuse_bounces, C.glossy_bounces, C.transparent_max_bounces = 10, 6, 4, 16
    r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = "OPEN_EXR", "RGBA", "32"
    f = O + f"photo-{vue}.exr"
    r.filepath = f
    t = time.time()
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f, check_existing=False)
    a = np.empty(w * h * 4, "f4")
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    a = a.reshape(h, w, 4)[::-1]
    filtre = 1.0 if dehors else GAIN_EXT
    ciel = np.clip((1 - a[..., 3:]) / filtre, 0, 1)  # part du ciel dans le pixel, à travers la vitre ou non
    plein_ = np.maximum(1 - ciel, 1e-3)
    img = agx(a[..., :3] / plein_ * WB["ext" if dehors else "int"], EXPO[z]) * plein_ + lointain(o, w, h, CIEL_DEHORS if dehors else CIEL_DEDANS) * ciel
    os.makedirs(os.path.dirname(sortie), exist_ok=True)
    Image.fromarray((l2s(img) * 255 + 0.5).clip(0, 255).astype("uint8")).save(sortie, quality=90, method=6)
    bpy.data.objects.remove(o)
    print("PHOTO", vue, nom, round(time.time() - t), "s", os.path.getsize(sortie) // 1024, "Ko", flush=True)


if __name__ == "__main__":
    neige(False)
    FILTRE = [GAIN_EXT]
    matieres()
    vitrages()
    _t = next(n for n in bpy.data.materials["vitre-claire"].node_tree.nodes if n.type == "BSDF_TRANSPARENT" and abs(n.inputs[0].default_value[0] - GAIN_EXT) < 1e-4)
    FILTRE_N = _t.inputs[0]
    L_, H_ = (int(v) for v in ARGS.taille.split("x"))
    for v_ in ARGS.vues:
        photo(v_, L_, H_, ARGS.spp, (ARGS.sortie or RACINE + "/core/lighting/photos/") + v_ + ".webp")
