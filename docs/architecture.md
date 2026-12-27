# Architecture technique

## Chaîne
```
core/data/*.json ─┐
core/model/*.py ──┴─ pipeline/geometrie.py (Blender) ─► core/geometry/geometrie.npz ─┬─► pipeline/donnees.py ─► core/generated/*.json (calques.py et indicateurs.py compris)
assets/ ─ pipeline/textures.py ─► .cache/t ──────────────────────────────────────────┼─► pipeline/web.py     ─► standalone/site/
pipeline/bake.py (Cycles) ─► .cache/bk ─ pipeline/lumiere.py ─► core/lighting/ ──────┴─► pipeline/glb.py     ─► exports/*.glb
pipeline/photos.py (Cycles) ─► core/lighting/photos/*.webp ─► pipeline/web.py
pipeline/tissus.py (Blender) ─► assets/tissus.npz ─► core/model/house.py
pipeline/paysage_donnees.py (IGN, connexion) ─► assets/paysage/donnees.npz, core/data/environs.json ─ pipeline/paysage.py ─► assets/paysage/{ete,hiver}.jpg
```
Blender ne sert qu'aux étapes `geometrie.py`, `bake.py` et `photos.py`. Le reste demande numpy, pillow, scipy, shapely, opencv. Le paysage est déjà calculé : ne le refaire que si les données ou les couleurs changent.

