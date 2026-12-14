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
| Capteurs d'humidité | Humidité relative, un ou plusieurs, même règle. |
| Capteurs d'humidité absolue | Facultatif, utilisés à la place du calcul. |
| Ouvrants | Capteurs d'ouverture (`on` = ouvert) ou **fenêtres motorisées** (`cover`, ouvertes si ouvertes ou position > 0). La pièce est ouverte quand l'un d'eux l'est. |
| Position d'ouverture | Position des fenêtres motorisées quand on appuie sur **Ouvrir** (par défaut 100 %). |
| Personnes | Qui reçoit les notifications de la pièce. Vide : les personnes des réglages. Exemple : le salon pour toute la famille, une chambre pour son seul occupant. |

Les **fenêtres motorisées** ajoutent des boutons aux notifications : **Ouvrir** sur la proposition, **Fermer** sur « tu peux refermer ». Leurs personnes sont prévenues **même hors de la maison**, puisqu'elles peuvent ouvrir ou fermer depuis leur téléphone. Les fenêtres ne sont jamais ouvertes sous la pluie ni par vent fort.

Une pièce passe en **inconnu** (ni occasion, ni conseil) quand aucune valeur de température ou d'humidité n'est disponible.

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
| Aération courte sous (5–10 min au lieu de 15–30 min) | 10 °C |
| Délai après un retour | 10 min |
| Effacer les notifications à | 04:00 |

### Fenêtres oubliées

Les capteurs d'ouverture de toutes les pièces sont surveillés, plus les **Autres fenêtres** (cuisine, salle de bain… hors des pièces). Les fenêtres motorisées relèvent de la sécurité ci-dessous.

| Réglage | Par défaut |
|---|---|
| Pluie : ouverte sous la pluie depuis | 2 min (une fenêtre déjà ouverte quand la pluie commence est signalée tout de suite) |
| Froid : ouverte depuis / dehors sous | 30 min / 15 °C |
| Rappel toutes les | 60 min |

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
- Les conditions doivent tenir 15 min, tout fermé, hors nuit et hors pluie, pour que l'occasion commence. Elle se termine 5 min après leur disparition, tout de suite la nuit, sous la pluie ou quand on ouvre la pièce (elle est alors « saisie »).
- La **proposition** regroupe toutes les pièces qui ont une occasion et part vers les personnes présentes. Jusqu'à 3 pièces, un bouton **Ok** par pièce ; à partir de 4, un seul **Ok** pour toutes. **Ok** fait taire la pièce jusqu'à la fin de son occasion.
- Personne à la maison : rien n'est envoyé ; la proposition part 10 min après le retour de quelqu'un.
- **Tu peux refermer** suit la raison de l'ouverture, en toute saison, après 5 min d'ouverture :
  - **ouverte pour assécher** : excès sous 1 g/m³ (quelle que soit la température extérieure), humidité relative revenue 5 points sous le seuil d'assèchement (55 %), ou humidité absolue qui a baissé de moins de 0,2 g/m³ en 10 min ;
  - **ouverte pour rafraîchir** : pièce sous 23 °C (seuil de rafraîchissement − 2 °C), dehors plus assez frais (≥ dedans − 0,5 °C, le réglage du rafraîchissement de nuit), ou température qui a baissé de moins de 0,2 °C en 10 min ;
  - ouverte pour **les deux** : quand les deux sont atteints ;
  - **ouverte sans occasion** : excès sous 1 g/m³, ou, quand il fait moins de 18 °C dehors, pièce qui a perdu plus de 2 °C depuis l'ouverture ou qui passe sous 18 °C ;
  - **toujours** quand il pleut.

  La notification dit pourquoi (« air asséché : 7,1 g/m³ contre 6,8 dehors », « pièce rafraîchie à 22,8 °C », « dehors plus chaud que dedans »), tout comme l'attribut `close_reason` du capteur Conseil. Une fois donné, le conseil reste jusqu'à la fermeture (sauf pour la pluie).
- Chaque jour à 4 h, les notifications de la veille sont effacées partout.
- **Personnes par pièce** : chaque personne reçoit les pièces qui la concernent, dans une seule notification. Jusqu'à 3 pièces un **Ok** par pièce, à partir de 4 un seul **Ok**. Avec des fenêtres motorisées, des boutons **Ouvrir** s'ajoutent ; un téléphone affiche au plus 3 boutons, donc les boutons Ouvrir sont d'abord regroupés (« Ouvrir » pour toutes), puis les boutons Ok.
- **Rafraîchissement de nuit** (interrupteur allumé), hors journée : ouvre les fenêtres fermées quand la moyenne intérieure dépasse 23 °C, que dehors est plus frais d'au moins 2 °C, sans pluie et avec des rafales sous 30 km/h. Referme **seulement ce qu'elle a ouvert** à la pluie, au-delà de 40 km/h, quand dehors n'est plus plus frais (≥ dedans − 0,5 °C), sous 21 °C dedans, en journée ou quand on éteint l'interrupteur. Notifications à l'ouverture et à la fermeture.
- **Sécurité pluie et vent** : sous la pluie ou au-delà de 40 km/h, toute fenêtre motorisée ouverte est refermée, même ouverte à la main. Une fenêtre encore ouverte après un ordre de fermeture (obstacle, panne) n'est pas recommandée pendant 10 minutes.
- Rien ne bouge pendant les 2 premières minutes après le démarrage de Home Assistant.
