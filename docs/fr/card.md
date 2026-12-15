# Carte Lovelace

[English](../en/card.md)

Airing est livrée avec sa carte. Elle est **chargée automatiquement** par l'intégration : aucune ressource Lovelace à ajouter, et le navigateur reçoit la nouvelle version après chaque mise à jour (le fichier est servi par un chemin versionné).

## Ajouter la carte

Modifier un tableau de bord → **Ajouter une carte** → chercher **Aération** (ou « Airing »). L'éditeur visuel propose toutes les options. En YAML :

```yaml
type: custom:airing-card
```

Cela suffit : Airing n'a qu'une entrée, et la carte trouve seule ses pièces.

## Ce qu'elle affiche

**Une tuile par pièce**

- Nom, icône de fenêtre (ouverte ou fermée) et depuis combien de temps elle est ouverte.
- Le conseil en couleur : « Ouvrir pour assécher », « Ouvrir pour rafraîchir », « Tu peux refermer », « Rien à faire », avec la raison et ses valeurs (par exemple « assécher (8,9 g/m³ contre 5,1 dehors) », ou « air asséché : 7,1 g/m³ contre 6,8 dehors » quand on peut refermer).
- Température, humidité relative, humidité absolue dedans et dehors, excès d'humidité. Une pièce **sans capteur d'humidité** n'affiche que sa température. Une pièce avec capteurs de CO2 affiche aussi son CO2 (ppm), et son conseil peut être « Ouvrir pour renouveler l'air ».
- Pour une pièce à fenêtres motorisées : le **sélecteur de mode** (Notification, Automatique, Désactivé), le même réglage que l'entité « Mode des fenêtres » de la pièce.
- Pendant une **ouverture automatique** : la position, la raison et l'**heure de fermeture prévue** (durée maximale), par exemple « Ouverte automatiquement à 40 % pour assécher, fermeture prévue à 15:30 ».
- Des boutons, comme sur les notifications : **Ok** (fait taire la proposition pour cette pièce), **Ouvrir** (ouvre ses fenêtres motorisées, refusé sous la pluie ou par vent fort), **Fermer** (ferme ses fenêtres motorisées ; pour une ouverture automatique, la pièce les laisse).
- Une pièce dont le suivi est coupé est grisée.

**Bandeau maison** : température extérieure, pluie, rafales, nuit, quelqu'un à la maison, **fenêtres oubliées** (en rouge, une puce par raison avec son icône : pluie, froid, chaleur), rafraîchissement de nuit en cours, et deux interrupteurs : rafraîchissement de nuit et notifications.

**Journal du jour** : une frise par pièce de minuit à minuit, avec les ouvertures (barres), les **ouvertures automatiques** (barres rayées), l'occasion en cours (hachurée) et les occasions manquées (en orange), un trait rouge pour l'heure actuelle, un bilan en une ligne (« 3 ouverture(s), dont 2 utile(s) · 1 automatique(s) · 1 occasion(s) manquée(s) ») et les dernières ouvertures avec leur effet (humidité absolue avant → après, ou température pour une pièce sans humidité).

## Options

| Option | Défaut | Signification |
|---|---|---|
| `entry` | l'entrée Airing | Identifiant de l'entrée (utile seulement s'il y en a plusieurs) |
| `title` | « Aération » | Titre de la carte ; vide pour le masquer |
| `rooms` | toutes | Pièces à afficher, dans cet ordre (noms ou identifiants) |
| `show_house` | `true` | Bandeau maison |
| `show_journal` | `true` | Journal du jour |
| `compact` | `false` | Tuiles sans valeurs, journal sans la liste des ouvertures |

```yaml
type: custom:airing-card
title: Étage
rooms:
  - Chambre
  - Palier
show_journal: false
```

## Langue

Les textes suivent la langue de votre profil Home Assistant (anglais ou français).

## Dépannage

- **« Custom element doesn't exist: airing-card »** : recharger la page (Ctrl+F5) après l'installation ou une mise à jour ; l'intégration doit être chargée.
- **« Airing n'est pas chargé »** : l'entrée de l'intégration est désactivée ou n'a pas démarré ; voir Paramètres → Appareils et services.
