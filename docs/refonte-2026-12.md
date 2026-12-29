# Refonte de décembre 2026

Reprise complète de l'aménagement à partir de la version 1.0.0. Tout l'intérieur reste une proposition : rien n'a été mesuré sur place, et ce document ne vaut ni étude de structure, ni étude thermique, ni autorisation. Les cotes sont dans `core/data/building.json`, les réseaux dans `reseaux.json`, les points à vérifier dans `validations.json` (vue « À vérifier » de l'application). Pour mesurer sur place : une page à imprimer, `docs/fiche-de-releve.html`, aux mêmes numéros que la coupe `docs/plans/coupe.svg`.

## 1. Ce qui n'allait pas

| Où | Constat (version 1.0.0) |
|---|---|
| Combles | Mezzanine de 21 m² qui servait surtout de couloir. Lit de 90 sous 1,20 à 1,57 m de plafond. Cinq dormeurs sans WC ni douche à l'étage. Lumière et aération par des fenêtres de toit que la neige recouvre. |
| Escalier | Trémie mal placée : la vraie est au milieu de la dalle. |
| Toit | Dessiné 18 cm trop haut : le relevé laser donne 11,72 m au faîtage, pas 11,90 m. Les combles sont donc plus bas que prévu. |
| 2e étage | Un seul WC, dans la salle de bain. Cuisine de 3,40 m sans lave-vaisselle. Cellier aveugle de 6,3 m². Table pour 6. |
| 1er étage | 8,5 m² de pièce d'eau pour une douche et un WC. Cuisine de 2,35 m avec 60 cm de plan libre. Table pour 4, canapé pour 3, tourné à angle droit de l'écran. |
| Rez-de-chaussée | Lave-linge au garage, 6 paires de skis, atelier sans usage défini, ni pompe à chaleur ni module hydraulique, garages sous terrasse non modélisés. |
| Dehors | Accès et abords inventés, différents de l'existant. La neige du versant est tombait devant l'entrée du logement 1. Paysage quelconque. |
| Partout | Aucun lave-vaisselle, aucun micro-ondes. |

## 2. Choix et alternatives

**Escalier.** Trémie existante gardée telle quelle : 2,64 × 0,88 m, au milieu de l'étage, grand côté parallèle à la façade sur cour (position donnée par le propriétaire). Seul le sens de montée était libre.

| Sens de montée | Effet | Décision |
|---|---|---|
| Vers l'est, pied dans le salon | on traverse le salon pour sortir des combles | écarté |
| **Vers l'ouest, pied près de l'entrée** | des combles à la porte d'entrée sans traverser le salon ; placards sous les marches | **retenu** : 16 hauteurs de 18,25 cm, giron 21,8 cm, 1,94 m de hauteur libre au-dessus des marches |
| Vers l'ouest, trémie couverte sur 18 cm | hauteur libre réduite à 1,79 m, sous les 1,90 m recommandés, pour gagner un peu de sol en haut | écarté |
| Départ tournant | marches en éventail au pied de l'escalier | écarté |
| Colimaçon, en U, cage commune aux deux logements | trémie à agrandir, ou 14 m² perdus | écartés |

L'escalier est ouvert sur la grande pièce, à la demande du propriétaire : une rambarde de 1 m au-dessus des marches, en barreaux verticaux tous les 11 cm, et rien jusqu'au plafond. En contrepartie, le bruit, les odeurs et l'air froid de l'entrée montent vers les combles, et la fumée aussi en cas de feu : voir le point « Sortir des combles » dans `validations.json`. En haut, les marches commencent au ras de la porte de la chambre 1 : une barrière enroulable est prévue, dessinée ouverte.

**Toit.** Le relevé laser de l'IGN place le faîtage à 11,72 m, avec une pente de 43 %. En supposant 35 cm de toiture isolée, il reste 2,65 m au faîtage. C'est la première cote à mesurer sur place, avec la position des poutres : elle règle tout le dernier niveau.

**Combles.** On ne tient debout (1,80 m) que sur 4 m de large, au milieu.

| Organisation | Couchages | Pour | Contre |
|---|---|---|---|
| Chambre de 3 et mezzanine (1.0.0) | 5 | volume ouvert | 21 m² peu utiles, un lit sous la pente, pas de sanitaires |
| Chambre de 3 agrandie sur la mezzanine | 6 | peu de cloisons | trois personnes sans intimité, toujours pas de salle d'eau |
| **Trois chambres, salle d'eau, palier** | 5 (7 dans la première proposition) | intimité, douche et WC à l'étage, rangements sous les pentes | plus de cloisons, deux petites fenêtres à percer dans les pignons |

La chambre 1 a deux lits superposés contre la cloison, du côté haut, et un grand rangement sous la pente ; elle garde sa seule fenêtre existante, 55 × 70 cm, donc peu de jour. La chambre 2 a un lit de 140 : un lit de 160 ne laissait que 36 cm de passage ou poussait les dormeurs sous la pente. La chambre 3 a un seul lit de 90, dans une alcôve sous la pente. La salle d'eau est sous le faîtage : on se tient droit dans la douche et devant la vasque, le WC est sous la pente. La mezzanine disparaît : aucun plancher supplémentaire, donc aucune charge nouvelle à justifier.

