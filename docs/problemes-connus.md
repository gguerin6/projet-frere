# Limites et problèmes connus (2.0.0 en préparation)

## Ce qui n'est pas vérifié sur place
- Aucune cote n'a été prise dans la maison. Façades : 10 à 40 cm d'incertitude selon la baie. Extérieur : 10 à 40 cm selon l'ouvrage, précision notée objet par objet dans `building.json`.
- Intérieur réel inconnu : poteaux, porteurs, hauteurs entre dalles, réseaux, conduits. La trémie est centrée et ses dimensions sont jugées correctes, sans relevé.
- `n1-fenetre-nord` : existence sûre, taille et place supposées.
- Garages sous terrasse : façade et longueur mesurées ; profondeur, mur intérieur et épaisseur de dalle supposés.
- Points à faire valider (structure, thermique, neige, urbanisme, servitude) : thème « À vérifier » de l'application et `core/data/validations.json`.

## Conséquences assumées de la conception
- Escalier intérieur raide : giron 22 cm, 39,7°, échappée 1,94 m sur les premières marches. C'est la taille de la trémie existante.
- Passages les plus étroits, mobilier en place : 0,53 m devant le portillon de la bagagerie, 0,54 m entre les machines et l'angle de la cloison dans la salle d'eau du 1er, 0,54 m entre canapé et table basse au 2e, 0,57 m le long du grand lit de la chambre 1 des combles. Ailleurs, 0,60 m ou plus. Lits sous pente : on s'y couche, on ne s'y tient pas debout côté mur.
- Troisième voiture : modèle compact seulement, rétroviseurs repliés, la porte du rez-de-chaussée est étroite.
- Dans le dégagement du 1er, la porte de la salle d'eau et celle du placard ménage se gênent si on les ouvre ensemble.
- Aucune fenêtre à l'ouest (décision) : le local à skis n'a donc ni jour ni vue, il ne peut pas devenir une chambre.

## Application
- Lumière fixe : fin de matinée d'hiver ensoleillée, lampes allumées. Ouvrir une porte ne change pas la lumière, afficher la neige non plus.
- Le lointain est une image : il ne bouge pas quand on se déplace. Son relief est réel, ses couleurs et l'aspect des maisons sont supposés.
- Les maisons à moins de 115 m sont des volumes simples ; seules les plus proches suivent les vues de rue.
- Jamais testé sur un vrai téléphone, seulement en simulation de taille d'écran.

## Technique
- Coordonnées absolues dans les modules de niveau : déplacer une cloison ne déplace pas les meubles voisins.
- La lumière doit être recalculée quand la géométrie change : 30 à 40 min par niveau, environ 1 h 45 pour toute la maison sur 4 cœurs.
- Le nom des matières de modèles importés garde le préfixe `ph:`.
- `tests/test_echanges.py` et `tests/test_glb_three.py` ne se lancent qu'après un export.
