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
| Personnes | Entités `person` qui reçoivent les notifications **quand elles sont à la maison**. Vide : toutes les personnes de la zone. |
| Zone de la maison | Quelqu'un est à la maison quand une personne est dans cette zone (par défaut `zone.home`). |

## 2. Nuit

Pas d'occasion la nuit. Au choix :

- **Une plage horaire** (par défaut 22:00 → 07:00), ou
- **L'état d'une entité** (`input_select`, `select`, `sensor`, `input_text`) et les valeurs qui valent « nuit », par exemple un sélecteur « moment de la journée » dont l'option `Nuit` vaut la nuit.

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
| Ouvrants | Capteurs d'ouverture (`on` = ouvert) ou `cover` (ouvert si ouvert ou position > 0). La pièce est ouverte quand l'un d'eux l'est. |

Une pièce passe en **inconnu** (ni occasion, ni conseil) quand aucune valeur de température ou d'humidité n'est disponible.

## 5. Réglages (options)

Paramètres → Appareils et services → Airing → **Configurer** : extérieur et présence, nuit, notifications, et **seuils** :

| Seuil | Par défaut |
|---|---|
| Rafraîchir : intérieur au-dessus de | 25 °C |
| Rafraîchir : extérieur plus frais d'au moins | 2 °C |
| Assécher : humidité relative à partir de | 60 % |
| Assécher : excès d'humidité à partir de | 2 g/m³ |
| Refermer : excès sous / extérieur sous | 1 g/m³ / 18 °C |
| Refermer : ouvert depuis au moins | 5 min |
| Délai avant une occasion / avant de la retirer | 15 min / 5 min |
| Occasion manquée à partir de | 15 min |
| Ouverture utile : baisse de | 0,5 g/m³ |
| Aération courte sous (5–10 min au lieu de 15–30 min) | 10 °C |
| Délai après un retour | 10 min |
| Effacer les notifications à | 04:00 |

## Comment elle décide

- **Assécher** : humidité relative intérieure ≥ 60 % **et** excès (humidité absolue intérieure − extérieure) ≥ 2 g/m³.
- **Rafraîchir** : intérieur > 25 °C **et** extérieur ≤ intérieur − 2 °C.
- Les conditions doivent tenir 15 min, tout fermé, hors nuit et hors pluie, pour que l'occasion commence. Elle se termine 5 min après leur disparition, tout de suite la nuit, sous la pluie ou quand on ouvre la pièce (elle est alors « saisie »).
- La **proposition** regroupe toutes les pièces qui ont une occasion et part vers les personnes présentes. Jusqu'à 3 pièces, un bouton **Ok** par pièce ; à partir de 4, un seul **Ok** pour toutes. **Ok** fait taire la pièce jusqu'à la fin de son occasion.
- Personne à la maison : rien n'est envoyé ; la proposition part 10 min après le retour de quelqu'un.
- **Tu peux refermer** : une pièce ouverte dont l'excès passe sous 1 g/m³ avec moins de 18 °C dehors, ouverte depuis 5 min (ou quand il pleut).
- Chaque jour à 4 h, les notifications de la veille sont effacées partout.