**De l'air.** La première proposition, livrée en 2.0.0, a été jugée trop étriquée et trop chargée. La version 2.1.0 enlève des couchages, des cloisons et des meubles, et laisse vide la place gagnée.

| | 2.0.0 | 2.2.0 |
|---|---|---|
| Couchages permanents | 6 au 1er, 7 dans les combles | 4 au 1er, 5 dans les combles ; 2 d'appoint par logement |
| Pièces d'eau du 1er | deux douches, deux WC | une salle de bains de 6,5 m² pour tous, un WC séparé |
| Repas du 1er | table pour 8 avec banquette | table ronde pour 6, une chaise par place |
| 2e étage | salon fermé, cuisine et repas, cellier, entrée de 14 m² | une seule pièce de 34 m², entrée de 7 m², salle de bains avec fenêtre et baignoire |
| Salle d'eau des combles | 2,8 m², coincée sous la pente | 4,7 m², douche sous le faîtage |
| Escalier | mur à claire-voie jusqu'au plafond | rambarde de 1 m |
| Voitures | 2 à l'abri, 1 dans la cour | 2 à l'abri sous la terrasse, cour libre |
| Vélos et skis | appentis pour les vélos, local à skis chauffé dans la maison | un seul local, dans l'appentis, sans chauffage |
| Garage | 26,5 m² sous la maison | 27 m² sous la terrasse, une voiture par porte |
| Atelier | 13,7 m² sous la terrasse | 45,5 m² sous la maison, avec un tour à bois |

**1er étage.** Même façade, porte d'entrée en verre dépoli : du passage partagé avec le voisin, on ne voit pas le séjour. La chambre 1 a un placard creusé dans la cloison, à portes coulissantes, et rien d'autre qu'un lit de 160 et deux chevets suspendus. La chambre 2 a deux lits de 90 côte à côte, avec 88 cm entre eux : plus de lits en hauteur ni de bureau. Le WC passe au bout du dégagement, contre la façade nord, ce qui donne à la salle de bains 6,5 m² : douche de 1,40 × 1,00 m sans marche, fermée par une porte vitrée, double vasque de 1,20 m avec 1,70 m libre devant, buanderie dans une alcôve fermée. Le séjour gagne 28 cm de profondeur.

**2e étage.** Salon, repas et cuisine ne font plus qu'une pièce de 34 m², longue de 9 m, avec une fenêtre dans l'axe de chaque partie. Le salon s'enfonce jusqu'à la façade nord : le canapé regarde l'écran, un fauteuil de lecture reste sous la fenêtre sud. La table est perpendiculaire à la façade : on s'assoit de chaque côté et l'on passe au bout. L'entrée ne fait plus que 7 m², avec un banc sous la fenêtre, un vestiaire et le tableau électrique, caché derrière un miroir en pied ; elle s'ouvre sur la pièce.

**Salles de bains et d'eau.** Trouvées trop étriquées à la revue, elles ont été redessinées ensemble. Celle du 2e quitte l'entrée pour le milieu de la façade nord, derrière l'escalier : elle y gagne une vraie fenêtre, dépolie. Dessous, un bloc de pierre va d'un mur à l'autre : il porte la baignoire et finit en banc. Il n'y a pas de douche, à la demande du propriétaire ; en face de la porte, un plan à deux vasques de 1,60 m. Le lave-linge et le linge se glissent sous les marches hautes, dans deux placards. À tous les étages, le plan des vasques est à 75 cm du sol et le miroir descend à 1,05 m : un enfant s'y voit aussi.

Les petits carreaux de la première proposition n'ont pas plu. Partout, de grandes dalles de pierre claire aux joints à peine visibles, et une seule plaque veinée pour les crédences des cuisines, les plans de vasque et le bloc de la baignoire.

| Pièce | Première version de la 2.1.0 | Maintenant | Ce qui a été réduit |
|---|---|---|---|
| Salle de bains du 1er | 5,3 m² | 6,5 m² | chambre 2 : 7,3 → 7,1 m² |
| Salle de bains du 2e | 6,7 m², tout en longueur, sans fenêtre | 6,9 m², avec fenêtre ; baignoire 1,70 × 0,75 m et son banc, double vasque de 1,60 m, pas de douche | entrée : 14,2 → 6,7 m² |
| Salle d'eau des combles | 2,8 m² | 4,7 m² ; douche 1,15 × 1,00 m debout, fermée par une porte vitrée, vasque de 1,05 m, WC sous la pente | chambre 3 : 7,3 → 6,5 m² |

| Question | Réponse |
|---|---|
| Où se douche-t-on dans le logement 2 ? | Dans les combles, à l'étage des chambres. La baignoire du 2e a une douchette. |
| Pourquoi pas au 1er ? | Elle n'y tiendrait qu'à la place de la douche, moins pratique pour six personnes. |
| Que faut-il vérifier ? | Pleine, elle pèse environ 300 kg : la dalle est à confirmer par le bureau d'études. |

