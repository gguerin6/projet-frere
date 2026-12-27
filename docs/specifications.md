# Fonctions de l'application autonome

Toutes opérationnelles dans la version 1.0.0.

- **Marche** à la première personne : yeux à 1,62 m, abaissés sous les pentes. Ordinateur : glisser pour regarder, flèches ou ZQSD, Maj pour accélérer, clic au sol pour s'y rendre, molette pour avancer. Téléphone : rond à gauche pour marcher, glisser pour regarder, toucher pour aller ou ouvrir.
- **Collisions** : rayon 20 cm, marches jusqu'à 45 cm, pas de chute de plus de 90 cm.
- **Portes** : clic, touche E, ou ouverture automatique au contact. Vantaux de porte-fenêtre liés.
- **Boutons d'étage** (Garage, 1er, 2e, Combles) et **liste des pièces** : 17 points de vue.
- **Maquette** : étage ouvert vu de dessus, étiquettes avec surfaces, rotation, zoom, clic pour entrer ; « Tout » montre l'extérieur.
- **Infos** : panneau expliquant ce qui est mesuré, dit par l'utilisateur ou inventé.
- **Rendu** : lumière précalculée, reflets par pièce, miroirs, résolution adaptée à la vitesse de l'appareil, textures réduites sur téléphone.

Par défaut : départ au séjour du 1er, champ 70° (84° en portrait), portes intérieures ouvertes sauf la chambre 2 des combles, portes extérieures fermées. Points de vue : `VIEWS` dans `plan.py` ; caméras exactes des captures : `screenshots/cameras.json`.

Pas d'édition, pas de sauvegarde, pas de variantes d'aménagement, pas d'animation autre que les portes. Aucune donnée n'est envoyée.