## Fichiers
| Fichier | Rôle |
|---|---|
| `core/model/lib.py` | matières (`mat`), primitives planes (`poly`, `rect`, `box`, `wall`), formes denses (`soft`, `pillow`, `sweep`, `lathe`, `loft`, `rbox`), modèles importés (`ph`), collisions (`solid`), lumières |
| `core/model/objets.py`, `pieces.py` | identité des objets et paramètres ; liste des pièces et de leurs surfaces |
| `core/model/house.py`, `equipements.py` | meubles, cuisines et sanitaires ; ski, garage, vélos, technique, prises (`mural` refuse un appareil posé hors d'un mur) |
| `core/model/atelier.py`, `vehicules.py` | machines et outils de l'atelier, dont la fraiseuse Z1C ; voitures |
| `core/model/gros_oeuvre.py` | murs extérieurs, baies, portes vers l'extérieur, garages sous terrasse, sols praticables |
| `core/model/niveau_{rdc,n1,n2,combles}.py` | cloisons, mobilier et équipements de chaque niveau |
| `core/model/exterieur.py`, `voisinage.py`, `environs.py` | façades, toit, abords, terrain, neige ; maisons voisines ; relief, routes et maisons jusqu'à 115 m |
| `core/model/plan.py` | assemblage des niveaux ; `VIEWS` points de vue (nom, position, visée, cadrage facultatif), `PRISE` cadrage par défaut ; `ROOMS` pièces |
| `core/data/reseaux.json`, `validations.json`, `etat-initial.json` | tracés techniques ; points à faire valider ; chiffres de la version 1.0.0 |
| `pipeline/calques.py`, `indicateurs.py` | vues à thème ; chiffres avant et après |
| `pipeline/scene.py`, `sortie.py` | scène Blender, soleil, ciel, dépliage ; lecture et écriture de la géométrie |
| `pipeline/photos.py` | images calculées aux points de vue ; lit dans `app.js` l'exposition, la balance des blancs et la courbe de contraste, pour se superposer à la vue 3D |
| `pipeline/lumiere.py` | retire le soleil direct, que l'application dessine ; débruitage par îlot, en valeurs linéaires ; ne garde que les nuances présentes dans les deux moitiés du calcul ; rend leur lumière aux sommets noyés dans un autre objet |
| `pipeline/tissus.py` | plis des coussins, couettes, plaids et serviettes, par simulation ; à relancer seulement pour changer ces plis |
| `pipeline/glb.py` | les trois GLB, sans Blender ; écrit la maison sans lumière si celle-ci date d'une autre géométrie |
| `assets/textures/genere_sols.py`, `genere_objets.py` | textures dessinées pour le projet : sols et enduits ; reliures, tapis berbère, osier, couvertures, et tableaux tirés de la photo aérienne IGN |
| `scripts/navigateur.py` | pilote un navigateur installé, sans fenêtre, pour les captures et l'essai three.js |
| `standalone/src/app.js` | moteur de visite ; `index.html` interface et textes ; `images.json` numéros stables des images |

## Géométrie
Zones : `G` rez-de-chaussée, `A` 1er, `B` 2e, `C` combles, `X` extérieur, `N` neige. Deux familles. Les **faces planes** (`patches`) reçoivent une carte de lumière par niveau (UV `u1`). Les **formes denses** (`dense`) reçoivent une lumière par sommet. Les portes sont des maillages à part, relatifs à leur charnière, posés fermés. Chaque face garde l'indice de son objet. Couettes, plaids et serviettes viennent de simulations de tissu : celles des coussins et des jetés sont enregistrées (`assets/tissus.npz`), les autres refaites à chaque calcul, à l'identique avec la même version de Blender.

`wall(zone,x0,y0,x1,y1,z0,z1, op=[(a0,a1,z0,z1)], neg=, pos=)` : mur avec ouvertures ; `neg` matière côté sud ou ouest, `pos` côté nord ou est. `place(k,tx,ty)` : repère local tourné de k quarts de tour.

## Rendu de l'application
three.js 0.170. La lumière diffuse (ciel, lampes, rebonds) est précalculée ; le soleil direct est la seule lampe en temps réel (`soleils`, même direction et même force que dans `scene.py`) : deux cartes d'ombre, fine autour de la maison et large au-delà, redessinées seulement quand une porte bouge ou que la neige change ; le bord de l'ombre s'élargit avec la distance de l'obstacle. Caméra arrêtée, vingt vues décalées d'une fraction de pixel sont moyennées (`repos`), puis l'image calculée se pose si elle existe (`photos`). Balance des blancs : `wb` ; grain et salissures des enduits : `ENDUITS`. Cartes en sRGB, plage 0–4, multipliées par 4π, enregistrées sans perte dedans (une compression avec pertes tache les murs unis de rose et de vert) ; sommets en racine carrée. Lecture bicubique des cartes. Reflets : une capture d'environnement par pièce, projetée sur la boîte de la pièce. Courbe AgX un peu plus contrastée. Miroirs plans, redessinés seulement s'ils sont en vue. L'image n'est redessinée que si la caméra, une porte, l'exposition ou l'affichage changent (`empreinte`, `frais`) : au repos, le processeur graphique ne travaille pas. Tout nouvel effet animé doit donc entrer dans `empreinte` ou remettre `frais` à 3. Lointain : panorama à lignes resserrées au zénith et au sol, même loi dans `paysage.py` et dans l'application. Exposition 4,2 à 4,6 dedans, 1,15 dehors. Ces réglages appartiennent à l'application, pas au modèle.

Séparation modèle / application : le modèle (`core/`) ne connaît pas l'application. L'application, elle, dépend du format `maison.json` + `maison.bin` écrit par `web.py`, et non du GLB. C'est la seule dette de séparation : la passer au GLB est possible, mais demanderait de refaire ses shaders de lumière.

## Modifier
**Un meuble** : le trouver par son identifiant dans `core/model/`, changer ses paramètres et sa collision `solid(...)` ou `solids.append(...)`. **Un nouvel objet** : `ob('n1-nouvel-objet','Nom','mobilier')` puis la géométrie, puis `npm run ids:sync`. **Une cote, une baie, une cloison principale, l'escalier** : `building.json`. Certains meubles ont des coordonnées fixes : contrôler les voisins sur `docs/plans/`. **Une matière** : `mat(...)` dans `lib.py`.

Puis :
```
python3 pipeline/prev.py A 2          # aperçu Cycles sans précalcul (A, B, C, G ou X)
python3 pipeline/geometrie.py         # 2 à 3 min
python3 tests/test_parois.py && python3 tests/test_navigation.py
python3 pipeline/bake.py A 72 256 32  # précalcul de l'étage touché, 30 à 60 min (X et N : 48 144 32) ; dernier nombre : soleil direct, à refaire seul par « A 0 0 32 ». Plusieurs étages : AB. MAISON_THREADS=4 pour en lancer deux de front
python3 pipeline/bake_piece.py G 0.45,4.05,4.35,6.6  # à la place de bake.py quand une seule pièce change et que .cache/bk contient le dernier calcul de l'étage : une dizaine de minutes
python3 pipeline/lumiere.py A         # plusieurs étages : A B, séparés par une espace
python3 pipeline/photos.py --enregistre .cache/maison.blend        # scène complète, une fois après chaque modification, 2 à 9 min
python3 pipeline/photos.py A0 A2 --scene .cache/maison.blend       # images calculées des points de vue touchés (étage et rang dans VIEWS), 6 min chacune
python3 pipeline/photos.py A0 --redeveloppe --ev 0.05              # reprend l'exposition sans recalculer
npm run build:data && npm run ids && npm run validate && npm run build:web && npm start
```
B et C se voient par la trémie : recalculer les deux si l'un change près de l'escalier. Une modification sur un étage déplace les cartes de cet étage seulement.

Changer uniquement une couleur, une texture, un texte ou un comportement ne demande pas de précalcul, mais `geometrie.py` est nécessaire pour les matières (elles y sont enregistrées), et les images calculées où elles se voient sont à refaire.

## Tests
| Commande | Contrôle |
|---|---|
| `npm run validate` | schémas, identifiants, repère, dimensions, objets, ressources, lumière |
| `python3 tests/test_navigation.py` | toute la maison accessible à pied, logements séparés, 52 cm au moins jusque devant chaque équipement et chaque fenêtre |
| `python3 tests/test_parois.py` | aucune paroi absente ou vue de dos, par lancer de rayons |
| `npm run validate:full` | en plus : GLB, validateur Khronos, marche simulée dans toutes les pièces |
| `python3 tests/test_echanges.py` | outils du village : installation, mise à jour, refus, retour en arrière |
| `python3 tests/test_glb_three.py` | paquet d'intégration chargé dans Chrome |
| `npm run compare:original` | écarts avec la version 1.0.0 publiée ; tout diffère depuis la refonte, utile seulement après un retour en arrière |

## Publier l'artefact claude.ai
Les fichiers de `standalone/site/` forment l'artefact. N'envoyer que les fichiers changés, garder l'artefact privé.
