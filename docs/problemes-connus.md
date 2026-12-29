# Limites et problèmes connus (2.4.0)

## Ce qui n'est pas vérifié sur place
- Aucune cote n'a été prise dans la maison. Façades : 10 à 25 cm d'incertitude selon la baie, 30 cm sur l'emprise. Extérieur : 10 à 40 cm selon l'ouvrage. La précision est notée objet par objet dans `building.json`.
- Intérieur réel inconnu : poteaux, porteurs, hauteurs entre dalles, réseaux, conduits. La trémie est au centre, parallèle à la façade, et ses dimensions sont jugées correctes, sans relevé.
- Hauteur des combles : calculée depuis le relevé laser du toit et 35 cm de toiture supposés. Dix centimètres de moins au faîtage enlèvent 23 cm de largeur où l'on tient debout, de chaque côté.
- Fraiseuse Ernault-Somua Z1C : dessinée d'après des photos et des fiches de vendeurs, qui se contredisent sur le poids et donnent plus de profondeur (1,5 à 2,0 m) que le dessin (1,36 m). Dans quel garage elle se trouve n'est pas connu.
- `n1-fenetre-nord` : existence sûre, taille et place supposées.
- Tour à bois : modèle courant de 1,60 m, choisi pour réserver la place ; à remplacer par le vrai.
- Volume sous la terrasse (garage) : façade et longueur mesurées ; profondeur, mur intérieur et épaisseur de dalle supposés.
- Points à faire valider (structure, thermique, neige, urbanisme, servitude) : thème « À vérifier » de l'application et `core/data/validations.json`.

## Conséquences assumées de la conception
- Escalier intérieur raide : giron 21,8 cm, 39,9°, 1,94 m de hauteur libre au-dessus des marches, pour 1,90 m recommandés. C'est la taille de la trémie existante.
- Passages les plus étroits, mobilier en place : 0,46 m au pied du lit de 140 des combles, pour passer du côté de la cloison ; 0,54 m au 1er, entre le canapé et la table basse, pour aller à la porte-fenêtre ; 0,64 m devant la vasque des combles. Ailleurs, 0,68 m ou plus. Lits sous pente : on s'y couche, on ne s'y tient pas debout côté mur.
- Voitures du garage : modèles compacts seulement, rétroviseurs repliés pour passer la porte ouest. 76 cm entre elles pour ouvrir les portières ; celle de l'ouest entre en marche arrière.
- Combles : porte de la chambre 1 à dessus incliné, 1,71 m côté bas et 2,01 m côté haut, parce qu'elle est sous la pente.
- Escalier des combles ouvert sur la grande pièce : le bruit, les odeurs, l'air froid de l'entrée et la fumée d'un feu montent vers les chambres. Choix du propriétaire, à faire examiner pour la sécurité.
- Chambre 1 des combles : une seule petite fenêtre, 55 × 70 cm. Peu de jour, et trop petite pour sortir en cas de feu.
- En haut de l'escalier, la rambarde s'arrête au plafond que les marches traversent : des barreaux courts ferment le dernier triangle. Les marches commencent au ras de la porte de la chambre 1 des combles : une barrière enroulable y est prévue.
- Dans le dégagement du 1er, la porte du WC s'ouvre vers le couloir, devant celles de la salle de bains et de la chambre 2 : la refermer derrière soi.
- Baignoire du 2e : environ 300 kg pleine, sur une dalle dont on ne connaît ni l'épaisseur ni le ferraillage ; à confirmer par le bureau d'études.
- Cuisine du 2e : le robinet est devant la fenêtre et dépasse son appui de 12 cm. Prévoir un modèle rabattable, sinon ce vantail ne s'ouvre pas.
- Aucune fenêtre à l'ouest (décision) : le fond de l'atelier n'a donc ni jour ni vue, il ne peut pas devenir une chambre.

## Application
- Heure fixe en marche et dans la maquette : fin de matinée d'hiver ensoleillée, lampes allumées. Le soir n'existe que dans cinq vues à 360 degrés. Ouvrir une porte change les ombres du soleil et la lumière diffuse de ses abords (0,60 m autour du vantail, 1,50 m pour les portes qui donnent dehors), pas celle du reste de la pièce ni celle des meubles voisins. La neige ne change que les ombres, l'aspect du sol et le paysage.
- Les images calculées correspondent au mobilier et aux portes tels qu'ils sont à l'arrivée ; les refaire après toute modification visible (`pipeline/photos.py`). Elles ne s'affichent pas avec la neige. Sur un écran en hauteur, leur cadre ne convient pas à la vue 3D : elles se regardent dans la galerie.
- Les vues à 360 degrés sont prises d'un point fixe, l'été, portes dans leur position habituelle : à refaire après toute modification visible (`pipeline/tours.py`), comme les images. Pas de vue dans les deux WC, le dégagement du 1er ni le rangement bas des combles. Leurs faces font 2 048 points : nettes sur un écran courant, un peu douces en 4K ou quand on grossit.
- Le lointain est une image : il ne bouge pas quand on se déplace. Son relief, ses forêts, ses routes et l'emplacement des maisons sont réels, ses couleurs réglées sur la photographie aérienne ; la forme de chaque arbre et l'aspect des maisons sont supposés.
- Les 69 arbres et haies des alentours sont placés d'après la photographie aérienne, à 1,50 m près ; leur hauteur est estimée à 25 % près. Dans la vue 3D, ce sont des images plates tournées vers la maison : de près ou de côté, dehors, cela se voit. Ils sont en volume dans les images calculées.
- Les maisons à moins de 115 m sont des volumes simples, à la couleur de toit relevée sur la photographie aérienne ; seules les plus proches suivent les vues de rue.
- Jamais testé sur un vrai téléphone, ni dans Safari ou Firefox : seulement dans Chrome, avec une taille d'écran simulée, debout et couché.
- La visite s'ouvre sur une photo, utilisable aussitôt ; la maison se monte derrière, étage par étage. Durée jamais mesurée sur une vraie carte graphique. Sur un téléphone, seul l'étage où l'on est se charge de lui-même.

## Technique
- Coordonnées absolues dans les modules de niveau : déplacer une cloison ne déplace pas les meubles voisins.
- La lumière doit être recalculée quand la géométrie change : sur 4 cœurs, 5 à 8 min par niveau pour la première passe, 13 à 19 pour la passe fine, carte des meubles comprise, puis 2 à 3 par image calculée (24 échantillons), 9 à 14 par vue à 360 degrés, 1 par porte et 1 à 3 par placard.
- Le nom des matières de modèles importés garde le préfixe `ph:`.
- `tests/test_echanges.py` et `tests/test_glb_three.py` ne se lancent qu'après un export.
