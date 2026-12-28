# Fonctions de l'application autonome

Toutes opérationnelles dans la version 2.2.0.

- **Marche** à la première personne : yeux à 1,62 m, abaissés sous les pentes. À l'arrivée sur un point de vue, l'appareil est cadré comme pour une photo d'intérieur (de niveau, à 1,36 m du sol, champ de 55 à 72°) ; il revient doucement au regard du marcheur dès que l'on bouge, et repart d'une place libre s'il était posé au-dessus d'un meuble. Ordinateur : glisser pour regarder, flèches ou ZQSD, Maj pour accélérer, clic au sol pour s'y rendre, molette pour avancer. Téléphone : rond à gauche pour marcher, glisser pour regarder, toucher pour aller ou ouvrir.
- **Collisions** : rayon 20 cm, marches jusqu'à 45 cm, pas de chute de plus de 90 cm. On passe d'un niveau à l'autre à pied, dehors compris : cour, escalier est, passage, terrasse, remontée, route du Camp.
- **Portes** : clic, touche E, ou ouverture automatique au contact. Les 30 vantaux s'ouvrent, portes d'entrée, de garage et de placard à linge comprises ; les ombres du soleil et la lumière autour du vantail suivent.
- **Boutons d'étage** (RDC, 1er, 2e, Combles, Dehors) et **liste des pièces** : 43 points de vue, chacun avec sa petite image.
- **Maquette** : un niveau ouvert, ou la vue éclatée (maison entière, logement 1, logement 2, commun), ou les façades. Rotation, zoom, déplacement, clic pour entrer.
- **Vues à thème** en maquette : aménagée, architecture, cotes, couchages, rangements, circulations, hauteur sous pente, réseaux, chauffage, autres usages du local vélos et skis et du fond de l'atelier, points à vérifier. Une légende explique chacune.
- **Neige** : manteau de 45 cm, surfaces déneigées, bourrelets, et lointain enneigé.
- **Infos** : ce qui est mesuré, dit par l'utilisateur ou inventé ; tableaux avant et après.
- **Images calculées** : aux 43 points de vue, une image bien plus fidèle se pose sur la vue 3D à l'arrivée et s'efface dès que l'on bouge, ouvre une porte ou affiche la neige. Téléphone tenu debout : une vignette « Image réaliste » propose celle de la pièce la plus proche du regard ; elle s'ouvre en pleine hauteur et se parcourt du doigt. Couché, il l'affiche en plein écran.
- **Rendu** : lumière diffuse précalculée, soleil direct en temps réel avec des ombres nettes, exposition et balance des blancs qui s'adaptent d'une pièce à l'autre comme l'œil, dehors lisible derrière les vitres, image affinée à l'arrêt, reflets par pièce, miroirs redessinés seulement s'ils sont en vue, résolution adaptée à la vitesse de l'appareil, textures réduites sur téléphone. Le lointain et les arbres sont calculés en volume d'après le relief et les forêts réels.

Par défaut : départ au séjour du 1er, champ de marche 70° (84° en portrait), portes des pièces ouvertes ; portes extérieures, WC, placards et deux salles d'eau fermés, local vélos et skis ouvert. Points de vue et cadrages : `VIEWS` et `PRISE` dans `plan.py`. Textes et couleurs des vues à thème : `pipeline/calques.py`, `core/data/reseaux.json`, `core/data/validations.json`.

Pas d'édition, pas de sauvegarde, pas d'animation autre que les portes. Aucune donnée n'est envoyée.
