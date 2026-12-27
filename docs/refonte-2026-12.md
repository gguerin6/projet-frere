# Refonte de décembre 2026

Reprise complète de l'aménagement à partir de la version 1.0.0. Tout l'intérieur reste une proposition : rien n'a été mesuré sur place, et ce document ne vaut ni étude de structure, ni étude thermique, ni autorisation. Les cotes sont dans `core/data/building.json`, les réseaux dans `reseaux.json`, les points à vérifier dans `validations.json` (vue « À vérifier » de l'application).

## 1. Ce qui n'allait pas

| Où | Constat (version 1.0.0) |
|---|---|
| Combles | Mezzanine de 21 m² qui servait surtout de couloir. Lit de 90 sous 1,20 à 1,57 m de plafond. Cinq dormeurs sans WC ni douche à l'étage. Lumière et aération par des fenêtres de toit que la neige recouvre. |
| Escalier | Trémie mal placée : la vraie est au milieu de la dalle. |
| 2e étage | Un seul WC, dans la salle de bain. Cuisine de 3,40 m sans lave-vaisselle. Cellier aveugle de 6,3 m². Table pour 6. |
| 1er étage | 8,5 m² de pièce d'eau pour une douche et un WC. Cuisine de 2,35 m avec 60 cm de plan libre. Table pour 4, canapé pour 3. |
| Rez-de-chaussée | Lave-linge au garage, 6 paires de skis, atelier sans usage, ni pompe à chaleur ni module hydraulique, garages sous terrasse non modélisés. |
| Dehors | Accès et abords inventés, différents de l'existant. La neige du versant est tombait devant l'entrée du logement 1. Paysage quelconque. |
| Partout | Aucun lave-vaisselle, aucun micro-ondes. |

## 2. Choix et alternatives

**Escalier.** Trémie existante gardée telle quelle : 2,64 × 0,88 m, centrée en x 5,00 ; y 3,53. Seul le sens était libre.

| Sens | Effet | Décision |
|---|---|---|
| Est-ouest | Le séjour tombe à 2,53 m de profondeur | écarté |
| Nord-sud, arrivée au sud | 6,7 m² de circulation dans les combles | écarté |
| Nord-sud, départ au sud, arrivée au nord | 3,5 m² de circulation, cuisine et salon de part et d'autre | **retenu** : 16 marches de 18,25 cm, giron 22 cm, échappée 1,94 m |
| Colimaçon, en U, cage commune aux deux logements | Trémie à agrandir, ou 14 m² perdus | écartés |

**Combles.** On ne tient debout que sur 5 m de large, au milieu.

| Organisation | Couchages | Pour | Contre |
|---|---|---|---|
| Chambre de 3 et mezzanine (1.0.0) | 5 | volume ouvert | 21 m² peu utiles, un lit sous la pente, pas de sanitaires |
| Chambre de 3 agrandie sur la mezzanine | 6 | peu de cloisons | trois personnes sans intimité, toujours pas de salle d'eau |
| **Trois chambres, salle d'eau, palier** | 7 | intimité, douche et WC à l'étage, lits et coffres sous les pentes | plus de cloisons, trois petites fenêtres à percer dans les pignons |

La chambre pour trois existe encore, au sud-ouest : lit de 160 et lit de 90, chacun là où la hauteur le permet. La mezzanine disparaît : aucun plancher supplémentaire, donc aucune charge nouvelle à justifier.

**1er étage.** Même façade, mais les pièces d'eau sont resserrées autour de la gaine. On gagne une suite avec douche et WC pour la chambre 1, une cabine de quatre couchages (deux lits superposés de 90 × 190 face à face, allée de 1,06 m), une vraie cuisine en L et une table pour 8.

**Garages et voitures.** Deux places sous la terrasse, tête-bêche pour ouvrir les portières dans le même intervalle, une compacte dans le garage du rez-de-chaussée. Transformer ce garage en local à skis aurait coûté une place : c'est l'ancien atelier, peu utile, qui le devient. La cour reste libre pour manœuvrer et déneiger.

**Appentis.** Gardé. Il abrite 17 vélos et, dans son angle sud-est, la pompe à chaleur. Le démonter n'aurait donné qu'une place dehors, sous la neige.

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