**Garage.** Deux voitures compactes sous la terrasse, une derrière chacune des deux portes existantes, portières des conducteurs côté milieu : celle de l'ouest entre en marche arrière, celle de l'est en marche avant, et 76 cm les séparent. Il reste 80 cm au fond, jusqu'à la porte de la maison ; la borne est au mur entre les deux, les pneus dans l'angle. La cour n'a plus de voiture : on y manœuvre et on y déneige. Si un mur sépare déjà les deux garages, ce que personne n'a pu vérifier, le plan tient quand même.

**Atelier de bricolage.** Demandé en cours de projet pour le propriétaire, qui a déjà sa fraiseuse dans les garages. D'abord sous la terrasse, il a été échangé avec le garage le 28 décembre, à la demande du propriétaire : il prend tout le rez-de-chaussée de la maison hors local technique, 45,5 m² au lieu de 27. Le métal est à l'est (établi, perceuse, touret) et au nord (fraiseuse), le bois contre le local technique (tour, établi de menuisier, planches au mur), le rayonnage au fond, le matériel de neige et les luges près de la porte ; le milieu reste libre sur 7 m de long. La porte sur la cour est vitrée, au rythme de l'existante : c'est son seul jour. Bac à laver et batteries de vélos sont sur place. Le tour à bois est un modèle courant de 1,60 m de long, à recaler sur celui qui sera choisi. Ni scie à ruban ni raboteuse : elles prendraient la place libre.

Ce que l'échange coûte : les machines passent sous le séjour et les chambres du logement 1. Prévu : un faux plafond isolant de 10 cm sous la dalle (13 à 16 si le thermicien demande plus d'isolant), contre le bruit, le froid et le feu, qui ramène la hauteur libre à 2,55 m ; des plots sous la fraiseuse, le tour et le compresseur ; un usage en journée. Si la fraiseuse est aujourd'hui sous la terrasse, elle change de local, par la cour et la porte de 2,15 m.

| Autre solution | Pourquoi non |
|---|---|
| Une moitié du volume sous la terrasse, l'autre pour une voiture (2.0.0) | trop serré pour un tour |
| Tout le volume sous la terrasse (2.1.0) | hors des logements et deux portes au jour, mais une seule voiture à l'abri et 18 m² de moins |
| Ancien local à skis, au fond du garage | sous une chambre, sans fenêtre, trop étroit pour la fraiseuse |
| Aérotherme pour le chauffage | il souffle la poussière : panneaux rayonnants électriques, à la demande (l'atelier est hors du volume chauffé) |

**Fraiseuse.** Ernault-Somua Z1C, dessinée d'après 28 photos d'annonces et une fiche de vendeur (§ 9) : table de 1 200 × 300 mm, courses de 710, 250 et 400 mm, 1,35 à 1,7 t selon l'annonce, 380 V. Il lui faut 2,40 m de large course de table comprise (2,00 m au repos) et 1,62 m de haut, 1,85 m tête levée. Elle est dessinée avec 1,36 m de profondeur ; les annonces donnent 1,5 à 2,0 m : à mesurer en premier. Elle est placée au fond de l'atelier, dos au mur nord, opérateur du côté de la porte vitrée. À relever sur la machine : poids, encombrement, alimentation, dalle qui la porte, garage où elle se trouve.

**Local vélos et skis.** L'appentis existant, gardé dans sa forme d'origine, réunit tout ce qui sort de la maison pour rouler ou glisser : 20 m², une seule porte sur la cour. À droite en entrant, le long de la maison, treize vélos presque debout, un sur deux surélevé pour que les guidons ne se touchent pas ; à gauche, treize paires de skis et deux snowboards ; au fond, un banc avec patères et tablette à casques, à côté du séchoir à chaussures ; près de la porte, l'établi et la pompe à pied. L'allée fait 2 m de large. Personne n'a besoin de traverser le garage ni d'entrer dans l'atelier du propriétaire.

| | 2.0.0, deux locaux | 2.1.0, un seul |
|---|---|---|
| Place | 18,6 m² chauffés dans la maison et 20 m² d'appentis | 20 m² d'appentis |
| Vélos | 17 | 13, un par personne maison pleine |
| Skis et chaussures | 20 et 24 paires, pour 17 personnes au plus | 13 et 16 paires, pour 13 personnes au plus |
| Chauffage | une boucle au sol, un extracteur, une penderie de séchage | le séchoir à chaussures, sur minuterie |
| Travaux | cloison, deux portes, caniveau, sol antidérapant | un circuit électrique, des supports posés |
| Perdu | | quatre vélos, les casiers, la penderie de séchage |

Limites : il y fait froid, donc les chaussures sèchent mais seraient glacées au matin si le séchoir ne se remettait pas en route une heure avant le départ ; les vestes sèchent dans les logements. Les batteries de vélos se chargent dans l'atelier, sous détecteur, à l'écart du tour et du touret. Une porte solide et une bonne serrure s'imposent, puisque tout y est. La nature des plaques est à contrôler (amiante possible) : rien ne s'y fixe, les supports sont posés au sol ou tenus au mur de la maison.

**Autres usages.** Rien n'est scellé dans l'appentis, et le fond de l'atelier a l'eau et l'évacuation en attente, contre le local technique (vannes fermées et tuyaux vidés pour l'hiver). Si le travail du bois s'arrête, ces 13,5 m² peuvent redevenir une pièce.

