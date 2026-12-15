# Configuration

[English](../en/configuration.md)

Tout se fait depuis l'interface. Il y a une seule entrée Aération ; les pièces s'y ajoutent comme sous-entrées **Pièce**.

## 1. Extérieur et présence

| Champ | Signification |
|---|---|
| Température extérieure | Un ou plusieurs capteurs. La moyenne de ceux disponibles est utilisée. |
| Humidité extérieure | Humidité relative, un ou plusieurs capteurs. |
| Humidité absolue extérieure | Facultatif : capteurs existants en g/m³, utilisés à la place du calcul. |
| Capteurs de pluie | `binary_sensor` ; il pleut quand l'un d'eux est allumé. Pas d'occasion sous la pluie. |
| Personnes | Entités `person` qui reçoivent les notifications **quand elles sont à la maison**. Vide : tout le monde. Une pièce peut avoir ses propres personnes (voir Pièces). |
| Zone de la maison | Quelqu'un est à la maison quand une personne est dans cette zone (par défaut `zone.home`). |
| Capteurs de rafales | Facultatif. La plus forte compte (km/h, m/s, mph ou nœuds). Utilisés par le rafraîchissement de nuit et la sécurité vent. |

Astuce : ajouter les capteurs de pluie des fenêtres de toit aux capteurs de pluie : il pleut alors dès que l'un d'eux voit la pluie.

## 2. Nuit

Pas d'occasion la nuit. Au choix :

- **Une plage horaire** (par défaut 22:00 → 07:00), ou
- **L'état d'une entité** (`input_select`, `select`, `sensor`, `input_text`) et les valeurs qui valent « nuit », par exemple un sélecteur « moment de la journée » dont l'option `Nuit` vaut la nuit.