Emplacement : niche sud-est de l'appentis, support à 85 cm du sol pour rester au-dessus de la neige, soufflage au sud, reprise d'air par une claustra à l'est, à 9 m du local technique. La cour nord a été écartée : air froid piégé, neige du déneigement, pas de soleil.

**Neige.** Aucune fenêtre de toit : à 22° de pente et 1 550 m d'altitude, elles seraient couvertes une partie de l'hiver et à la limite basse des notices. Trois fenêtres de pignon les remplacent. Arrêts de neige au-dessus des entrées et sur l'appentis, auvents, coffres de déneigement, fraise au garage. Le toit du bâtiment voisin, à l'est, descend lui aussi vers l'escalier et le passage qui mènent au logement 1 : ses arrêts de neige sont à voir avec le voisin.

**Confort.** Ce qui est prévu, et ce qui n'est pas dessiné dans le modèle.

| Sujet | Prévu | À ne pas oublier |
|---|---|---|
| Bruit entre les deux logements | dalle béton existante, chape chauffante posée sur un isolant acoustique, gaines doublées de laine minérale | nature et épaisseur des dalles inconnues |
| Bruit dans un logement | chambres du logement 2 à un autre étage que le salon, cloison de 9 cm garnie de laine entre la chambre 2 du 1er et la cuisine, et derrière l'écran du séjour ; ventilateur du local à skis placé dans le garage | portes pleines pour les chambres |
| Machines | local technique sous les pièces d'eau du 1er, jamais sous une chambre | la pompe à chaleur est à 4 ou 5 m de la fenêtre de la chambre 1 du 1er : eau chaude produite le jour, mode silencieux la nuit |
| Froid | 10 cm d'isolant sur les murs (compris dans les surfaces) | isolant sous la dalle du 1er, au-dessus des garages et du local à skis : non dessiné, il ramène leur hauteur libre de 2,65 m vers 2,50 m |
| Humidité | extraction dans les pièces d'eau et le local à skis, séchage à l'air soufflé, rien de mouillé au-delà du banc | garages enterrés à l'est : air pris en bas des portes et rejeté au-dessus, en façade sud, sans chauffage |
| Coupure de courant | murs et dalles lourds, qui gardent la chaleur quelques heures | aucun chauffage de secours, puisqu'il n'y a ni poêle ni radiateur : prévoir au tableau un inverseur pour groupe électrogène |

**Dehors.** Cour, escalier béton, passage, terrasse, route du Camp et façades voisines suivent les vues de rue et le LiDAR. Autour, le relief, les routes et 69 maisons viennent des données de l'IGN jusqu'à 115 m ; au-delà, un panorama calculé montre les vraies crêtes, forêts et pistes, avec ou sans neige.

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
| Plan de travail libre | 1,7 m | 3,2 m |
| Rangements | 12,4 m³ | 22,4 m³ |
| Surface au sol | 97,1 m² | 94,9 m² |
| dont 1,80 m de hauteur et plus | 79,1 m² | 77,1 m² |
| Mezzanine, puis simple palier | 21,0 m² | 5,6 m² |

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
| Voitures à l’abri | 1 | 3 |
| Bornes de recharge | 0 | 1 |
| Garages modélisés | 25,5 m² | 53,5 m² |
| Local technique | 14,3 m² | 9,8 m² |
| Surface chauffée des logements | 148,5 m² | 145,8 m² |
| Garages, local à skis et local technique | 54,9 m² | 81,8 m² |
<!-- /indicateurs -->

Capacité confortable : les couchages permanents, soit 6 et 7 personnes. Capacité occasionnelle : 8 et 9, convertibles ouverts. Rangements : volumes utiles, à 10 % près. Places au salon : une par 55 cm d'assise au moins, poufs compris. Plan de travail : hors évier et plaque.

## 4. Scénarios d'usage

Vérifiés sur le modèle : débattement des portes, marche simulée depuis la cour, et passage de 52 cm au moins jusque devant 60 équipements et fenêtres, mobilier en place.

