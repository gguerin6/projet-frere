# Architecture technique

## Chaîne
```
core/data/building.json ─┐
core/model/house.py ─────┼─ pipeline/geometrie.py (Blender) ─► core/geometry/geometrie.npz ─┬─► pipeline/donnees.py ─► core/generated/*.json
core/model/plan.py ──────┘                                                                 ├─► pipeline/web.py     ─► standalone/site/
assets/ ─ pipeline/textures.py ─► .cache/t ────────────────────────────────────────────────┤
pipeline/bake.py (Cycles) ─► .cache/bk ─ pipeline/lumiere.py ─► core/lighting/ ────────────┴─► pipeline/glb.py     ─► exports/*.glb
```
Blender ne sert qu'aux deux étapes `geometrie.py` et `bake.py` (ainsi qu'à `prev.py`). Le reste demande numpy, pillow, scipy, shapely.

## Fichiers
| Fichier | Rôle |
|---|---|
| `core/model/lib.py` | matières (`mat`), primitives planes (`poly`, `rect`, `box`, `wall`), formes denses (`soft`, `pillow`, `sweep`, `lathe`, `loft`, `rbox`), modèles importés (`ph`), collisions (`solid`), lumières |
| `core/model/house.py` | extérieur (`outer`), fenêtres, portes, et meubles : `sofa`, `bed`, `chair`, `kitchen`, `bath`, `wardrobe`… |
| `core/model/plan.py` | les quatre niveaux, dans l'ordre ; `VIEWS` points de vue ; `ROOMS` pièces |
| `core/model/objets.py` | identité des objets, enregistrement des paramètres |
| `pipeline/scene.py` | scène Blender, dépliage des cartes de lumière, soleil, ciel |
| `pipeline/sortie.py` | lecture et écriture de la géométrie, corrections communes |
| `standalone/src/app.js` | moteur de visite ; `index.html` interface et textes ; `images.json` numéros stables des images |

## Géométrie
Deux familles. Les **faces planes** (`patches`) reçoivent une carte de lumière par niveau (UV `u1`). Les **formes denses** (`dense`) reçoivent une lumière par sommet. Les portes sont des maillages à part, relatifs à leur charnière, posés fermés. Chaque face garde l'indice de son objet. La couette est une simulation de tissu, identique d'un calcul à l'autre avec la même version de Blender.

`wall(zone,x0,y0,x1,y1,z0,z1, op=[(a0,a1,z0,z1)], neg=, pos=)` : mur avec ouvertures ; `neg` matière côté sud ou ouest, `pos` côté nord ou est. `place(k,tx,ty)` : repère local tourné de k quarts de tour.

## Rendu de l'application
three.js 0.170. Lumière précalculée seule : pas de lampe temps réel. Cartes en sRGB, plage 0–4, multipliées par 4π ; sommets en racine carrée. Reflets : une capture d'environnement par pièce, projetée sur la boîte de la pièce. Courbe AgX un peu plus contrastée. Miroirs plans. Exposition 4,2 à 4,6 dedans, 1,15 dehors. Ces réglages appartiennent à l'application, pas au modèle.

Séparation modèle / application : le modèle (`core/`) ne connaît pas l'application. L'application, elle, dépend du format `maison.json` + `maison.bin` écrit par `web.py`, et non du GLB. C'est la seule dette de séparation : la passer au GLB est possible, mais demanderait de refaire ses shaders de lumière.

## Modifier
**Un meuble** : le trouver par son identifiant dans `plan.py`, changer ses paramètres et sa collision `solid(...)` ou `solids.append(...)`. **Un nouvel objet** : `ob('n1-nouvel-objet','Nom','mobilier')` puis la géométrie, puis `npm run ids:sync`. **Une cote, une baie, une cloison principale, l'escalier** : `building.json`. Certains meubles ont des coordonnées fixes : contrôler les voisins sur `docs/plans/`. **Une matière** : `mat(...)` dans `lib.py`.

Puis :
```
python3 pipeline/prev.py A 2          # aperçu Cycles sans précalcul (A, B, C, G ou X)
python3 pipeline/geometrie.py
python3 pipeline/bake.py A 56 256     # précalcul de l'étage touché, 10 à 25 min sur 2 cœurs ; réécrit aussi la géométrie
python3 pipeline/lumiere.py A
npm run build:data && npm run ids && npm run validate && npm run build:web && npm start
```
B et C se voient par la trémie : recalculer les deux si l'un change près de l'escalier. Une modification sur un étage déplace les cartes de cet étage seulement.

Changer uniquement une couleur, une texture, un texte ou un comportement ne demande pas de précalcul, mais `geometrie.py` est nécessaire pour les matières (elles y sont enregistrées).

## Tests
| Commande | Contrôle |
|---|---|
| `npm run validate` | schémas, identifiants, repère, dimensions, objets, ressources, lumière |
| `npm run validate:full` | en plus : GLB, validateur Khronos, marche simulée dans toutes les pièces |
| `python3 tests/test_echanges.py` | outils du village : installation, mise à jour, refus, retour en arrière |
| `python3 tests/test_glb_three.py` | paquet d'intégration chargé dans Chrome |
| `npm run compare:original` | fidélité à la version publiée |

## Publier l'artefact claude.ai
Les fichiers de `standalone/site/` forment l'artefact. N'envoyer que les fichiers changés, garder l'artefact privé.
