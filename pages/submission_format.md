# Format de soumission

Soumettez une archive zip contenant un fichier `submission.py` avec la fonction :

```python
def get_actions(state):
    # state : dict avec pods, enemies, checkpoint, turn, timeout
    # retourne : [(tx1, ty1, thrust1), (tx2, ty2, thrust2)]
    ...
```

## Structure de state

```python
state = {
    "pods":    [{"x", "y", "vx", "vy", "angle"}, ...],  # 2 pods joueurs
    "enemies": [{"x", "y", "vx", "vy", "angle"}, ...],  # 2 ennemis
    "checkpoint": {"x", "y", "radius"},                  # checkpoint courant
    "checkpoint_index":  int,
    "checkpoints_total": int,
    "turn":    int,
    "timeout": int,
}
```