| Situation | Réponse | Limite |
|---|---|---|
| Une famille, une semaine | Logement 1 : 6 couchages, table pour 8, séchage de 6 m, lave-linge et sèche-linge | la chambre 2 n'a qu'une petite fenêtre au nord |
| Deux familles | Deux entrées, deux compteurs, aucun passage commun à l'intérieur | le local à skis et les garages sont partagés |
| Occupation maximale, 17 personnes | 13 couchages permanents, 4 en convertible ; 4 douches et 4 WC | les salons servent alors de chambres, et la laverie du 2e ne s'ouvre que par le salon |
| Retour de ski à plusieurs | Entrée par le garage, banc de 10 places, mouillé d'un côté et sec de l'autre, 24 paires de chaussures et 9 vestes au séchage, le reste dans 20 casiers ventilés | deux services au-delà de 10 personnes ; on remonte ensuite chez soi par l'escalier extérieur existant |
| Grand repas | 8 et 9 places à table, extensibles d'une chaise | pas de table unique pour 17, sauf dehors en été |
| Petit-déjeuner échelonné | plan de travail libre de 2,2 et 3,2 m, micro-ondes à hauteur d'yeux | |
| Douches à la suite | 300 L à 60 °C par logement, soit environ 9 douches de 50 L à 40 °C (7 si l'eau n'est stockée qu'à 50 °C) | juste suffisant : à confirmer par le chauffagiste |
| Soirée pendant que d'autres dorment | porte coulissante entre salon et escalier, chambres du logement 2 à un autre étage | au 1er, la chambre 2 touche la cuisine : cloison acoustique |
| Arrivée avec bagages | bagagerie dans les combles, coffres sous pente, casiers et bacs sous les lits dans la cabine | |
| Ménage entre deux séjours | placard ménage au 1er, cellier au 2e, aspirateur dans chaque logement | |
| Entretien technique | compteurs, coupures et filtres au local technique, sans entrer dans les logements | |
| Remplacer un ballon de 300 L | passage de 0,92 m jusqu'au garage | |
| Trois voitures et déneigement | trois places à l'abri, cour libre | la troisième doit être compacte ; deux des trois portes font 2,15 m, rétroviseurs à replier |
| Feu dans la cuisine du 2e, la nuit | détecteurs reliés entre eux, chambres fermées, fenêtre nord à portée d'échelle | un seul escalier pour sept dormeurs, ouvert sur la cuisine : à revoir avec un professionnel ; prévoir un extincteur et une couverture anti-feu par logement |
| Maison vide en hiver | coupures d'eau par logement, détecteurs de fuite, eau glycolée vers la pompe à chaleur | consigne hors gel à régler |
| Été | stores, volets, ventilation avec contournement, ouvrants sur deux façades | combles : isolation à fort déphasage à prévoir |

## 5. Nature des travaux

| Classe | Modifications |
|---|---|
| Aménagement | cloisons légères, cuisines, salles d'eau, placards, mobilier, sols, ski room, râteliers à vélos |
| Technique | pompe à chaleur, ballons, plancher chauffant, ventilations, deux colonnes d'eau et d'évacuation, tableaux, borne de recharge |
| Potentiellement structurel, à faire calculer | trois fenêtres de pignon, porte entre la maison et les garages, percements des dalles pour les gaines, tranchée sous la dalle du rez-de-chaussée, poids des chapes, auvents en console, neige sur la terrasse et la charpente |

Avant travaux : bureau d'études structure pour la dernière ligne, thermicien pour la pompe à chaleur, mairie pour les percements en façade.

## 6. Pompe à chaleur : ce qui est dessiné, ce qui ne l'est pas

- **Réservation** (dessinée) : place de l'unité, liaison, local technique, ballons, tampon, départs et compteurs par logement, collecteurs d'étage.
- **Ordre de grandeur** (indicatif) : environ 146 m² chauffés et 18,6 m² tempérés (local à skis) ; eau chaude, 250 à 280 L à 60 °C par logement plein.
- **Surface chauffante** (à vérifier pièce par pièce) : 78 m² de boucles dessinées pour 146 m², parce que cuisines, placards et lits fixes n'en reçoivent pas. S'il en manque sous les combles, le même circuit peut alimenter des rampants chauffants ; pas de radiateur.
- **Eau de dégivrage** : l'unité est à 85 cm du sol, au-dessus d'un lit de gravier qui absorbe l'eau. Le gel de cette évacuation et la glace au sol restent à traiter avec le chauffagiste, à l'écart du passage.
- **Dimensionnement** (à faire) : aucune puissance n'est fixée. Il faut l'isolation réelle des murs, du toit et des dalles, les menuiseries, l'étanchéité à l'air, la température de base à 1 550 m, l'usage (résidence principale ou séjours), la température d'eau du plancher, la puissance électrique disponible et la distance aux chambres voisines.

## 7. Règles vérifiées dans le plan

- Fenêtre dont l'appui est à moins de 90 cm du sol : protection jusqu'à 1 m. C'est le cas des deux fenêtres du pignon sud (75 cm), dessinées avec leurs barres d'appui.
- Autour d'une douche, ni prise ni lave-linge à moins de 60 cm. Le miroir éclairé de la salle d'eau de la chambre 1 est plus près : le choisir en classe II, protégé contre les projections.
- Les deux ballons font 600 L. Au-delà de 400 L, l'eau doit sortir à 55 °C au moins, ou être portée plus haut une fois par jour : à prévoir avec la pompe à chaleur et son appoint.
- Garage sous logement : portes coupe-feu avec ferme-porte vers la maison.

Ces lectures ne remplacent pas l'avis de l'électricien, du chauffagiste ou du bureau de contrôle.

## 8. Charges de neige retenues comme ordre de grandeur

Zone C1 à confirmer, environ 3,6 kN/m² au sol à 1 550 m ; 2,9 kN/m² sur le toit ; 5 à 6 kN/m² sur la terrasse près de la façade, à cause de la neige qui tombe du toit. À remplacer par la note du bureau d'études.

## 9. Sources

- Neige : [annexe nationale de l'Eurocode 1](https://educnet.enpc.fr/pluginfile.php/40693/mod_resource/content/0/Charges%20de%20neige%20sur%20les%20constructions%20selon%20lEurocode%201%20–%20Partie%201-3.pdf), [e-Cahier CSTB 3655](https://www.icab.eu/force/doc/cstb_ecahier_3655_n.pdf), [fenêtres de toit au-dessus de 900 m](https://cmesmat.fr/media/catalog/product/attributes/7/s/7sAl7oLpmh8ON14Ve8pHX3pYzlgqfxnea1lOcz3LruqMyfyoeBzIeV1DHosFFZsn.pdf).
- Pompe à chaleur : [implantation, Xpair](https://conseils.xpair.com/consulter_savoir_faire/aerothermie-pompe-chaleur-air-eau/installation-pac-air-eau.htm), [plancher sec mince](https://www.batiproduits.com/fiche/produits/plancher-chauffant-sec-invisible-et-ultra-mince-p426722573.html).
- Eau chaude : [seuil de 400 L, AQC](https://qualiteconstruction.com/wp-content/uploads/2024/07/Etude-Developpement-Legionelles-Reseaux-Hydrauliques-AQC.pdf), [55 °C ou montée quotidienne, fiche des services de l'État](https://www.calvados.gouv.fr/contenu/telechargement/23827/175679/file/Fiche%20m%C3%A9mo%20prevention-legionnelles-VF-3.pdf).
- Électricité des salles d'eau : [volumes de la NF C 15-100, Legrand](https://www.legrand.fr/questions-frequentes/quelle-est-la-norme-nf-c-15-100-pour-la-salle-de-bain).
- Appuis de fenêtre : [Service-Public](https://www.service-public.gouv.fr/particuliers/vosdroits/F481?lang=fr).
- Lits en hauteur : [DGCCRF](https://www.economie.gouv.fr/dgccrf/les-fiches-pratiques/lits-en-hauteur-ce-quil-faut-savoir-avant-dacheter).
- Escalier et garde-corps : [FCBA](https://www.biblio-bois.info/document/fiche-pob-escaliers-fcba-irabois/), [AQC](https://qualiteconstruction.com/wp-content/uploads/2024/05/Fiche-Qualite-Reglementaire-A01-Hauteurs-Protection-Garde-Corps-AQC.pdf).
- Garage sous logement : [arrêté sécurité incendie](https://www.legifrance.gouv.fr/loda/id/JORFTEXT000000474032/).
- Recharge : [ENGIE](https://particuliers.engie.fr/electricite/conseils-electricite/conseils-mobilite-electrique/schema-electrique-borne-recharge.html). Vélos : [Cerema](https://www.drieat.ile-de-france.developpement-durable.gouv.fr/IMG/pdf/presentation_cerema_le_bon_stationnement_velo_v0.1.pdf).
- Extérieur : IGN LiDAR HD, RGE ALTI, BD TOPO, BD Forêt (Licence Ouverte 2.0), cadastre ; vues de rue consultées pour mesurer, aucune image conservée.
