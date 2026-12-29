"""Fiche de relevé d'une page A4, à imprimer : ce que le propriétaire mesure lui-même, avec un croquis par mesure.
Tout vient du champ « releve » de core/data/validations.json : python3 scripts/fiche_releve.py -> docs/fiche-de-releve.html"""
import re

from commun import R, lire
from plans_svg import mesures

GRIS, OCRE, EAU = "#8f9490", "#b06a00", "#2374c6"
b = lambda x, y, l, h, f=GRIS, t="none": f'<rect x="{x}" y="{y}" width="{l}" height="{h}" fill="{f}" stroke="{t}" stroke-width="1"/>'
l = lambda d, c="#33473e", w=1.3, e="": f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}"{e}/>'
m = lambda x0, y0, x1, y1: f'<path d="M{x0} {y0}L{x1} {y1}" stroke="{OCRE}" stroke-width="1.7" marker-start="url(#f)" marker-end="url(#f)"/>'  # la mesure à prendre
t = lambda x, y, s, c="#5c5344", a="middle": f'<text x="{x}" y="{y}" font-size="8" text-anchor="{a}" fill="{c}">{s}</text>'
fen = lambda x, y, w, h: b(x, y, w, h, "#dcedf2", "#33473e") + l(f"M{x + w / 2} {y}v{h}", w=1)
terre = lambda y, x0=0, x1=150: b(x0, y, x1 - x0, 80 - y, "url(#t)")

CROQUIS = {  # 150 × 80, un dessin par clé « croquis »
    "faitage": l("M8 58L75 10L142 58", w=3) + b(8, 66, 134, 7) + m(75, 65, 75, 14) + t(28, 62, "plancher"),
    "tremie": b(6, 10, 138, 62, "#dedbd2") + b(36, 28, 78, 27, "#fff", "#33473e") + "".join(l(f"M{x} 28v27", "#c9bfae", 1) for x in range(46, 112, 10)) + m(36, 21, 114, 21) + m(123, 28, 123, 55),
    "etage": b(6, 10, 48, 9) + b(98, 10, 46, 9) + b(6, 66, 138, 9) + m(76, 65, 76, 11) + l("M54 10H98", OCRE, 1, ' stroke-dasharray="3 3"') + t(30, 7, "combles") + t(26, 62, "2e étage"),
    "seuil": terre(48, 0, 46) + b(46, 48, 20, 28, "#a7a59c") + b(66, 66, 78, 10) + l("M52 48V6h8v42", w=1.6) + l("M66 48H104", OCRE, 1, ' stroke-dasharray="3 3"') + m(92, 49, 92, 65) + t(24, 44, "dehors") + t(120, 62, "dalle brute") + t(80, 14, "porte", a="start"),
    "dalle": b(6, 28, 92, 26) + l("M98 28v26", w=2) + m(110, 28, 110, 54) + t(50, 22, "dessus") + t(50, 65, "dessous") + t(131, 44, "trémie"),
    "plafond": b(6, 6, 138, 9) + b(6, 66, 138, 9) + m(75, 65, 75, 16) + t(32, 25, "dessous de dalle") + t(32, 62, "dessus de dalle"),
    "mur": b(6, 24, 46, 32, "#a7a59c") + b(98, 24, 46, 32, "#a7a59c") + l("M52 40H98", "#7fb3c4", 3) + m(75, 25, 75, 55) + t(75, 17, "dehors") + t(75, 70, "dedans"),
    "fenetre": fen(52, 14, 48, 30) + b(6, 70, 138, 5) + m(52, 8, 100, 8) + m(108, 14, 108, 44) + m(38, 45, 38, 69) + t(128, 66, "sol"),
    "terre": b(6, 4, 138, 60, "#e6e2d8") + fen(56, 12, 38, 24) + terre(56) + m(75, 37, 75, 55) + t(26, 50, "dehors"),
    "lucarne": l("M8 72L75 8L142 72", w=3) + fen(60, 32, 30, 32) + m(60, 26, 90, 26) + m(98, 32, 98, 64) + b(8, 72, 134, 4),
    "souche": l("M6 66L144 36", w=3.4) + b(58, 18, 32, 37, "#c9c3b4", "#33473e") + b(55, 14, 38, 4) + m(58, 8, 90, 8) + m(101, 16, 101, 44) + t(26, 52, "toit"),
    "porte": b(6, 6, 24, 70, "#a7a59c") + b(120, 6, 24, 70, "#a7a59c") + l("M30 12H120", w=2) + l("M30 14L41 22V75L30 70M120 14L109 22V75L120 70", "#6b4d31", 1.4) + m(42, 48, 108, 48),
    "garage": b(6, 6, 138, 7) + b(68, 13, 14, 11) + b(6, 70, 138, 6) + b(138, 13, 6, 57, "#a7a59c") + b(6, 13, 5, 57, "#6b4d31") + m(75, 25, 75, 69) + m(12, 60, 137, 60) + t(100, 22, "poutre"),
    "fraiseuse": b(30, 44, 78, 7, "#4c7657") + b(56, 51, 28, 19, "#4c7657") + b(60, 10, 20, 34, "#4c7657") + b(46, 20, 14, 12, "#4c7657") + m(30, 76, 108, 76) + m(122, 10, 122, 70) + m(90, 41, 110, 27),
    "garde-corps": b(6, 68, 138, 7) + b(30, 18, 104, 4, "#6b4d31") + b(30, 58, 104, 3, "#6b4d31") + "".join(b(x, 22, 3, 36, "#6b4d31") for x in range(34, 132, 16)) + m(18, 19, 18, 67) + m(70, 40, 81, 40),
    "arrivees": terre(54) + l("M22 76V28", EAU, 3) + f'<path d="M22 9c5 7 7 9 7 12a7 7 0 0 1 -14 0c0 -3 2 -5 7 -12z" fill="{EAU}"/>' + l("M66 38V71H92", "#7d5230", 5) + b(110, 6, 24, 30, "#fff", "#33473e") + l("M123 10l-6 11h9l-5 11", "#d99a00", 1.8) + t(33, 26, "eau", a="start") + t(74, 46, "égout", a="start") + t(122, 46, "compteur"),
}
MARQUE = '<svg width="0" height="0" style="position:absolute"><defs><marker id="f" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#b06a00"/></marker><pattern id="t" width="7" height="7" patternUnits="userSpaceOnUse"><rect width="7" height="7" fill="#e9dcc0"/><path d="M-1 8L8 -1" stroke="#cdb482" stroke-width="1"/></pattern></defs></svg>'
STYLE = """@page{size:A4;margin:0}*{box-sizing:border-box;margin:0}body{font:8.6pt/1.28 system-ui,sans-serif;color:#20302b;background:#e9e6df}
main{width:210mm;height:297mm;margin:6mm auto;padding:9mm 10mm 7mm;background:#fff;display:flex;flex-direction:column;gap:3mm}
header{display:flex;justify-content:space-between;align-items:end;gap:8mm}h1{font-size:17pt;line-height:1.1}header p{color:#4c5d56;margin-top:1mm}
.qui{white-space:nowrap;color:#4c5d56;line-height:2}.qui b{display:inline-block;width:34mm;border-bottom:.3mm solid #9aa39f;font-weight:400}
.grille{flex:1;display:grid;grid-template-columns:repeat(4,1fr);grid-auto-rows:1fr;gap:2.2mm}
.m{border:.3mm solid #c9c3b4;border-radius:1.6mm;padding:1.6mm 1.9mm 1.5mm;display:flex;flex-direction:column}.m svg{width:86%;height:auto;display:block;margin:0 auto 1mm}
.m h2{font-size:8.8pt;line-height:1.2}.m h2 i{display:inline-block;min-width:4.6mm;padding:0 .8mm;border-radius:2.3mm;background:#b06a00;color:#fff;font-style:normal;text-align:center;margin-right:1mm}
.m p{color:#4c5d56;font-size:7.7pt;margin-top:.6mm}.m .s{margin-top:auto;padding-top:1mm;font-size:8.2pt;color:#b06a00;font-weight:600}.m .v{display:flex;gap:1.4mm;align-items:end;font-size:8.2pt;font-weight:600}.m .v b{flex:1;border-bottom:.35mm solid #20302b;height:5.6mm}
.reste{font-size:7.7pt;border-top:.3mm solid #c9c3b4;padding-top:1.8mm;columns:2;column-gap:6mm}.reste p{break-inside:avoid;margin-bottom:.8mm}
@media print{body{background:#fff}main{margin:0}}"""


