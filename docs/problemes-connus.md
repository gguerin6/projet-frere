# Limites et problèmes connus (2.0.0)

## Ce qui n'est pas vérifié sur place
- Aucune cote n'a été prise dans la maison. Façades : 10 à 40 cm d'incertitude selon la baie. Extérieur : 10 à 40 cm selon l'ouvrage, précision notée objet par objet dans `building.json`.
- Intérieur réel inconnu : poteaux, porteurs, hauteurs entre dalles, réseaux, conduits. La trémie est au centre, parallèle à la façade, et ses dimensions sont jugées correctes, sans relevé.
- Hauteur des combles : calculée depuis le relevé laser du toit et 35 cm de toiture supposés. Dix centimètres de moins au faîtage enlèvent 23 cm de largeur où l'on tient debout, de chaque côté.
- Fraiseuse Ernault-Somua Z1C : dessinée d'après des photos et des fiches de vendeurs, qui se contredisent sur le poids. Dans quel garage elle se trouve n'est pas connu.
- `n1-fenetre-nord` : existence sûre, taille et place supposées.
- Garages sous terrasse : façade et longueur mesurées ; profondeur, mur intérieur et épaisseur de dalle supposés.
- Points à faire valider (structure, thermique, neige, urbanisme, servitude) : thème « À vérifier » de l'application et `core/data/validations.json`.

## Conséquences assumées de la conception
- Escalier intérieur raide : giron 21,8 cm, 39,9°, échappée 2,12 m. C'est la taille de la trémie existante.
- Passages les plus étroits, mobilier en place : 0,46 m au pied du lit de 140 des combles, pour passer du côté de la cloison ; 0,54 m devant le portillon du rangement bas, dans la salle d'eau des combles et, au 1er, entre les machines et l'angle de la cloison de la salle d'eau. Ailleurs, 0,60 m ou plus. Lits sous pente : on s'y couche, on ne s'y tient pas debout côté mur.
- Voiture du rez-de-chaussée : modèle compact seulement, rétroviseurs repliés, la porte est étroite. Voiture de la cour : à déplacer pour sortir celle qui est sous la terrasse.
- Combles : porte de la chambre 1 à dessus incliné, 1,71 m côté bas et 2,01 m côté haut, parce qu'elle est sous la pente.
- Dans le dégagement du 1er, la porte de la salle d'eau et celle du placard ménage se gênent si on les ouvre ensemble.
- Aucune fenêtre à l'ouest (décision) : le local à skis n'a donc ni jour ni vue, il ne peut pas devenir une chambre.

## Application
- Heure fixe : fin de matinée d'hiver ensoleillée, lampes allumées. Ouvrir une porte ou afficher la neige change les ombres du soleil, pas la lumière diffuse.
- Les images calculées correspondent au mobilier et aux portes tels qu'ils sont à l'arrivée ; les refaire après toute modification visible (`pipeline/photos.py`). Elles ne s'affichent ni sur un écran en hauteur, ni avec la neige.
- Le lointain est une image : il ne bouge pas quand on se déplace. Son relief est réel, ses couleurs et l'aspect des maisons sont supposés.
- Les maisons à moins de 115 m sont des volumes simples ; seules les plus proches suivent les vues de rue.
- Jamais testé sur un vrai téléphone, seulement en simulation de taille d'écran.

## Technique
- Coordonnées absolues dans les modules de niveau : déplacer une cloison ne déplace pas les meubles voisins.
- La lumière doit être recalculée quand la géométrie change : 30 à 60 min par niveau, environ 1 h 30 à 2 h pour toute la maison sur 4 cœurs, puis 6 min par image calculée.
- Le nom des matières de modèles importés garde le préfixe `ph:`.
- `tests/test_echanges.py` et `tests/test_glb_three.py` ne se lancent qu'après un export.