| Autre usage | Où | Ce qu'il demande |
|---|---|---|
| Sans le ski : six vélos de plus et des casiers de randonnée | appentis | enlever le râtelier et le séchoir |
| Buanderie et réserve | fond de l'atelier | une cloison et une porte, machines à raccorder |
| Jeux et projection | fond de l'atelier | une cloison et une porte, isoler le sol, les murs et le plafond, une boucle de chauffage au sol |

Pièce sans fenêtre : jamais une chambre. L'ouvrir au sud supposerait de retirer l'appentis et de percer un mur porteur.

**Chauffage.**

| Installation | Pour | Contre |
|---|---|---|
| Une pompe à chaleur, réglage commun | la moins chère | un seul réglage, aucune répartition des frais |
| **Une pompe à chaleur, réglage et comptage par logement** | une seule unité dehors, chaque logement règle et compte sa consommation | une panne touche tout le monde : appoint électrique prévu |
| Une par logement | indépendance complète | deux unités à protéger de la neige et du bruit, deux locaux techniques |

Emplacement de l'unité extérieure. Elle ne doit se voir ni de la route des Launes ni de la cour : c'est la demande qui a fait abandonner l'appentis.

| Emplacement | Pour | Contre |
|---|---|---|
| Angle de l'appentis (premier dessin) | soleil, sol dégagé avec la cour | au bord de la route, très visible ; souffle dans la cour |
| **Derrière la maison, à l'angle ouest, dans un petit abri** | invisible de la route des Launes et de la cour ; petit toit contre la neige ; murs sans fenêtre derrière elle ; 7 m de tuyaux au lieu de 11 | pas de soleil, neige poussée depuis la route du Camp, fenêtre de la chambre 2 à 3 m |
| Bande ouest | cachée, contre le local technique | moins de 2 m de large, la neige du toit y tombe, véranda voisine à 2,50 m |
| Terrasse ou talus nord-est | loin des chambres | seul extérieur du logement 1, porte du voisin à 4 m, visible par la grille |
| Machine à l'intérieur, reliée dehors par des conduits | rien à cacher | deux gros conduits à travers les garages, une place perdue, peu de modèles |

Ce que le dessin prévoit contre ces trois défauts : châssis à 85 cm du sol, air soufflé vers le nord et qui s'écoule à l'ouest, où le terrain descend ; claustra à lames inclinées au nord et à l'ouest, qui retient la neige, laisse passer l'air et coupe la vue depuis la route du Camp ; cloison entre l'air aspiré et l'air soufflé, pour que la machine ne reprenne pas son propre air froid ; écran plein, absorbant côté machine, entre elle et la fenêtre. L'abri fait 2 m de large, 2,30 m de profondeur et 2,50 m de haut au plus ; de la route du Camp, on ne voit que du bois et un petit toit. Il faudra dégager le devant après chaque gros déneigement, et choisir un modèle qui accepte un claustra à 1,40 m de sa grille.

**Bûcher.** Il existe aujourd'hui sur 5,60 m, contre la façade nord. Il est retiré dans le projet : aucun poêle, donc plus de bois à ranger, et son toit cachait le ciel à la seule fenêtre de la chambre 2 du 1er. Part de ciel vue au nu du mur : 1 % avec lui, 17 % sans lui (50 % au plus pour une fenêtre sans rien devant) ; 8 % au vitrage, en retrait de 25 cm. L'abri de la pompe à chaleur, à plus de 2 m de la fenêtre, n'y change presque rien. En échange, plus rien n'arrête la neige devant cette fenêtre, à 37 cm du sol dans un creux où elle s'accumule : la dégager après chaque chute, ou poser un petit auvent vitré. L'épaisseur du mur et la hauteur de la fenêtre limitent encore la lumière : l'agrandir ferait plus d'effet, à voir avec la mairie.

**Lumière du jour.** Les stores se replient au-dessus des vitres, au plafond ou contre le toit : ouverts, ils n'en cachent rien. Les deux chambres qui n'ont qu'une petite fenêtre, la chambre 2 du 1er et la chambre 1 des combles, ont leurs quatre murs clairs, qui renvoient la lumière ; ailleurs, un seul mur est de couleur.

**Neige.** Aucune fenêtre de toit : à 23° de pente et 1 550 m d'altitude, elles seraient couvertes une partie de l'hiver et à la limite basse des notices. Deux fenêtres de pignon les remplacent, et la petite fenêtre existante de la chambre 1 est gardée. Arrêts de neige au-dessus des entrées, auvents, coffres de déneigement, fraise à neige dans l'atelier, près de la porte. Le toit du bâtiment voisin, à l'est, descend lui aussi vers l'escalier et le passage qui mènent au logement 1 : ses arrêts de neige sont à voir avec le voisin.

**Confort.** Ce qui est prévu, et ce qui n'est pas dessiné dans le modèle.

