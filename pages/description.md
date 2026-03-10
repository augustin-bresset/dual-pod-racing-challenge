# Dual Pod Racing Challenge

Contrôlez **deux vaisseaux** pour atteindre une séquence de checkpoints le plus rapidement possible, tout en évitant deux vaisseaux ennemis.

## Règles

- Arène 2D 16 000 × 9 000 unités
- Vous contrôlez 2 pods, 2 ennemis vous chassent
- Checkpoints séquentiels — un seul pod suffit à valider
- Collisions : rebondissement élastique
- Timeout par carte → score partiel

## Score

- Terminé : `reference_time / finish_turn` (1.0 = égal référence, >1.0 = plus rapide)
- Timeout : score partiel sur checkpoints atteints
- Score global = moyenne sur 20 cartes
