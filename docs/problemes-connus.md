# Limites et problèmes connus (1.0.0)

## Architecture
- Cotes extérieures : 15 à 40 cm d'incertitude selon la baie. Rien n'a été mesuré sur place.
- Intérieur réel inconnu : poteaux, porteurs, hauteurs exactes, trémie, réseaux.
- `n1-fenetre-nord` : existence sûre, taille et place supposées.
- Chauffage au sol : 6 à 10 cm par étage **non déduits** ; critique dans les combles.
- Avec 55 cm de mur isolé, il reste 53 m² par étage au lieu des 56 annoncés (56 = murs bruts de 45 cm).
- L'escalier est raide : giron 22 cm, 39,7°. Échappée minimale environ 1,95 m sur les premières marches.
- Portes des combles à 1,90 m à cause du toit.
- Les cheminées extérieures restent visibles bien qu'aucun poêle ne soit prévu.
- Fenêtres de toit et leur dimension : proposition, à faire vérifier (urbanisme, charpente).

## Application
- La porte d'entrée nord du logement 2 et la porte du garage ne s'ouvrent pas.
- Les canapés et les chaises n'ont pas de collision dans l'application : on les traverse. Les canapés sont corrigés dans les données du village.
- Le petit dégagement du 1er (0,8 m²) n'est rattaché à aucune pièce.
- Lumière fixe : fin de matinée d'hiver ensoleillée, lampes allumées. Ouvrir une porte ne change pas la lumière.
- Le paysage est une photo générique de montagne, pas la vraie vue.
- Jamais testé sur un vrai iPhone, seulement en simulation de taille d'écran.

## Technique
- 24 Mo à télécharger. 578 000 triangles.
- `plan.py` est compact et contient des coordonnées absolues : déplacer une cloison ne déplace pas les meubles voisins.
- La lumière doit être recalculée quand la géométrie change (10 à 25 min par étage).
- Le nom des matières de modèles importés garde le préfixe `ph:`.