La **journée** sert au rafraîchissement de nuit, qui ne fonctionne qu'en dehors de la journée (soir, nuit et matin) : une plage horaire (par défaut 08:00 → 20:00), ou les valeurs de l'entité qui valent « journée » (vide : la journée, c'est quand il ne fait pas nuit).

## 3. Notifications

| Envoyer par | Ce qui se passe |
|---|---|
| Application compagnon des personnes présentes | Les téléphones de chaque personne (`notify.mobile_app_*`, trouvés d'après les traceurs de la personne). Les notifications portent des boutons **Ok**. Si personne n'est joignable sur un téléphone, une notification Home Assistant est créée à la place. |
| Une action (script) | Votre action est appelée avec les variables `title`, `message`, `tag`, `link`, `clear` (vrai pour retirer la notification), `actions` (les boutons Ok, au format de l'application compagnon), `recipients` (personnes présentes) et `notify_services`. |
| Notification Home Assistant | Une notification persistante. |

**Données de l'action** : associe ces variables aux champs de votre script. Exemple pour un script qui prend `titre`, `message`, `tag`, `lien`, `effacer` :

```yaml
titre: "{{ title }}"
message: "{{ message }}"
tag: "{{ tag }}"
lien: "{{ link }}"
effacer: "{{ clear }}"
boutons: "{{ actions }}"
```

Laisser vide pour recevoir les variables telles quelles.

**Lien du tableau de bord** : ouvert en touchant la notification (par exemple `/lovelace/aeration`).

## 4. Pièces

Sur la page de l'intégration, **Ajouter une pièce** :

| Champ | Signification |
|---|---|
| Nom | Affiché dans les notifications et le journal. |
| Zone (pièce HA) | L'appareil de la pièce est placé dans cette zone. |
| Capteurs de température | Un ou plusieurs. **Moyennés** ; si l'un est indisponible, les autres sont utilisés. |
| Capteurs d'humidité | Facultatif. Humidité relative, un ou plusieurs, même règle. **Vide : une pièce à température seule** (voir plus bas). |
| Capteurs d'humidité absolue | Facultatif, utilisés à la place du calcul (demande aussi l'humidité relative). |
| Capteurs de CO2 | Facultatif, en ppm. La valeur la plus haute compte. Ajoute la raison « renouveler l'air » (voir plus bas). |
| Ouvrants | Capteurs d'ouverture (`on` = ouvert) ou **fenêtres motorisées** (`cover`, ouvertes si ouvertes ou position > 0). La pièce est ouverte quand l'un d'eux l'est. |
| Capteurs de pluie de la pièce | Facultatif, par exemple le capteur de pluie d'une fenêtre de toit. Ajoutés à la pluie de la maison, pour cette pièce seulement (pas d'occasion, ses fenêtres motorisées sont refermées). |
| Personnes | Qui reçoit les notifications de la pièce. Vide : les personnes des réglages. Exemple : le salon pour toute la famille, une chambre pour son seul occupant. |
| Prévenir même hors de la maison | Envoyer les notifications de cette pièce à ses personnes même absentes : pour ouvrir ou fermer des fenêtres motorisées depuis un téléphone, ou pour une pièce technique. Les pièces à fenêtres motorisées de la 0.2 le gardent. |
| Durée maximale d'ouverture | 30 min par défaut, **10 min** quand il fait plus froid dehors que le seuil d'aération courte (10 °C). Au-delà, « tu peux refermer (ouverte depuis 30 min) », et une ouverture automatique est refermée. `0` : pas de limite. |

Une pièce passe en **inconnu** (ni occasion, ni conseil) quand aucune valeur de température, ou (avec des capteurs d'humidité) aucune valeur d'humidité, n'est disponible.

### Pièce à température seule

Sans capteur d'humidité, une pièce ne peut **qu'être rafraîchie** : pas d'occasion d'assécher, ni humidité absolue, excès, point de rosée ou valeurs de confort (ces entités ne sont pas créées, et sont retirées quand on enlève l'humidité d'une pièce). Son conseil vaut `open_to_cool`, `close` ou `nothing`, et une ouverture est **utile** si elle a saisi une occasion ou baissé la température de 0,5 °C (seuil « Ouverture utile : baisse de température de »). Usage typique : un palier ou une salle de bain sous les toits, avec des fenêtres de toit et une sonde de température.

### CO2 (facultatif)

Une pièce avec des **capteurs de CO2** (`sensor` de classe `carbon_dioxide`, en ppm) gagne une troisième raison d'aérer, **renouveler l'air** (`co2`). Avec plusieurs capteurs, la valeur **la plus haute** compte : la pièce est aussi confinée que son pire recoin. Une pièce sans capteur de CO2 se comporte exactement comme avant.

- **Occasion** quand le CO2 atteint 1000 ppm (seuil « Renouveler l'air : CO2 à partir de »), **quelles que soient l'humidité et la température extérieures** : un air confiné vaut la peine d'être renouvelé même s'il fait humide ou chaud dehors. La pluie, la nuit (voir le mode automatique plus bas), les délais, Ok et les personnes de la pièce s'appliquent comme pour les autres raisons. Par temps froid, la proposition dit « 5 à 10 min » et la durée maximale d'ouverture par temps froid (10 min) s'applique.
- **Conseil** `open_to_ventilate` (« Ouvrir pour renouveler l'air ») ; assécher l'emporte quand les deux s'appliquent.
- **Tu peux refermer** quand le CO2 passe sous 800 ppm (`co2_low`), quand il ne baisse plus (moins de 30 ppm en 10 min, `co2_plateau`), quand la pièce se refroidit alors qu'il fait froid dehors (`room_cold`), ou après la durée maximale d'ouverture.
- Une ouverture est aussi **utile** si elle a baissé le CO2 de 200 ppm. Le journal de ces pièces ajoute `co2_before`, `co2_after` et `co2_drop`, et le résumé affiche « CO2 1450 → 720 ppm » pour une aération pour air confiné.
- Un capteur **CO2** (ppm, valeur la plus haute) est créé sur l'appareil de la pièce.
- **Mode automatique** : « Renouveler l'air » peut être coché dans « Ouvrir automatiquement pour » (à la position d'ouverture). Il n'est pas coché d'office pour une pièce déjà en automatique. La nuit, la pièce ne renouvelle un air confiné qu'en mode automatique avec « Ouvrir aussi la nuit » coché, **sans aucune notification** (ni à l'ouverture ni à la fermeture) ; une pièce en mode Notification ne propose jamais la nuit. La sécurité pluie et vent referme toujours les fenêtres.

### Fenêtres motorisées d'une pièce

Quand une pièce a des fenêtres motorisées (`cover`), une seconde étape règle leur usage :

| Réglage | Signification | Défaut |
|---|---|---|
| Mode | **Notification** : un bouton **Ouvrir** sur la proposition et **Fermer** sur « tu peux refermer » (comme en 0.2). **Automatique** : la pièce les ouvre et les referme seule. **Désactivé** : la pièce ne les commande jamais (ni boutons, ni action, et la sécurité pluie les laisse tranquilles sauf si ce sont des fenêtres du rafraîchissement de nuit). Aussi un sélecteur **Mode des fenêtres** sur l'appareil de la pièce. | Notification |
| Fenêtres à piloter | Les fenêtres ouvertes et refermées en mode automatique. | toutes |
| Position d'ouverture | Curseur. Exemple : 40 %, assez pour renouveler l'air sans laisser entrer la pluie fine. | 100 % |
| Position pour assécher / pour rafraîchir | Facultatif, une position par raison (par exemple 100 % pour assécher, 30 % pour rafraîchir). Avec les deux raisons, la plus grande. | position d'ouverture |
| Ouvrir automatiquement pour | Assécher, rafraîchir, renouveler l'air (pièces avec CO2). | assécher et rafraîchir |
| Conditions qui empêchent d'ouvrir | Entités qui interdisent d'ouvrir : une alarme bloque sauf si `disarmed`, les autres entités bloquent quand elles sont `on`, ou dans les **états bloquants** indiqués. Indisponible ou absente : bloque. Tant que l'une bloque, ce que la pièce a ouvert est refermé. | aucune |
| Ouvrir aussi la nuit (rafraîchir, renouveler l'air) | Rafraîchir, et renouveler un air confiné (CO2, si « Renouveler l'air » est coché) la nuit, sans notification pour le CO2. Sinon la nuit referme ce que la pièce a ouvert. | non |
| Prévenir des ouvertures automatiques | Une notification à l'ouverture (avec un bouton **Fermer**) et à la fermeture, avec la raison. | oui |

**Mode automatique**, pas à pas :

- **Ouverture** quand l'occasion de la pièce commence (après le délai de 15 min), pour une raison autorisée, sans condition bloquante, sans pluie (maison ou pièce), avec des rafales sous 30 km/h (avec un capteur de rafales), hors nuit (sauf « ouvrir aussi la nuit », pour rafraîchir ou le CO2), et seulement les fenêtres fermées. Rien ne bouge dans les 2 minutes qui suivent le démarrage de Home Assistant.
- **Elle ne referme que ce qu'elle a ouvert**, au premier de ces cas : « tu peux refermer » (air renouvelé, pièce rafraîchie…), durée maximale, nuit, condition bloquante, pluie ou vent fort (la sécurité), suivi de la pièce coupé, mode repassé à Notification ou Désactivé. Elle ne rouvre pas avant 30 min.
- **Reprise en main** : une fenêtre déplacée de plus de 5 % par rapport à la position commandée, ou refermée à la main, n'est plus gérée jusqu'à sa prochaine ouverture. Une fenêtre qui n'y arrive pas en 10 min est abandonnée.
- Ce qu'elle a ouvert survit à un redémarrage. Pas de « tu peux refermer » pour ce qu'elle referme elle-même, ni de proposition pour la pièce : une information à la place (« 🤖 Chambre : Fenêtre de toit ouverte(s) à 40 % pour assécher (…) » avec **Fermer**, puis « 🪟 Chambre : Fenêtre de toit refermée(s) (air asséché : …) »), une notification par pièce, remplacée.
- Le journal marque ces ouvertures `automatic: true`, et le bilan ajoute « Dont 2 ouverture(s) automatique(s) ».

Exemple, **une pièce sous les toits en automatique** : Palier, sonde de température seule, 2 fenêtres de toit, le capteur de pluie d'une fenêtre de toit comme pluie de la pièce ; Automatique, position d'ouverture 30 %, rafraîchir seulement, condition `alarm_control_panel.maison` (bloque sauf désarmée), ouvrir aussi la nuit pour rafraîchir, durée maximale 120 min (et 120 min par temps froid). Le palier se rafraîchit alors seul jour et nuit, et referme quand il fait assez frais, plus chaud dehors, quand l'alarme est armée, qu'il pleut ou qu'il vente.

### Rafraîchissement de nuit ou pièce en automatique ?

- Le **rafraîchissement de nuit** (Configurer → Rafraîchissement de nuit) pilote un groupe de fenêtres sur une seule température moyenne, la nuit seulement, avec ses propres seuils. Simple pour tout un étage.
- Une **pièce en automatique** décide avec ses propres capteurs, jour et nuit (avec « ouvrir aussi la nuit »), pour assécher ou rafraîchir, et dit pourquoi elle referme.
- Les deux peuvent cohabiter : une fenêtre appartient à celui qui l'a ouverte, et l'autre ne la referme jamais (sauf la sécurité pluie et vent). Le rafraîchissement de nuit laisse à sa position une fenêtre ouverte par une pièce.

## 5. Réglages (options)

Paramètres → Appareils et services → Airing → **Configurer** : extérieur et présence, nuit, notifications, **seuils**, **fenêtres oubliées** et **rafraîchissement de nuit**.

### Seuils

| Seuil | Par défaut |
|---|---|
| Rafraîchir : intérieur au-dessus de | 25 °C |
| Rafraîchir : extérieur plus frais d'au moins | 2 °C |
| Assécher : humidité relative à partir de | 60 % |
| Assécher : excès d'humidité à partir de | 2 g/m³ |
| Refermer : excès sous | 1 g/m³ |
| Froid dehors : sous | 18 °C |
| Refermer : ouvert depuis au moins | 5 min |
| Refermer : baisse d'humidité sous (en 10 min) | 0,2 g/m³ |
| Refermer : pièce rafraîchie de (sous le seuil de rafraîchissement) | 2 °C, donc 23 °C |
| Température minimale de confort | 18 °C |
| Délai avant une occasion / avant de la retirer | 15 min / 5 min |
| Occasion manquée à partir de | 15 min |
| Ouverture utile : baisse de | 0,5 g/m³ |
| Ouverture utile : baisse de température de (pièces sans humidité) | 0,5 °C |
| Renouveler l'air : CO2 à partir de (pièces avec CO2) | 1000 ppm |
| Refermer : CO2 sous (inférieur au seuil ci-dessus) | 800 ppm |
| Ouverture utile : baisse du CO2 de | 200 ppm |
| Aération courte sous (5–10 min au lieu de 15–30 min) | 10 °C |
| Délai après un retour | 10 min |
| Effacer les notifications à | 04:00 |

### Fenêtres oubliées

Les capteurs d'ouverture de toutes les pièces sont surveillés, plus les **Autres fenêtres** (cuisine, salle de bain… hors des pièces). Pour la pluie et le froid, les fenêtres motorisées relèvent de la sécurité ci-dessous.

| Réglage | Par défaut |
|---|---|
| Pluie : ouverte sous la pluie depuis | 2 min (une fenêtre déjà ouverte quand la pluie commence est signalée tout de suite) |
| Froid : ouverte depuis / dehors sous | 30 min / 15 °C |
| Froid : aussi plus froid dehors que dedans de | 0 °C (désactivé : le seuil extérieur seul) |
| Chaleur : ouverte depuis | 15 min |
| Chaleur : plus chaud dehors que dedans de | 1 °C |
| Chaleur : dedans au-dessus de | 24 °C |
| Température intérieure des autres fenêtres | Vide : la moyenne des pièces |
| Rappel toutes les | 60 min |

**Chaleur qui entre** (été) : une fenêtre ouverte depuis 15 min alors qu'il fait au moins 1 °C de plus dehors que dedans, avec plus de 24 °C dedans, est signalée : « 🌡️ Il fait 31,0 °C dehors et 25,0 °C dedans (Chambre) : ferme Fenêtre chambre pour garder la fraîcheur. » Dedans, c'est la température de la pièce de la fenêtre ; pour les autres fenêtres, les capteurs de référence ou la moyenne des pièces. Rien n'est signalé quand la pièce a été ouverte pour la rafraîchir ou l'assécher (le conseil « tu peux refermer » s'en charge), ni pendant le rafraîchissement de nuit. Le signalement disparaît quand la fenêtre est refermée ou dès qu'il ne fait plus plus chaud dehors.

- Les fenêtres motorisées des pièces (mode Notification ou Automatique) et celles du rafraîchissement de nuit sont aussi surveillées pour la chaleur. Ouvertes à la main, elles reçoivent la notification avec un bouton **Fermer**. Ouvertes par une pièce en mode automatique, la pièce les referme elle-même (cause `heat_in`) et ne les rouvre pas tant qu'il fait plus chaud dehors, sauf pour rafraîchir ou assécher.
- S'active et se désactive avec l'interrupteur **Signaler la chaleur qui entre** : allumé pour une nouvelle installation, **éteint après une mise à jour depuis la 1.0** (rien ne change tant que vous ne l'allumez pas).

La notification part vers les personnes présentes (tout le monde si personne n'est à la maison) et disparaît quand les fenêtres sont refermées.

### Rafraîchissement de nuit

| Réglage | Par défaut |
|---|---|
| Fenêtres à ouvrir | Fenêtres motorisées (`cover`), par exemple les fenêtres de toit de l'étage |
| Capteurs de température intérieure | Leur moyenne est comparée à l'extérieur |
| Position d'ouverture | 25 % |
| Ouvrir : dedans au-dessus de / dehors plus frais d'au moins | 23 °C / 2 °C |
| Fermer : dedans sous | 21 °C |
| Fermer : dehors plus frais de moins de | 0,5 °C |
| Ouvrir : rafales sous | 30 km/h (avec un capteur de rafales) |
| Sécurité : fermer au-dessus de | 40 km/h |

S'active avec l'interrupteur **Rafraîchissement de nuit** (éteint par défaut).

## Comment elle décide

- **Assécher** : humidité relative intérieure ≥ 60 % **et** excès (humidité absolue intérieure − extérieure) ≥ 2 g/m³.
- **Rafraîchir** : intérieur > 25 °C **et** extérieur ≤ intérieur − 2 °C.
- **Renouveler l'air** (pièces avec capteurs de CO2) : CO2 ≥ 1000 ppm, quel que soit le temps dehors.
- Les conditions doivent tenir 15 min, tout fermé, hors nuit et hors pluie, pour que l'occasion commence. Elle se termine 5 min après leur disparition, tout de suite la nuit, sous la pluie ou quand on ouvre la pièce (elle est alors « saisie »).
- La **proposition** regroupe toutes les pièces qui ont une occasion et part vers les personnes présentes. Jusqu'à 3 pièces, un bouton **Ok** par pièce ; à partir de 4, un seul **Ok** pour toutes. **Ok** fait taire la pièce jusqu'à la fin de son occasion.
- Personne à la maison : rien n'est envoyé ; la proposition part 10 min après le retour de quelqu'un.
- **Tu peux refermer** suit la raison de l'ouverture, en toute saison, après 5 min d'ouverture :
  - **ouverte pour assécher** : excès sous 1 g/m³ (quelle que soit la température extérieure), humidité relative revenue 5 points sous le seuil d'assèchement (55 %), ou humidité absolue qui a baissé de moins de 0,2 g/m³ en 10 min ;
  - **ouverte pour rafraîchir** : pièce sous 23 °C (seuil de rafraîchissement − 2 °C), dehors plus assez frais (≥ dedans − 0,5 °C, le réglage du rafraîchissement de nuit), ou température qui a baissé de moins de 0,2 °C en 10 min ;
  - **ouverte pour renouveler l'air** : CO2 sous 800 ppm, CO2 qui a baissé de moins de 30 ppm en 10 min, ou, quand il fait moins de 18 °C dehors, pièce qui a perdu plus de 2 °C depuis l'ouverture ou qui passe sous 18 °C ;
  - ouverte pour **plusieurs raisons** : quand toutes sont atteintes ;
  - **ouverte sans occasion** : excès sous 1 g/m³, ou, quand il fait moins de 18 °C dehors, pièce qui a perdu plus de 2 °C depuis l'ouverture ou qui passe sous 18 °C ;
  - **toujours** quand il pleut, et quand la fenêtre est ouverte depuis plus que la durée maximale de la pièce (30 min, 10 min par temps froid), quel que soit le mode.

  La notification dit pourquoi (« air asséché : 7,1 g/m³ contre 6,8 dehors », « pièce rafraîchie à 22,8 °C », « dehors plus chaud que dedans »), tout comme l'attribut `close_reason` du capteur Conseil. Une fois donné, le conseil reste jusqu'à la fermeture (sauf pour la pluie).
- Chaque jour à 4 h, les notifications de la veille sont effacées partout.
- **Personnes par pièce** : chaque personne reçoit les pièces qui la concernent, dans une seule notification. Jusqu'à 3 pièces un **Ok** par pièce, à partir de 4 un seul **Ok**. Avec des fenêtres motorisées, des boutons **Ouvrir** s'ajoutent ; un téléphone affiche au plus 3 boutons, donc les boutons Ouvrir sont d'abord regroupés (« Ouvrir » pour toutes), puis les boutons Ok.
- **Rafraîchissement de nuit** (interrupteur allumé), hors journée : ouvre les fenêtres fermées quand la moyenne intérieure dépasse 23 °C, que dehors est plus frais d'au moins 2 °C, sans pluie et avec des rafales sous 30 km/h. Referme **seulement ce qu'elle a ouvert** à la pluie, au-delà de 40 km/h, quand dehors n'est plus plus frais (≥ dedans − 0,5 °C), sous 21 °C dedans, en journée ou quand on éteint l'interrupteur. Notifications à l'ouverture et à la fermeture.
- **Sécurité pluie et vent** : sous la pluie ou au-delà de 40 km/h, toute fenêtre motorisée ouverte est refermée, même ouverte à la main (pas celles d'une pièce en mode Désactivé). Les capteurs de pluie propres à une pièce referment les fenêtres de cette pièce. Une fenêtre encore ouverte après un ordre de fermeture (obstacle, panne) n'est pas recommandée pendant 10 minutes.
- Rien ne bouge pendant les 2 premières minutes après le démarrage de Home Assistant.
