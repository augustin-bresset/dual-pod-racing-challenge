# Démarrage rapide

## Tester localement

```python
from simulator import Simulation
import json

with open("maps/map_001.json") as f:
    map_data = json.load(f)

sim = Simulation(map_data, with_enemies=True)

for _ in range(map_data["timeout"]):
    state = sim.get_state()
    actions = get_actions(state)   # votre fonction
    _, done, info = sim.step(actions)
    if done:
        break
```

## Soumettre

Créer un zip contenant `submission.py` et uploader sur CodaBench.
