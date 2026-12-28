# Architecture technique

## Chaîne
```
core/data/*.json ─┐
core/model/*.py ──┴─ pipeline/geometrie.py (Blender) ─► core/geometry/geometrie.npz ─┬─► pipeline/donnees.py ─► core/generated/*.json (calques.py et indicateurs.py compris)
assets/ ─ pipeline/textures.py ─► .cache/t ──────────────────────────────────────────┼─► pipeline/web.py     ─► standalone/site/
pipeline/bake.py (Cycles) ─► .cache/bk ─ pipeline/lumiere.py ─► core/lighting/ ──────┴─► pipeline/glb.py     ─► exports/*.glb
pipeline/bake_local.py (Cycles) ─► core/lighting/portes.npz ─► pipeline/web.py
pipeline/photos.py (Cycles) ─► core/lighting/expositions.json, core/lighting/photos/*.webp ─► pipeline/web.py
core/data/tours.json ─ pipeline/tours.py (Cycles) ─► core/lighting/tours/*.webp ─► pipeline/web.py
core/model/textile.py (simulation, une seule fois par recette) ─► assets/tissus.npz ─► core/model/house.py
pipeline/paysage_donnees.py (IGN, connexion) ─► assets/paysage/donnees.npz, core/data/environs.json ─ pipeline/panorama.py (Cycles) ─► assets/paysage/{ete,hiver}.jpg
pipeline/arbres.py --planche (Cycles) ─► assets/textures/projet_arbres/{ete,hiver}.webp
```
Blender ne sert qu'aux étapes `geometrie.py`, `bake.py`, `bake_piece.py`, `bake_local.py`, `photos.py`, `tours.py`, `panorama.py` et `arbres.py`. Le reste demande numpy, pillow, scipy, shapely, opencv. Le paysage est déjà calculé : ne le refaire que si les données ou les couleurs changent. Celui d'hiver est enregistré à un quart de sa clarté, sinon la neige au soleil serait blanche et plate ; l'application et les images la lui rendent (`PAYSAGE`, `sortie.py`).

