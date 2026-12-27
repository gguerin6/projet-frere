# Refonte de décembre 2026

Reprise complète de l'aménagement à partir de la version 1.0.0. Tout l'intérieur reste une proposition : rien n'a été mesuré sur place, et ce document ne vaut ni étude de structure, ni étude thermique, ni autorisation. Les cotes sont dans `core/data/building.json`, les réseaux dans `reseaux.json`, les points à vérifier dans `validations.json` (vue « À vérifier » de l'application).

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
| Vers l'est, pied dans le salon | on traverse le salon pour sortir des combles, et son bruit monte droit aux chambres | écarté |
| **Vers l'ouest, pied dans l'entrée** | des combles à la porte d'entrée sans passer par la cuisine ni le salon ; cloison vitrée côté repas, placards sous les marches | **retenu** : 16 hauteurs de 18,25 cm, giron 21,8 cm, échappée 2,12 m |
| Vers l'ouest, trémie couverte sur 18 cm | échappée réduite à 1,94 m pour gagner un peu de sol en haut | écarté |
| Départ tournant | marches en éventail au pied de l'escalier | écarté |
| Colimaçon, en U, cage commune aux deux logements | trémie à agrandir, ou 14 m² perdus | écartés |

**Toit.** Le relevé laser de l'IGN place le faîtage à 11,72 m, avec une pente de 43 %. En supposant 35 cm de toiture isolée, il reste 2,65 m au faîtage. C'est la première cote à mesurer sur place, avec la position des poutres : elle règle tout le dernier niveau.

**Combles.** On ne tient debout (1,80 m) que sur 4 m de large, au milieu.

| Organisation | Couchages | Pour | Contre |
|---|---|---|---|
| Chambre de 3 et mezzanine (1.0.0) | 5 | volume ouvert | 21 m² peu utiles, un lit sous la pente, pas de sanitaires |
| Chambre de 3 agrandie sur la mezzanine | 6 | peu de cloisons | trois personnes sans intimité, toujours pas de salle d'eau |
| **Trois chambres, salle d'eau, palier** | 7 | intimité, douche et WC à l'étage, lits et coffres sous les pentes | plus de cloisons, trois petites fenêtres à percer dans les pignons |

La chambre pour trois existe encore, au sud-ouest : trois lits de 90, têtes du côté haut, pieds sous la pente. La chambre 2 a un lit de 140 : un lit de 160 ne laissait que 36 cm de passage ou poussait les dormeurs sous la pente. La chambre 3 a deux lits de 90. La mezzanine disparaît : aucun plancher supplémentaire, donc aucune charge nouvelle à justifier.

**1er étage.** Même façade, mais les pièces d'eau sont resserrées autour de la gaine. On gagne une suite avec douche et WC pour la chambre 1, une cabine de quatre couchages (deux lits superposés de 90 × 190 face à face, allée de 1,06 m), une vraie cuisine en L et une table pour 8.

**Garages et voitures.** Trois places : une sous la terrasse, une compacte dans le garage du rez-de-chaussée, une dans la cour, parallèle à la façade. Celle de la cour est devant la porte du garage sous la terrasse : on la déplace pour sortir l'autre. Transformer le garage du rez-de-chaussée en local à skis aurait coûté une place de plus : c'est l'ancien atelier, peu utile, qui le devient.

**Atelier de bricolage.** Demandé en cours de projet pour le propriétaire, qui a déjà sa fraiseuse dans les garages. Il prend la moitié est du volume sous la terrasse : 13,7 m² fermés, porte vitrée au sud, cloison isolante à deux vantaux coulissants vers la place voisine (environ 26 m² cloison ouverte, voiture sortie). Aucun couchage perdu ; une voiture passe dans la cour.