| Sujet | Prévu | À ne pas oublier |
|---|---|---|
| Bruit entre les deux logements | dalle béton existante, chape chauffante posée sur un isolant acoustique, gaines doublées de laine minérale | nature et épaisseur des dalles inconnues |
| Bruit dans un logement | chambres du logement 2 à un autre étage que le salon, cloison de 9 cm garnie de laine entre la chambre 2 du 1er et la cuisine, et derrière l'écran du séjour, qui touche la chambre 1 | portes pleines pour les chambres ; au 2e, l'escalier ouvert laisse monter les voix vers le palier |
| Atelier | sous le logement 1 : dalle de béton, faux plafond isolant de 10 cm, porte coupe-feu vers le garage | bruit et vibrations de la fraiseuse et du tour : plots sous les machines, usage en journée ; avis d'un acousticien |
| Machines | local technique sous les pièces d'eau du 1er, jamais sous une chambre | la pompe à chaleur est à 3 m de la fenêtre de la chambre 2 du 1er, derrière un écran, et à 6 m de la maison voisine : eau chaude produite le jour, mode silencieux la nuit, étude acoustique avant l'achat (règle : au plus 5 dB(A) au-dessus du bruit de fond le jour, 3 la nuit) |
| Froid | 10 cm d'isolant sur les murs (compris dans les surfaces) | isolant sous la dalle du 1er : dans le faux plafond de l'atelier ; à prévoir aussi au-dessus du local technique, non dessiné ; par grand froid, vider le bac à laver de l'atelier et ses tuyaux |
| Humidité | extraction dans les pièces d'eau ; skis, chaussures et vélos mouillés restent dans l'appentis, hors de la maison | le mur nord du 1er est contre la terre, sur 1,35 m de haut à l'ouest et toute la hauteur à l'est, comme tout le mur nord du rez-de-chaussée : relever traces d'eau, drain et étanchéité avant de le doubler, et prévoir une lame d'air, soit 15 cm au lieu de 10 ; garage enterré à l'est : air pris en bas des portes et rejeté au-dessus, en façade sud |
| Coupure de courant | murs et dalles lourds, qui gardent la chaleur quelques heures | aucun chauffage de secours, puisqu'il n'y a ni poêle ni radiateur : prévoir au tableau un inverseur pour groupe électrogène |

**Dehors.** Cour, escalier béton, passage, terrasse, route du Camp et façades voisines suivent les vues de rue et le LiDAR. Autour, le relief, les routes et 67 maisons viennent des données de l'IGN jusqu'à 115 m ; arbres, haies, sols et couleur des toits sont relevés sur sa photographie aérienne (`core/data/releve-ortho.json`) ; au-delà, un panorama calculé montre les vraies crêtes, forêts et pistes, avec ou sans neige.

**Salons.** Aux deux étages, un canapé droit regarde l'écran, bien en face, avec un fauteuil. Au 1er, écran de 140 cm (55 pouces) pris dans un mur de lames de chêne, à 2 m du bord de l'assise, canapé convertible de trois places, 1,92 m de large ; on rejoint la porte-fenêtre en passant devant lui. Au 2e, écran de 165 cm (65 pouces) à 3,30 m, canapé convertible de trois places, 2,20 m, dos à la fenêtre sud, et derrière lui un fauteuil de lecture avec un pouf.

**Images.** Le rendu devait donner l'impression de la réalité, pas d'une simulation. Quatre reprises, dans l'ordre de ce qui trahit une image de synthèse :

| Défaut | Réponse |
|---|---|
| Lumière plate, blancs brûlés ou gris | lampes et soleil à leurs vraies proportions ; exposition et balance des blancs mesurées comme dans un appareil photo, les mêmes dans l'image et dans la visite |
| Tissus raides, objets de jouet | coussins, couettes, plaids, oreillers et rideaux obtenus par une simulation de tissu ; arêtes adoucies ; vélos, skis, chaises, luges et fraise à neige redessinés |
| Matières lisses et neuves | enduits, bois, pierre, métal et carrelage refaits, avec leur relief et leur usure ; façades vieillies |
| Dehors en décor peint | relief réel, 65 000 conifères, prairies et maisons calculés en volume, été et hiver ; vu de l'intérieur, le dehors reste lisible derrière les vitres |

Aux principaux points de vue, l'appareil se place comme pour une photo d'intérieur (de niveau, plus bas que le regard, champ étroit) et une image calculée rayon par rayon remplace la vue 3D tant qu'on ne bouge pas. Des photos à 360° du même calcul entourent le visiteur, en 23 points de la maison et de ses abords, à quelques pas les uns des autres dans les grandes pièces ; la visite s'ouvre sur l'une d'elles, et une visite guidée en enchaîne onze.

## 3. Avant et après

<!-- indicateurs -->
| Logement 1 : 1er étage | Avant | Après |
|---|---|---|
| Couchages permanents | 4 | 4 |
| Couchages au plus, appoint compris | 4 | 6 |
| Chambres | 2 | 2 |
| Places à table | 4 | 6 |
| Places au salon | 3 | 4 |
| Douches | 1 | 1 |
| WC | 1 | 1 |
| Lave-vaisselle | 0 | 1 |
| Micro-ondes | 0 | 1 |
| Lave-linge et sèche-linge | 1 + 0 | 1 + 1 |
| Plan de travail libre | 0,6 m | 2,2 m |
| Rangements | 7,7 m³ | 6,2 m³ |
| Surface au sol | 51,4 m² | 49,7 m² |