## Fichiers
| Fichier | Rôle |
|---|---|
| `core/model/lib.py` | matières (`mat`), primitives planes (`poly`, `rect`, `box`, `wall`), formes denses (`soft`, `pillow`, `sweep`, `lathe`, `loft`, `rbox`), modèles importés (`ph`), collisions (`solid`), lumières |
| `core/model/objets.py`, `pieces.py` | identité des objets et paramètres ; liste des pièces et de leurs surfaces |
| `core/model/house.py`, `equipements.py` | meubles, cuisines et sanitaires ; ski, garage, vélos, technique, prises (`mural` refuse un appareil posé hors d'un mur) |
| `core/model/atelier.py`, `vehicules.py` | machines et outils de l'atelier, dont la fraiseuse Z1C ; voitures |
| `core/model/gros_oeuvre.py` | murs extérieurs, baies, portes vers l'extérieur, volume sous la terrasse, sols praticables |
| `core/model/niveau_{rdc,n1,n2,combles}.py` | cloisons, mobilier et équipements de chaque niveau |
| `core/model/exterieur.py`, `voisinage.py`, `environs.py` | façades, toit, abords, terrain, neige ; maisons voisines ; relief, routes et maisons jusqu'à 115 m |
| `core/model/plan.py` | assemblage des niveaux ; `VIEWS` points de vue (nom, position, visée, cadrage facultatif), `PRISE` cadrage par défaut ; `ROOMS` pièces |
| `core/data/reseaux.json`, `validations.json`, `etat-initial.json` | tracés techniques et liste des appareils à raccorder (contrôlée par `npm run validate`) ; points à faire valider ; chiffres de la version 1.0.0 |
| `pipeline/calques.py`, `indicateurs.py` | vues à thème ; chiffres avant et après |
| `pipeline/scene.py`, `sortie.py` | scène Blender, soleil, ciel, dépliage ; lecture et écriture de la géométrie |
| `pipeline/geometrie.py` | écrit la géométrie ; `--garde GABCXN` conserve les formes denses déjà enregistrées de ces étages ; `reprend` les remet dans la scène avant un calcul de lumière ou une image, et s'arrête si un meuble a changé de plus de 3 cm sans que ce fichier ait été refait |
| `pipeline/bake_local.py` | lumière d'un seul endroit, à partir des cartes enregistrées : une pièce, ou les abords de chaque porte dans son autre position |
| `pipeline/photos.py` | images calculées aux points de vue ; mesure aussi l'exposition et la balance des blancs de chaque pièce, que l'application reprend ; lit dans `app.js` le contraste et la saturation ; retire de la scène les plaques qui ferment le haut des murs dans la maquette (`cap`), qui débordent les façades de 3 mm |
| `core/data/tours.json`, `pipeline/tours.py` | vues à 360 degrés : lieux, passages de l'un à l'autre ; six images par point, avec les fonctions et la scène de `photos.py`, enregistrées dans l'ordre d'une texture cubique WebGL. L'exposition et le filtre des fenêtres suivent la direction du regard ; un débord de chaque face sur ses voisines efface les raccords |
| `pipeline/lumiere.py` | retire le soleil direct, que l'application dessine ; débruitage par îlot, en valeurs linéaires ; ne garde que les nuances présentes dans les deux moitiés du calcul ; rend leur lumière aux sommets noyés dans un autre objet |
| `pipeline/bouts.py` | lancé par `lumiere.py` : les objets longs et minces (manche de pelle, tube de vélo, barreau) n'ont de points de mesure qu'à leurs bouts, enfouis dans un raccord ; ils reprennent la lumière des points visibles voisins, comme la doublure des vestes ; les creux de la literie sont éclaircis (`plis`) |
| `core/model/textile.py` | coussins, assises, oreillers, couettes, plaids, vestes et rideaux par simulation de tissu ; chaque recette n'est calculée qu'une fois |
| `pipeline/matieres.py` | matières des images calculées : relief, usure, grain, arêtes adoucies ; une recette par matière du modèle |
| `pipeline/raccourci.py` | après le premier rebond, reprend la lumière déjà calculée (`.cache/bk/T*`) au lieu de la recalculer : images et passe fine bien plus rapides, même résultat |
| `pipeline/textures_hd.py` | facultatif : versions 4K des textures Poly Haven, dans `.cache/hd`, pour les seules images calculées ; `matieres.py` les prend si elles y sont |
| `pipeline/panorama.py`, `paysage.py` | lointain calculé en volume : relief, forêts, prairies, maisons, routes, brume ; données et couleurs du sol |
| `pipeline/arbres.py`, `core/model/arbres_proches.py` | conifères et touffes d'herbe modélisés par le code ; place des neuf arbres isolés près de la maison |
| `pipeline/herbe.py` | place, taille et lumière des touffes d'herbe que l'application dresse autour de la maison ; appelé par `web.py` |
| `pipeline/glb.py` | les trois GLB, sans Blender ; écrit la maison sans lumière si celle-ci date d'une autre géométrie |
| `assets/textures/genere_sols.py`, `genere_objets.py`, `genere_pierres.py` | textures dessinées pour le projet : sols et enduits ; reliures, tapis berbère, osier, couvertures, et tableaux tirés de la photo aérienne IGN ; pierre claire en dalles et plaque veinée |
| `scripts/navigateur.py` | pilote un navigateur installé, sans fenêtre, pour les captures et l'essai three.js |
| `standalone/src/app.js` | moteur de visite ; `index.html` interface et textes ; `images.json` numéros stables des images |

## Géométrie
Zones : `G` rez-de-chaussée, `A` 1er, `B` 2e, `C` combles, `X` extérieur, `N` neige. Deux familles. Les **faces planes** (`patches`) reçoivent une carte de lumière par niveau (UV `u1`). Les **formes denses** (`dense`) reçoivent une lumière par sommet. Les portes sont des maillages à part, relatifs à leur charnière, posés fermés. Chaque face garde l'indice de son objet. Les tissus viennent de simulations gardées dans `assets/tissus.npz` sous une clé tirée de leur recette : ils retombent à l'identique sur toute machine. Les modèles allégés, eux, diffèrent un peu de Windows à Linux : le calcul de la lumière reprend donc les formes de `core/geometry` au lieu de les refaire.

Le même modèle existe en deux finesses. L'application prend un point de tissu sur deux ou trois et des courbes simples ; les images calculées les prennent toutes (`MAISON_FIN=1`, fonction `fin` de `lib.py`). Faces planes, cotes et identifiants sont les mêmes.

`wall(zone,x0,y0,x1,y1,z0,z1, op=[(a0,a1,z0,z1)], neg=, pos=)` : mur avec ouvertures ; `neg` matière côté sud ou ouest, `pos` côté nord ou est. `place(k,tx,ty)` : repère local tourné de k quarts de tour.

## Rendu de l'application
three.js 0.170. La lumière diffuse (ciel, lampes, rebonds) est précalculée ; le soleil direct est la seule lampe en temps réel (`soleils`, même direction et même force que dans `scene.py`) : deux cartes d'ombre, fine autour de la maison et large au-delà, redessinées seulement quand une porte bouge ou que la neige change ; le bord de l'ombre s'élargit avec la distance de l'obstacle. La lumière diffuse, elle, est calculée portes dans leur position de départ ; autour de chaque vantail, `portes.npz` donne celle de l'autre position, rangée par `web.py` dans une image par étage (`PG` à `PC`) que l'application charge après le premier affichage ; elle passe de l'une à l'autre pendant le mouvement (`eclaire`). Caméra arrêtée, vingt vues décalées d'une fraction de pixel sont moyennées (`repos`), puis l'image calculée se pose si elle existe (`photos`). Grain et salissures des enduits : `ENDUITS`. Cartes en sRGB, plage 0–2 dedans et 0–4 dehors (`PLAGE`), enregistrées sans perte dedans (une compression avec pertes tache les murs unis de rose et de vert) ; sommets en racine carrée. Lecture bicubique des cartes. Reflets : une capture d'environnement par pièce, projetée sur la boîte de la pièce. Courbe AgX un peu plus contrastée. Miroirs plans, redessinés seulement s'ils sont en vue. L'image n'est redessinée que si la caméra, une porte, l'exposition ou l'affichage changent (`empreinte`, `frais`) : au repos, le processeur graphique ne travaille pas. Tout nouvel effet animé doit donc entrer dans `empreinte` ou remettre `frais` à 3. Lointain : panorama à lignes resserrées au zénith et au sol, même loi dans `panorama.py`, `photos.py` et l'application. Arbres isolés : plans découpés tournés vers la maison, une colonne de l'image par arbre ; en volume dans les images calculées.

Appareil photo : exposition et balance des blancs ne sont pas fixées à la main. `photos.py --expositions` les mesure dans chaque pièce, tous les 30 degrés, et à chaque point de vue ; l'application passe de l'une à l'autre en marchant (`regle`, `reg`), comme le fait l'œil. Vu de l'intérieur, le dehors garde sa propre exposition, sinon les fenêtres seraient blanches ; elle dépend de la direction (`dehors_vu` dans `sortie.py`, mesurée sur le panorama, commune aux images et à l'application) : à contre-jour, au sud, le paysage est plus sombre et s'expose davantage. `LOIN` est l'écart d'échelle entre le panorama et la lumière du modèle.

