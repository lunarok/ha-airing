# Dépannage

[English](../en/troubleshooting.md)

- **Le conseil est « inconnu »** : aucune valeur de température ou d'humidité n'est disponible pour la pièce. Vérifiez les capteurs dans Outils de développement → États.
- **Pas de notification** : vérifiez que quelqu'un est à la maison (entité *Quelqu'un à la maison*), qu'il ne fait pas nuit, que *Suspendre les notifications* est éteint et que la pièce est *Suivie*. Les notifications attendent 10 min après le retour de quelqu'un.
- **Réparation « personne ne peut être notifié »** : aucune personne configurée n'a de téléphone avec l'application compagnon. Associez le traceur du téléphone à la personne (Paramètres → Personnes), ou choisissez un autre mode d'envoi.
- **Réparation « entités introuvables »** : un capteur a été renommé ou supprimé. Modifiez la pièce (⋮ → Reconfigurer) ou les réglages.
- **Diagnostics** : Paramètres → Appareils et services → Airing → ⋮ → Télécharger les diagnostics (personnes, lien et action masqués). Joignez-les à un [ticket](https://github.com/lunarok/ha-airing/issues).
- **Journaux de débogage** :

```yaml
logger:
  logs:
    custom_components.airing: debug
```