| Autre solution | Pourquoi non |
|---|---|
| Moitié ouest, sous la terrasse | 2,22 m de large seulement |
| Tout le volume sous la terrasse | il ne reste qu'une place à l'abri |
| Garage du rez-de-chaussée | sous le séjour du 1er, coupe l'accès au local à skis, sans lumière |
| Local à skis | sous une chambre, sans fenêtre, trop étroit pour la fraiseuse |
| Cloison fixe | 0,40 m seulement pour ouvrir la portière de la voiture voisine |
| Aérotherme pour le chauffage | il souffle la poussière : panneaux rayonnants électriques, à la demande (l'atelier est hors du volume chauffé) |

**Fraiseuse.** Ernault-Somua Z1C, dessinée d'après 28 photos d'annonces et une fiche de vendeur (§ 9) : table de 1 200 × 300 mm, courses de 710, 250 et 400 mm, 1,35 à 1,7 t selon l'annonce, 380 V. Il lui faut 2,40 m de large course de table comprise (2,00 m au repos), 1,36 m de profondeur et 1,62 m de haut, 1,85 m tête levée. Elle est placée au fond de l'atelier, dos au mur nord, opérateur du côté de la porte vitrée. À relever sur la machine : poids, encombrement, alimentation, dalle qui la porte, garage où elle se trouve.

**Appentis.** Gardé, dans sa forme d'origine. Il abrite 17 vélos et un poste d'entretien (établi, étau, pompe à pied) : personne n'a besoin d'entrer dans l'atelier du propriétaire pour régler un frein. Le démonter n'aurait donné qu'une place dehors, sous la neige.

**Local à skis évolutif.** Une seule pièce de 18,6 m², rien de scellé au sol, eau, évacuation et électricité en attente.

| Autre usage | Ce qu'il demande |
|---|---|
| Vélos et randonnée | déposer le râtelier et le banc, crochets sur les rails en place |
| Buanderie et réserve | raccorder les machines sur les attentes, aucun percement |
| Jeux et projection | doubler le plafond contre le bruit, poser un revêtement |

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
| **Derrière la maison, sous le toit du bûcher existant, côté ouest** | invisible de la route des Launes et de la cour ; à l'abri de la neige du ciel et de celle du toit ; murs sans fenêtre derrière elle ; 6 m de tuyaux au lieu de 11 | pas de soleil, neige poussée depuis la route du Camp, fenêtre de la chambre 2 à 3 m |
| Bande ouest | cachée, contre le local technique | moins de 2 m de large, la neige du toit y tombe, véranda voisine à 2,50 m |
| Terrasse ou talus nord-est | loin des chambres | seul extérieur du logement 1, porte du voisin à 4 m, visible par la grille |
| Machine à l'intérieur, reliée dehors par des conduits | rien à cacher | deux gros conduits à travers les garages, une place perdue, peu de modèles |

Ce que le dessin prévoit contre ces trois défauts : châssis à 85 cm du sol, air soufflé vers le nord et qui s'écoule à l'ouest, où le terrain descend ; claustra à lames inclinées au nord et à l'ouest, qui retient la neige, laisse passer l'air et coupe la vue depuis la route du Camp ; cloison entre l'air aspiré et l'air soufflé, pour que la machine ne reprenne pas son propre air froid ; écran plein, absorbant côté machine, entre elle et la fenêtre. Rien ne dépasse de l'emprise ni du toit du bûcher. Il faudra dégager le devant après chaque gros déneigement, et choisir un modèle qui accepte un claustra à 1,40 m de sa grille.

**Neige.** Aucune fenêtre de toit : à 23° de pente et 1 550 m d'altitude, elles seraient couvertes une partie de l'hiver et à la limite basse des notices. Trois fenêtres de pignon les remplacent. Arrêts de neige au-dessus des entrées, auvents, coffres de déneigement, fraise au garage. Le toit du bâtiment voisin, à l'est, descend lui aussi vers l'escalier et le passage qui mènent au logement 1 : ses arrêts de neige sont à voir avec le voisin.

**Confort.** Ce qui est prévu, et ce qui n'est pas dessiné dans le modèle.

| Sujet | Prévu | À ne pas oublier |
|---|---|---|
| Bruit entre les deux logements | dalle béton existante, chape chauffante posée sur un isolant acoustique, gaines doublées de laine minérale | nature et épaisseur des dalles inconnues |
| Bruit dans un logement | chambres du logement 2 à un autre étage que le salon, cloison de 9 cm garnie de laine entre la chambre 2 du 1er et la cuisine, et derrière l'écran du séjour, qui touche la chambre 1 ; ventilateur du local à skis placé dans le garage | portes pleines pour les chambres |
| Atelier | sous la terrasse, hors des logements, cloison isolante | bruit et vibrations de la fraiseuse : la poser sur des plots, éviter la nuit |
| Machines | local technique sous les pièces d'eau du 1er, jamais sous une chambre | la pompe à chaleur est à 3 m de la fenêtre de la chambre 2 du 1er, derrière un écran, et à 6 m de la maison voisine : eau chaude produite le jour, mode silencieux la nuit, étude acoustique avant l'achat (règle : au plus 5 dB(A) au-dessus du bruit de fond le jour, 3 la nuit) |
| Froid | 10 cm d'isolant sur les murs (compris dans les surfaces) | isolant sous la dalle du 1er, au-dessus des garages et du local à skis : non dessiné, il ramène leur hauteur libre de 2,65 m vers 2,50 m |
| Humidité | extraction dans les pièces d'eau et le local à skis, séchage à l'air soufflé, rien de mouillé au-delà du banc | garages enterrés à l'est : air pris en bas des portes et rejeté au-dessus, en façade sud, sans chauffage |
| Coupure de courant | murs et dalles lourds, qui gardent la chaleur quelques heures | aucun chauffage de secours, puisqu'il n'y a ni poêle ni radiateur : prévoir au tableau un inverseur pour groupe électrogène |

**Dehors.** Cour, escalier béton, passage, terrasse, route du Camp et façades voisines suivent les vues de rue et le LiDAR. Autour, le relief, les routes et 69 maisons viennent des données de l'IGN jusqu'à 115 m ; au-delà, un panorama calculé montre les vraies crêtes, forêts et pistes, avec ou sans neige.

**Salons.** Aux deux étages, un canapé d'angle dont l'aile principale regarde l'écran, bien en face, et des poufs rangés dessous ou contre la cloison. Au 1er, écran de 140 cm (55 pouces) à 2,70 m de l'assise, aile principale de trois places, retour convertible, huit places en tout ; la porte-fenêtre reste dégagée. Au 2e, écran de 125 cm (50 pouces) intégré à un meuble de rangement, aile principale de quatre places convertible, neuf places en tout.

**Images.** Le rendu devait donner l'impression de la réalité. Les voitures sont redessinées, le soleil est calculé en temps réel avec des ombres nettes, les blancs sont neutres, les enduits ont un grain, et l'image s'affine quand on s'arrête. Coussins, couettes, plaids et serviettes ont les plis d'une simulation de tissu, les tapis ont une épaisseur, et les pièces portent les objets d'un logement habité. Aux principaux points de vue, l'appareil se place comme pour une photo d'intérieur (de niveau, à 1,36 m du sol, champ étroit) et une image calculée rayon par rayon remplace la vue 3D tant qu'on ne bouge pas.

## 3. Avant et après

<!-- indicateurs -->
| Logement 1 : 1er étage | Avant | Après |
|---|---|---|
| Couchages permanents | 4 | 6 |
| Couchages au plus, appoint compris | 4 | 8 |
| Chambres | 2 | 2 |
| Places à table | 4 | 8 |
| Places au salon | 3 | 8 |
| Douches | 1 | 2 |
| WC | 1 | 2 |
| Lave-vaisselle | 0 | 1 |
| Micro-ondes | 0 | 1 |
| Lave-linge et sèche-linge | 1 + 0 | 1 + 1 |
| Plan de travail libre | 0,6 m | 2,2 m |
| Rangements | 7,7 m³ | 9,0 m³ |
| Surface au sol | 51,4 m² | 50,9 m² |

| Logement 2 : 2e étage et combles | Avant | Après |
|---|---|---|
| Couchages permanents | 5 | 7 |
| Couchages au plus, appoint compris | 6 | 9 |
| Chambres | 2 | 3 |
| Places à table | 6 | 9 |
| Places au salon | 4 | 9 |
| Douches | 1 | 2 |
| WC | 1 | 2 |
| Lave-vaisselle | 0 | 1 |
| Micro-ondes | 0 | 1 |
| Lave-linge et sèche-linge | 1 + 0 | 1 + 1 |
| Plan de travail libre | 1,7 m | 3,8 m |
| Rangements | 12,4 m³ | 21,1 m³ |
| Surface au sol | 97,1 m² | 94,6 m² |
| dont 1,80 m de hauteur et plus | 72,8 m² | 70,7 m² |
| Mezzanine, puis simple palier | 21,0 m² | 4,7 m² |

| Maison | Avant | Après |
|---|---|---|
| Couchages permanents | 9 | 13 |
| Couchages au plus | 10 | 17 |
| Douches | 2 | 4 |
| WC | 2 | 4 |
| Lave-linge au garage | 1 | 0 |
| Paires de skis | 6 | 20 |
| Chaussures de ski au séchage | 0 | 24 |
| Casiers | 0 | 20 |
| Vélos à l’abri | 0 | 17 |
| Places de voiture, cour comprise | 1 | 3 |
| dont à l’abri | 1 | 2 |
| Bornes de recharge | 0 | 1 |
| Garages modélisés | 25,5 m² | 39,3 m² |
| Atelier de bricolage | 15,0 m² | 13,7 m² |
| Local technique | 14,3 m² | 9,8 m² |
| Surface chauffée des logements | 148,5 m² | 145,6 m² |
| Garages, atelier, local à skis et local technique | 54,9 m² | 81,3 m² |
<!-- /indicateurs -->

Capacité confortable : les couchages permanents, soit 6 et 7 personnes. Capacité occasionnelle : 8 et 9, convertibles ouverts. Rangements : volumes utiles, à 10 % près. Places au salon : une par 55 cm d'assise au moins, poufs compris. Plan de travail : hors évier et plaque.

## 4. Scénarios d'usage

Vérifiés sur le modèle : débattement des portes, marche simulée depuis la cour, et passage de 52 cm au moins jusque devant 83 équipements et fenêtres, mobilier en place (46 cm pour une fenêtre des combles).

| Situation | Réponse | Limite |
|---|---|---|
| Une famille, une semaine | Logement 1 : 6 couchages, table pour 8, séchage de 6 m, lave-linge et sèche-linge | la chambre 2 n'a qu'une petite fenêtre au nord |
| Deux familles | Deux entrées, deux compteurs, aucun passage commun à l'intérieur | le local à skis et les garages sont partagés |
| Occupation maximale, 17 personnes | 13 couchages permanents, 4 en convertible ; 4 douches et 4 WC | les salons servent alors de chambres, et la laverie du 2e ne s'ouvre que par le salon |
| Retour de ski à plusieurs | Entrée par le garage, banc de 10 places, mouillé d'un côté et sec de l'autre, 24 paires de chaussures et 9 vestes au séchage, le reste dans 20 casiers ventilés | deux services au-delà de 10 personnes ; on remonte ensuite chez soi par l'escalier extérieur existant |
| Grand repas | 8 et 9 places à table, extensibles d'une chaise | pas de table unique pour 17, sauf dehors en été |
| Petit-déjeuner échelonné | plan de travail libre de 2,2 et 3,8 m, micro-ondes à hauteur d'yeux | |
| Douches à la suite | 300 L à 60 °C par logement, soit environ 9 douches de 50 L à 40 °C (7 si l'eau n'est stockée qu'à 50 °C) | juste suffisant : à confirmer par le chauffagiste |
| Soirée pendant que d'autres dorment | porte coulissante entre le séjour et l'escalier, chambres du logement 2 à un autre étage | au 1er, la chambre 2 touche la cuisine : cloison acoustique |
| Arrivée avec bagages | bagagerie dans les combles, coffres sous pente, casiers et bacs sous les lits dans la cabine | |
| Ménage entre deux séjours | placard ménage au 1er, cellier au 2e, aspirateur dans chaque logement | |
| Entretien technique | compteurs, coupures et filtres au local technique, sans entrer dans les logements | |
| Remplacer un ballon de 300 L | passage de 0,92 m jusqu'au garage | |
| Trois voitures et déneigement | deux places à l'abri, une dans la cour, coffres et fraise à neige | la voiture de la cour se déplace pour sortir celle de la terrasse et pour déneiger ; celle du rez-de-chaussée doit être compacte, la porte fait 2,15 m |
| Bricoler sans gêner | atelier fermé à clé, coupure générale, aspiration, bac à laver dans le garage voisin | les pièces longues demandent d'ouvrir la cloison et de sortir la voiture |
| Feu dans la cuisine du 2e, la nuit | détecteurs reliés entre eux, chambres fermées, fenêtre nord à portée d'échelle | un seul escalier pour sept dormeurs ; il arrive face à la porte d'entrée, une porte coulissante le sépare de la cuisine : à revoir avec un professionnel ; prévoir un extincteur et une couverture anti-feu par logement |
| Maison vide en hiver | coupures d'eau par logement, détecteurs de fuite, eau glycolée vers la pompe à chaleur | consigne hors gel à régler |
| Été | stores, volets, ventilation avec contournement, ouvrants sur deux façades | combles : isolation à fort déphasage à prévoir |

## 5. Nature des travaux

| Classe | Modifications |
|---|---|
| Aménagement | cloisons légères, cuisines, salles d'eau, placards, mobilier, sols, ski room, râteliers à vélos, cloison et établis de l'atelier |
| Technique | pompe à chaleur, ballons, plancher chauffant, ventilations, deux colonnes d'eau et d'évacuation, tableaux, borne de recharge, alimentation 380 V de la fraiseuse |
| Potentiellement structurel, à faire calculer | trois fenêtres de pignon, porte entre la maison et les garages, percements des dalles pour les gaines, tranchée sous la dalle du rez-de-chaussée, poids des chapes, auvents en console, neige sur la terrasse et la charpente |

Avant travaux : bureau d'études structure pour la dernière ligne, thermicien pour la pompe à chaleur, mairie pour les percements en façade.

## 6. Pompe à chaleur : ce qui est dessiné, ce qui ne l'est pas

- **Réservation** (dessinée) : place de l'unité, liaison, local technique, ballons, tampon, départs et compteurs par logement, collecteurs d'étage.
- **Ordre de grandeur** (indicatif) : environ 146 m² chauffés et 18,6 m² tempérés (local à skis) ; eau chaude, 250 à 280 L à 60 °C par logement plein.
- **Surface chauffante** (à vérifier pièce par pièce) : 68 m² de boucles dessinées pour 146 m², parce que cuisines, placards et lits fixes n'en reçoivent pas. S'il en manque sous les combles, le même circuit peut alimenter des rampants chauffants ; pas de radiateur.
- **Eau de dégivrage** : recueillie dans un bac chauffé, elle rejoint l'évacuation du local technique par la même goulotte que les tuyaux, sans geler ni couler au sol.
- **Dimensionnement** (à faire) : aucune puissance n'est fixée. Il faut l'isolation réelle des murs, du toit et des dalles, les menuiseries, l'étanchéité à l'air, la température de base à 1 550 m, l'usage (résidence principale ou séjours), la température d'eau du plancher, la puissance électrique disponible et la distance aux chambres voisines.

## 7. Règles vérifiées dans le plan

- Fenêtre dont l'appui est à moins de 90 cm du sol : protection jusqu'à 1 m. C'est le cas des trois fenêtres proposées dans les pignons (75 cm), dessinées avec leurs barres d'appui.
- Autour d'une douche, ni prise ni lave-linge à moins de 60 cm. Le miroir éclairé de la salle d'eau de la chambre 1 est plus près : le choisir en classe II, protégé contre les projections.
- Les deux ballons font 600 L. Au-delà de 400 L, l'eau doit sortir à 55 °C au moins, ou être portée plus haut une fois par jour : à prévoir avec la pompe à chaleur et son appoint.
- Garage sous logement : portes coupe-feu avec ferme-porte vers la maison.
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