Reflets : une capture à 360° par pièce, deux si elle est en L (`sonde`, `parties`), ramenée aux murs de la pièce et fondue à la jonction (`reflet`). La cage d'escalier a la sienne au-dessus des marches, et sa boîte monte jusqu'au toit. Dehors, la prise est celle du côté où l'on se trouve : cour, terrasse ou arrière de la maison (`COTES`), ramenée à la hauteur du sol à cet endroit (`SOL_`) ; vu de dedans, c'est celle de la cour. Elle vaut pour le milieu de la pièce : un reflet net garde sa clarté, un reflet flou suit la lumière du point regardé et ne la dépasse guère, moins encore sur un métal brossé (`EPROUVE`). Comme dans Cycles, ce qu'une surface renvoie en reflet est retiré de sa part mate. Loi réglée sur treize images calculées ; `ACCORD` et `ACCORD_RUGOSITE` (`sortie.py`) corrigent les quelques matières qui s'en écartaient encore. Les lampes des images calculées y brillent, comme dans les miroirs, à la clarté que Cycles leur donne (`lampes` dans `web.py`), sauf les spots, dont le faisceau dirigé ne se voit que de dessous. Une vitre n'ajoute à la vue que son reflet, plus fort de biais. Un métal n'a pas de couleur diffuse et sort du précalcul à zéro : `bake.py` mesure sa lumière à part, sur des points blancs mats (`mates`), sans quoi robinets et poignées seraient éteints. Une maison du lointain n'a que quelques sommets par façade, souvent cachés par un volet : sa lumière est mesurée en plein mur, puis répartie sur eux au plus juste (`pans`) ; même chose pour un vantail d'une seule pièce. Verre dépoli : `vitres` mesure de même la lumière reçue de chaque côté (`core/lighting/vitres.json`), d'où sa clarté vue de dedans et de dehors (`vitre_depolie`). Un miroir est redessiné en direct (`Reflector`) avec un tain corrigé (`TAIN`) : celui de three.js, fait pour des couleurs d'écran, éclaircit tout ; la fenêtre qui s'y reflète n'est pas assombrie comme celle que l'on regarde en face, ni dans la visite ni dans les images. Une feuille de plante n'a pas d'épaisseur : elle est dessinée des deux côtés, plus sombre de dos (`FEUILLES`).

