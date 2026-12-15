# Aération (Airing) pour Home Assistant

[English version](README.md)

<img src="docs/brand/icon.svg" alt="Icône Aération" width="96" align="right">

**Aération** dit, pièce par pièce, **quand aérer, pourquoi, et quand refermer**. Elle tient un **journal** des aérations (utiles, inutiles, occasions manquées) et fournit un bilan à lire chaque soir.

- Calcule elle-même l'humidité absolue, l'excès d'humidité, le point de rosée et **toutes les valeurs de confort** de l'intégration Thermal Comfort (indice de chaleur, humidex, point de givre et risque de gel, ressentis…), dedans et dehors : plus besoin d'une autre intégration.
- Une **occasion** s'ouvre quand une pièce doit être **asséchée** (humide dedans, plus sec dehors) ou **rafraîchie** (chaud dedans, plus frais dehors), ou, avec un **capteur de CO2** facultatif, quand l'air est **confiné** (CO2 au-dessus de 1000 ppm, quel que soit le temps dehors), jamais la nuit ni sous la pluie.
- Ne prévient **que les personnes présentes**, avec un bouton **Ok** qui fait taire le rappel pour toute la fenêtre d'aération. Chaque pièce peut avoir **ses propres personnes** (le salon pour toute la famille, une chambre pour son occupant).
- **Fenêtres motorisées** : boutons **Ouvrir** et **Fermer** dans les notifications, ou une pièce en **mode automatique** qui les ouvre seule (pour assécher, rafraîchir ou renouveler l'air, à la position choisie) et referme ce qu'elle a ouvert quand l'air est renouvelé, après une durée maximale, la nuit, quand l'alarme est armée, sous la pluie ou par vent fort.
- **Pièces sans hygromètre** : une pièce avec une sonde de température seule peut quand même être rafraîchie (un palier ou une salle de bain sous les toits).
- **Rafraîchissement de nuit** : ouvre les fenêtres de toit le soir et la nuit quand il fait chaud dedans et plus frais dehors, et referme ce qu'elle a ouvert. La **sécurité pluie et vent** referme toute fenêtre motorisée ouverte.
- **Fenêtres oubliées** : alerte quand une fenêtre reste ouverte sous la pluie, dans le froid, ou fait entrer la chaleur un jour d'été.
- Dit quand on **peut refermer**.
- Plusieurs capteurs par pièce : moyennés, et les autres prennent le relais si l'un tombe en panne.
- Journal persistant, action `airing.get_journal` avec un bilan prêt à lire.
- Une **carte Lovelace**, chargée automatiquement : une tuile par pièce (conseil, valeurs, mode des fenêtres, ouverture automatique et son heure de fermeture, boutons Ok / Ouvrir / Fermer), bandeau maison et journal du jour.
- Entièrement configurée depuis l'interface, en français et en anglais.

## Installation

HACS → Intégrations → ⋮ → Dépôts personnalisés → `https://github.com/lunarok/ha-airing` (Intégration), puis installer **Airing** et redémarrer Home Assistant. Détails dans [docs/fr/installation.md](docs/fr/installation.md).

## Configuration

Paramètres → Appareils et services → Ajouter une intégration → **Airing**. Ajoutez ensuite une **Pièce** par pièce depuis la page de l'intégration. Voir [docs/fr/configuration.md](docs/fr/configuration.md).

## Documentation

- [Installation](docs/fr/installation.md)
- [Configuration](docs/fr/configuration.md)
- [Entités](docs/fr/entities.md)
- [Actions et événements](docs/fr/actions.md)
- [Carte Lovelace](docs/fr/card.md)
- [Dépannage](docs/fr/troubleshooting.md)
- [FAQ](docs/fr/faq.md)

## Feuille de route

| Version | Contenu |
|---|---|
| 0.1 ✓ | Pièces, calculs, occasions (assécher et rafraîchir), conseils, notifications de proposition et « tu peux refermer », boutons Ok, personnes présentes uniquement, plusieurs capteurs par pièce, journal persistant, `get_journal`, diagnostics, réparations |
| 0.2 ✓ | Fenêtres motorisées (bouton « Ouvrir »), personnes autorisées par pièce, toutes les valeurs de confort (indice de chaleur, niveau de confort…), fenêtres oubliées, rafraîchissement de nuit |
| 0.2.1 ✓ | « Tu peux refermer » en toute saison, selon la raison de l'ouverture ; registre des appareils de Home Assistant 2026.8+ |
| 0.3 ✓ | Pièces sans hygromètre, ouverture et fermeture automatiques des fenêtres motorisées par pièce, rappel de durée maximale d'ouverture, « prévenir même absent » par pièce |
| 0.4 ✓ | Carte Lovelace : tuiles par pièce avec mode des fenêtres, ouverture automatique et boutons, bandeau maison, journal du jour |
| 1.0 ✓ | Capteurs de CO2 facultatifs par pièce : occasion « renouveler l'air », « tu peux refermer » quand le CO2 est redescendu, mode automatique, journal, carte |
| 1.1 ✓ | Fenêtres oubliées qui font entrer la chaleur (été), avec un interrupteur ; écart de froid facultatif par rapport à la pièce |
| Plus tard | La prévision météo pour le meilleur moment |

## Licence

Voir [LICENSE](LICENSE).