| Logement 2 : 2e étage et combles | Avant | Après |
|---|---|---|
| Couchages permanents | 5 | 5 |
| Couchages au plus, appoint compris | 6 | 7 |
| Chambres | 2 | 3 |
| Places à table | 6 | 7 |
| Places au salon | 4 | 5 |
| Baignoire | 0 | 1 |
| Douches | 1 | 1 |
| WC | 1 | 2 |
| Lave-vaisselle | 0 | 1 |
| Micro-ondes | 0 | 1 |
| Lave-linge et sèche-linge | 1 + 0 | 1 + 1 |
| Plan de travail libre | 1,7 m | 3,4 m |
| Rangements | 12,4 m³ | 16,4 m³ |
| Surface au sol | 97,1 m² | 95,3 m² |
| dont 1,80 m de hauteur et plus | 72,8 m² | 71,5 m² |
| Surface habitable au sens de la loi | 70,0 m² | 68,7 m² |
| Mezzanine, puis simple palier | 21,0 m² | 4,7 m² |

| Maison | Avant | Après |
|---|---|---|
| Couchages permanents | 9 | 9 |
| Couchages au plus | 10 | 13 |
| Douches | 2 | 2 |
| Baignoire | 0 | 1 |
| WC | 2 | 3 |
| Lave-linge au garage | 1 | 0 |
| Paires de skis | 6 | 13 |
| Paires de chaussures au séchage | 0 | 16 |
| Vélos à l’abri | 0 | 13 |
| Places de voiture, cour comprise | 1 | 2 |
| dont à l’abri | 1 | 2 |
| Bornes de recharge | 0 | 1 |
| Garage | 25,5 m² | 27,0 m² |
| Atelier de bricolage | 15,0 m² | 45,5 m² |
| Local technique | 14,3 m² | 9,8 m² |
| Local vélos et skis, dans l’abri existant | 0,0 m² | 20,3 m² |
| Surface chauffée des logements | 148,5 m² | 145,1 m² |
| Surface habitable au sens de la loi | 121,3 m² | 118,4 m² |
| Garages, atelier et local technique | 54,9 m² | 82,3 m² |
<!-- /indicateurs -->

Capacité confortable : les couchages permanents, soit 4 et 5 personnes. Capacité occasionnelle : 6 et 7, convertibles ouverts. Rangements : volumes utiles, à 10 % près. Places au salon : une par 55 cm d'assise au moins, pouf compris. Plan de travail : hors évier et plaque.

De l'air (décision 42), part du sol sans meuble, entre la 2.0.0 et la 2.1.0 : séjour du 1er 57 → 70 %, pièces de vie du 2e 54 → 74 %, combles 54 → 60 %, garage 65 → 75 %, atelier 71 → 78 %. Depuis l'échange de la 2.2.0, l'atelier est libre à 80 % sous la maison ; deux voitures prennent 60 % du garage.

## 4. Scénarios d'usage

Vérifiés sur le modèle : débattement des portes, marche simulée depuis la cour, et passage de 52 cm au moins jusque devant 84 équipements et fenêtres, mobilier en place (46 cm pour une fenêtre des combles).