Herbe : autour de la maison, `pipeline/herbe.py` sème environ 8 000 touffes là où rien ne couvre le sol et leur donne sa lumière ; l'application en dresse les brins après le premier affichage (`herbe`), sauf sur un écran tactile et sous la neige, et assombrit alors le sol entre eux. L'herbe ne renvoie aucun reflet, comme dans les images ; sa clarté au pied des brins, puis au loin, est réglée par `PRE_SOL`, mesurée sur cinq images. Dans les images, `nature` (`photos.py`) pose des touffes modélisées, plus serrées et jusqu'à 75 m.

Démarrage (`prepare`) : tous les programmes graphiques sont demandés d'un coup, vers l'écran et vers une texture, puis la page attend que le navigateur les ait compilés en parallèle, sans se figer. Leur nombre compte : la force des enduits est un réglage (`force`), pas une variante de programme. Seuls trois petits programmes (ombres, reflets) sont créés après.

Séparation modèle / application : le modèle (`core/`) ne connaît pas l'application. L'application, elle, dépend du format `maison.json` + `maison.bin`, `maison-2.bin`… (tranches de 24 Mio, listées dans `maison.json`) écrit par `web.py`, et non du GLB. C'est la seule dette de séparation : la passer au GLB est possible, mais demanderait de refaire ses shaders de lumière.

## Modifier
**Un meuble** : le trouver par son identifiant dans `core/model/`, changer ses paramètres et sa collision `solid(...)` ou `solids.append(...)`. **Un nouvel objet** : `ob('n1-nouvel-objet','Nom','mobilier')` puis la géométrie, puis `npm run ids:sync`. **Une cote, une baie, une cloison principale, l'escalier** : `building.json`. Certains meubles ont des coordonnées fixes : contrôler les voisins sur `docs/plans/`. **Une matière** : `mat(...)` dans `lib.py`.