def fiche() -> str:
    V, M = lire("core/data/validations.json"), mesures()
    perdus = {q["croquis"] for _, _, q in M} ^ set(CROQUIS)
    assert not perdus, f"croquis sans mesure, ou mesure sans croquis : {perdus}"
    cases = "".join(f'<div class="m"><svg viewBox="0 0 150 80">{CROQUIS[q["croquis"]]}</svg><h2><i>{i}</i>{q["mesure"]}</h2><p>{q["change"]}</p><div class="s">Supposé : {q["suppose"]}</div><div class="v">Mesuré : <b></b></div></div>' for i, _, q in M)
    reste = [p for p in V["points"] if not p.get("releve")]
    listes = "".join(f'<p><b style="color:{c}">{nom}</b> : {" ; ".join(p["titre"][0].lower() + p["titre"][1:] for p in L)}.</p>' for k, (c, nom) in V["types"].items() if (L := [p for p in reste if p["type"] == k]))
    propre = lambda s: re.sub(r" ([:;?»])", "\u00a0\\1", s).replace("« ", "«\u00a0")  # la ponctuation ne passe jamais à la ligne toute seule
    return propre(f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Fiche de relevé</title><style>{STYLE}</style></head><body>{MARQUE}<main>'
            f'<header><div><h1>Fiche de relevé</h1><p>{len(M)} mesures à prendre sur place. Chacune remplace une valeur supposée du projet : la flèche ocre montre quoi mesurer, le trait noir attend le chiffre. Mesurer deux fois, en centimètres ; noter aussi ce qui surprend. Les numéros sont ceux de la coupe de la maison.</p></div>'
            f'<div class="qui">Le <b></b><br>Par <b></b></div></header><section class="grille">{cases}</section><p><b>Les autres points à vérifier</b> demandent un professionnel ou la mairie ; leur détail est dans la visite, vue « À vérifier ».</p><section class="reste">{listes}</section></main></body></html>\n')


if __name__ == "__main__":
    open(R + "docs/fiche-de-releve.html", "w", encoding="utf-8", newline="\n").write(fiche())
    print("fiche de relevé :", len(mesures()), "mesures")