| Situation | Réponse | Limite |
|---|---|---|
| Une famille, une semaine | Logement 1 : 4 couchages et 2 d'appoint, table pour 6, lave-linge et sèche-linge | la chambre 2 n'a qu'une petite fenêtre au nord |
| Deux familles | Deux entrées, des compteurs séparés pour chaque logement, un compteur électrique commun pour la pompe à chaleur, l'atelier, le garage et la borne ; aucun passage commun à l'intérieur | le local vélos et skis et le garage sont partagés |
| Occupation maximale, 13 personnes | 9 couchages permanents, 4 en convertible ; 2 douches, une baignoire et 3 WC | les séjours servent alors de chambres ; au 1er, six personnes partagent une douche et un WC |
| Retour de ski à plusieurs | Entrée par la cour, skis au râtelier, banc de 3 places au fond, 16 paires de chaussures au séchoir juste à côté, patères et tablette à casques | on se relaie sur le banc ; local non chauffé ; on remonte ensuite chez soi, en chaussures, par l'escalier extérieur existant |
| Grand repas | 6 et 7 places à table, la septième en appoint | pas de table unique pour toute la maison, sauf dehors en été |
| Petit-déjeuner échelonné | plan de travail libre dans les deux cuisines (§ 3), micro-ondes à hauteur d'yeux | |
| Douches à la suite | 300 L à 60 °C par logement, soit environ 9 douches de 50 L à 40 °C (7 si l'eau n'est stockée qu'à 50 °C) | juste suffisant : à confirmer par le chauffagiste |
| Soirée pendant que d'autres dorment | chambres du logement 2 à un autre étage, une porte à chacune | escalier ouvert : les voix et les odeurs montent jusqu'au palier ; au 1er, la chambre 2 touche la cuisine : cloison acoustique |
| Arrivée avec bagages | bagagerie et rangement sous la pente dans les combles, placard creusé dans la chambre 1 du 1er | |
| Ménage entre deux séjours | placard ménage au 1er, placards à linge et à produits sous l'escalier au 2e, aspirateur dans chaque logement | |
| Entretien technique | compteurs, coupures et ventilation du logement 1 au local technique, sans entrer dans les logements | les filtres du logement 2 sont dans son rangement des combles |
| Remplacer un ballon de 300 L | passage de 0,92 m jusqu'à l'atelier, puis porte de 2,15 m sur la cour | |
| Deux voitures et déneigement | deux places à l'abri, cour libre, coffres et fraise à neige | voitures compactes : la porte ouest fait 2,15 m, et il y a 76 cm entre les deux pour ouvrir les portières |
| Bricoler sans gêner | atelier fermé à clé, coupure générale, aspiration, bac à laver sur place ; 7 m de sol libre pour les pièces longues | les machines sont sous le séjour du 1er : en journée |
| Feu dans la cuisine du 2e, la nuit | détecteurs reliés entre eux, chambres fermées, fenêtre nord à portée d'échelle | un seul escalier pour cinq dormeurs, ouvert sur la pièce où est la cuisine : la fumée y monterait tout droit. À revoir avec un professionnel (écran ou porte en haut des marches) ; prévoir un extincteur et une couverture anti-feu par logement |
| Maison vide en hiver | coupures d'eau par logement, détecteurs de fuite, eau glycolée vers la pompe à chaleur | consigne hors gel à régler |
| Été | stores, volets, ventilation avec contournement, ouvrants sur deux façades | combles : isolation à fort déphasage à prévoir |

## 5. Nature des travaux

| Classe | Modifications |
|---|---|
| Aménagement | cloisons légères, cuisines, salles d'eau, placards, mobilier, sols, râteliers à vélos et à skis, établis de l'atelier |
| Technique | pompe à chaleur, ballons, plancher chauffant, ventilations, deux colonnes d'eau et d'évacuation, tableaux, borne de recharge, alimentation triphasée de la fraiseuse, prises du tour à bois et de l'aspirateur, prise réseau de l'atelier |
| Potentiellement structurel, à faire calculer | deux fenêtres de pignon, porte entre le garage et l'atelier, percements des dalles pour les gaines, tranchée sous la dalle du rez-de-chaussée, poids des chapes, auvents en console, neige sur la terrasse et la charpente |

Avant travaux : bureau d'études structure pour la dernière ligne, thermicien pour la pompe à chaleur et l'isolation, électricien et plombier pour les tracés, mairie pour l'ensemble du projet (deux logements, façades, auvents, abri).

## 6. Pompe à chaleur : ce qui est dessiné, ce qui ne l'est pas

- **Réservation** (dessinée) : place de l'unité, liaison, local technique, ballons, tampon, départs et compteurs par logement, collecteurs d'étage.
- **Ordre de grandeur** (indicatif) : environ 145 m² chauffés, rien au rez-de-chaussée ; eau chaude, 250 à 280 L à 60 °C par logement plein.
- **Surface chauffante** (à vérifier pièce par pièce) : 76 m² de boucles dessinées pour 145 m², parce que cuisines, placards et lits fixes n'en reçoivent pas. S'il en manque sous les combles, le même circuit peut alimenter des rampants chauffants ; pas de radiateur.
- **Eau de dégivrage** : recueillie dans un bac chauffé, elle rejoint l'évacuation du local technique par la même goulotte que les tuyaux, sans geler ni couler au sol.
- **Dimensionnement** (à faire) : aucune puissance n'est fixée. Il faut l'isolation réelle des murs, du toit et des dalles, les menuiseries, l'étanchéité à l'air, la température de base à 1 550 m, l'usage (résidence principale ou séjours), la température d'eau du plancher, la puissance électrique disponible et la distance aux chambres voisines.

## 7. Règles vérifiées dans le plan

- Fenêtre dont l'appui est à moins de 90 cm du sol : protection jusqu'à 1 m. C'est le cas des deux fenêtres proposées dans les pignons (75 cm), dessinées avec leurs barres d'appui.
- Autour d'une douche, ni prise ni lave-linge à moins de 60 cm. Au 1er, l'éclairage du miroir est à 80 cm de la pomme de douche : très basse tension, à faire confirmer par l'électricien. Les réglettes des placards des salles de bains, allumées par un contact de porte, sont aussi en très basse tension, leur alimentation hors des volumes de la douche et de la baignoire.
- Les deux ballons font 600 L. Au-delà de 400 L, l'eau doit sortir à 55 °C au moins, ou être portée plus haut une fois par jour : à prévoir avec la pompe à chaleur et son appoint.
- Rambarde de l'escalier : main courante à 1 m au-dessus des marches, barreaux verticaux de moins de 11 cm d'écart.
- Garage sous la terrasse, accolé à la maison : porte coupe-feu avec ferme-porte vers l'atelier.
- Devant la fraiseuse et l'établi : 0,80 m libres au moins pour l'opérateur.

Ces lectures ne remplacent pas l'avis de l'électricien, du chauffagiste ou du bureau de contrôle.

## 8. Charges de neige retenues comme ordre de grandeur

Zone C1 à confirmer, environ 3,6 kN/m² au sol à 1 550 m ; 2,9 kN/m² sur le toit ; 5 à 6 kN/m² sur la terrasse près de la façade, à cause de la neige qui tombe du toit. À remplacer par la note du bureau d'études.

## 9. Sources

- Neige : [annexe nationale de l'Eurocode 1](https://educnet.enpc.fr/pluginfile.php/40693/mod_resource/content/0/Charges%20de%20neige%20sur%20les%20constructions%20selon%20lEurocode%201%20–%20Partie%201-3.pdf), [e-Cahier CSTB 3655](https://www.icab.eu/force/doc/cstb_ecahier_3655_n.pdf), [fenêtres de toit au-dessus de 900 m](https://cmesmat.fr/media/catalog/product/attributes/7/s/7sAl7oLpmh8ON14Ve8pHX3pYzlgqfxnea1lOcz3LruqMyfyoeBzIeV1DHosFFZsn.pdf).
- Pompe à chaleur : [implantation, Xpair](https://conseils.xpair.com/consulter_savoir_faire/aerothermie-pompe-chaleur-air-eau/installation-pac-air-eau.htm), [bruit et écrans, Fédération française du bâtiment](https://www.ffbatiment.fr/techniques-batiment/equipements-techniques/chauffage-ventilation-climatisation/dossier-bam/comment-eviter-les-litiges-lies-au-bruit-1), [claustra à 1 m au moins, Effy](https://www.effy.fr/magazine/5-astuces-pour-cacher-votre-pompe-chaleur), [plancher sec mince](https://www.batiproduits.com/fiche/produits/plancher-chauffant-sec-invisible-et-ultra-mince-p426722573.html).
- Eau chaude : [seuil de 400 L, AQC](https://qualiteconstruction.com/wp-content/uploads/2024/07/Etude-Developpement-Legionelles-Reseaux-Hydrauliques-AQC.pdf), [55 °C ou montée quotidienne, fiche des services de l'État](https://www.calvados.gouv.fr/contenu/telechargement/23827/175679/file/Fiche%20m%C3%A9mo%20prevention-legionnelles-VF-3.pdf).
- Électricité des salles d'eau : [volumes de la NF C 15-100, Legrand](https://www.legrand.fr/questions-frequentes/quelle-est-la-norme-nf-c-15-100-pour-la-salle-de-bain).
- Appuis de fenêtre : [Service-Public](https://www.service-public.gouv.fr/particuliers/vosdroits/F481?lang=fr).
- Lits en hauteur : [DGCCRF](https://www.economie.gouv.fr/dgccrf/les-fiches-pratiques/lits-en-hauteur-ce-quil-faut-savoir-avant-dacheter).
- Escalier et garde-corps : [FCBA](https://www.biblio-bois.info/document/fiche-pob-escaliers-fcba-irabois/), [AQC](https://qualiteconstruction.com/wp-content/uploads/2024/05/Fiche-Qualite-Reglementaire-A01-Hauteurs-Protection-Garde-Corps-AQC.pdf).
- Garage sous logement : [arrêté sécurité incendie](https://www.legifrance.gouv.fr/loda/id/JORFTEXT000000474032/).
- Recharge : [ENGIE](https://particuliers.engie.fr/electricite/conseils-electricite/conseils-mobilite-electrique/schema-electrique-borne-recharge.html). Vélos : [Cerema](https://www.drieat.ile-de-france.developpement-durable.gouv.fr/IMG/pdf/presentation_cerema_le_bon_stationnement_velo_v0.1.pdf).
- Fraiseuse Ernault-Somua Z1C, photos et fiches regardées pour la dessiner, aucune conservée : [Kraffter](https://www.krafftermachinetools.fr/machines/detail/148/ernault-somua-z1c/), [Machineseeker, 1969](https://www.machineseeker.ie/ernault-somua-z1c/i-20804767), [UniMachines, 1975](https://unimachines.co.uk/toolroom-milling-machine-ernault-somua-z-1-c-1975-928.html), [version Z1C-ZHV1](https://www.machineseeker.nz/ernault+somua-z1c-zhv1/i-22270687), [HelloPro](https://www.hellopro.fr/fraiseuse-longitudinale-universelle-zhv1-1001210-5799427-produit.html) ; notices en vente chez [lathes.co.uk](https://store.lathes.co.uk/model/z1c-zhv1).
- Espace autour des machines : [INRS ED 79](https://inrs.fr/dam/jcr:11a859f9-0de5-4caf-afb0-4416d9fb096d/ed79.pdf).
- Extérieur et tableaux : IGN LiDAR HD, RGE ALTI, BD TOPO, BD Forêt, BD ORTHO (Licence Ouverte 2.0), cadastre ; vues de rue consultées pour mesurer, aucune image conservée.