Puis :
```
python3 pipeline/prev.py A 2          # aperçu Cycles sans précalcul (A, B, C, G ou X)
python3 pipeline/geometrie.py         # 1 à 2 min ; --garde BCXN si seuls G et A ont changé : leurs formes denses et leur lumière restent valables d'une machine à l'autre
python3 tests/test_parois.py && python3 tests/test_navigation.py
# lumière, étage par étage (G A B C X), en deux passes ; une zone à la fois occupe toute la machine, MAISON_THREADS=2 pour en mener deux de front
for z in G A B C X; do python3 pipeline/bake.py $z 16 48 8 && python3 pipeline/lumiere.py $z; done                  # première passe, grossière : 5 à 8 min par zone
for z in G A B C X; do python3 pipeline/bake.py $z 72 256 32 --affine && python3 pipeline/lumiere.py $z; done       # passe fine, à partir de la première : 16 à 29 min par zone
python3 pipeline/bake.py N 48 144 32 && python3 pipeline/lumiere.py N                                              # neige, toujours en entier : 3 min 30
python3 pipeline/bake.py A 0 0 32     # le soleil direct seul
python3 pipeline/bake.py GABCX 72 256 32 --metaux --affine                                                         # la lumière des métaux seule : une minute par zone
python3 pipeline/bake.py CX 72 256 32 --pans --affine                                                              # celle des grandes faces sans point au milieu seule : deux minutes
python3 pipeline/bake_piece.py G 0.45,4.05,4.35,6.6  # à la place de bake.py quand une seule pièce change et que .cache/bk contient le dernier calcul de l'étage
python3 pipeline/bake_local.py portes A 64 --affine       # abords des portes et contenu des placards, après toute nouvelle carte de l'étage : 1 min par porte ; 512 au lieu de 64 pour une porte que l'on regarde de près, 3 à 6 min
python3 pipeline/bake_local.py piece G 0.15,-3.95,5.75,0 256   # sans .cache/bk : faces planes d'une seule pièce (x0,y0,x1,y1, puis z0,z1 si besoin), si le nombre et la taille des faces n'ont pas changé
python3 pipeline/photos.py --enregistre .cache/maison.blend        # scène complète, une fois après chaque modification, 2 min
python3 pipeline/photos.py --expositions --scene .cache/maison.blend   # exposition de chaque pièce, à refaire si la lumière change (supprimer d'abord les pièces à refaire dans expositions.json)
python3 pipeline/photos.py A0 A2 --scene .cache/maison.blend       # images calculées des points de vue touchés (étage et rang dans VIEWS), 4 à 7 min chacune ; reprend la lumière de .cache/bk si elle y est, sinon --complet, quatre fois plus long ; --essai pour un aperçu
python3 pipeline/photos.py A0 --redeveloppe --ev 0.05              # reprend l'exposition sans recalculer
python3 pipeline/tours.py n1-sejour --scene .cache/maison.blend    # vues à 360 degrés des points touchés (core/data/tours.json), 10 à 13 min chacune ; --essai pour un aperçu d'une minute
npm run build:data && npm run ids && npm run validate && npm run build:web && npm start
```
Mémoire : `photos.py` et `tours.py` 6 à 8,5 Go, `panorama.py` 9 Go, `bake.py` et `bake_local.py` 3,5 Go. Sur une machine de 16 Go, pas plus de deux de ces calculs à la fois, et jamais deux images ni une image avec un paysage : le système arrête sans prévenir celui qui dépasse. Le paysage reprend où il en était (bandes gardées dans `.cache`).

B et C se voient par la trémie : recalculer les deux si l'un change près de l'escalier. Une modification sur un étage déplace les cartes de cet étage seulement.

Changer uniquement une couleur, une texture, un texte ou un comportement ne demande pas de précalcul, mais `geometrie.py` est nécessaire pour les matières (elles y sont enregistrées), et les images calculées où elles se voient sont à refaire.

## Tests
| Commande | Contrôle |
|---|---|
| `npm run validate` | schémas, identifiants, repère, dimensions, objets, ressources, lumière |
| `python3 tests/test_navigation.py` | toute la maison accessible à pied, logements séparés, 52 cm au moins jusque devant chaque équipement et chaque fenêtre |
| `python3 tests/test_tours.py` | vues à 360 degrés : points dégagés, trajets libres de l'un à l'autre, aucun point isolé ; lit la visite assemblée |
| `python3 tests/test_parois.py` | aucune paroi absente ou vue de dos, par lancer de rayons, ni faces superposées |
| `npm run validate:full` | en plus : GLB, validateur Khronos, marche simulée dans toutes les pièces |
| `python3 tests/test_echanges.py` | outils du village : installation, mise à jour, refus, retour en arrière |
| `python3 tests/test_glb_three.py` | paquet d'intégration chargé dans Chrome |
| `npm run compare:original` | écarts avec la version 1.0.0 publiée ; tout diffère depuis la refonte, utile seulement après un retour en arrière |

## Publier l'artefact claude.ai
Les fichiers de `standalone/site/` forment l'artefact. N'envoyer que les fichiers changés, garder l'artefact privé. Aucun fichier ne doit dépasser 32 Mo, d'où les tranches de `maison.bin`.
