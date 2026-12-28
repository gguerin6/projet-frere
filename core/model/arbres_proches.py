"""Arbres isolés autour de la maison (x, y, hauteur), au-delà de la maquette. Emplacements et hauteurs : LiDAR et vues de rue ; essence supposée, épicéa.
L'application les montre sur des plans découpés tournés vers la maison, images calculées par pipeline/arbres.py --planche ; les images réalistes les plantent en volume."""
ARBRES = ((-6.0, -44.0, 15.0), (-11.0, -49.0, 9.0), (3.5, -47.0, 6.5), (-37.0, 40.0, 13.0), (-42.0, 44.0, 16.0), (-46.0, 38.0, 11.0), (-30.0, 55.0, 14.0), (40.0, 36.0, 12.0), (44.0, 31.0, 9.0))
CENTRE = (5.0, 3.5)  # la maison, vers laquelle les plans sont tournés
LARGEUR, HAUTEUR = 0.54, 1.08  # d'un plan, pour un arbre de 1 m
