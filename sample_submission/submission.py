"""
Soumission baseline — Dual Pod Racing Challenge.

Stratégie : viser le checkpoint courant en ligne droite, plein gaz.
Ignore les ennemis. Score attendu : ~0.3–0.5 (orbite fréquente).

Interface requise :
    get_actions(state) -> [(tx1, ty1, thrust1), (tx2, ty2, thrust2)]

Format de state :
    state = {
        "pods": [
            {"x": float, "y": float, "vx": float, "vy": float, "angle": float},
            {"x": float, "y": float, "vx": float, "vy": float, "angle": float},
        ],
        "enemies": [
            {"x": float, "y": float, "vx": float, "vy": float, "angle": float},
            {"x": float, "y": float, "vx": float, "vy": float, "angle": float},
        ],
        "checkpoint":        {"x": float, "y": float, "radius": float},
        "checkpoint_index":  int,   # index du checkpoint courant
        "checkpoints_total": int,   # nombre total de checkpoints
        "turn":              int,
        "timeout":           int,
    }
"""

import math


def get_actions(state):
    """
    Renvoie une action pour chaque pod joueur.
    Chaque action : (target_x, target_y, thrust)
      - target_x, target_y : point visé (le pod tourne vers ce point, max 18°/tour)
      - thrust : poussée appliquée dans la direction courante (0–200)
    """
    cp = state["checkpoint"]
    cp_x, cp_y = cp["x"], cp["y"]

    actions = []
    for pod in state["pods"]:
        # Vitesse actuelle
        speed = math.sqrt(pod["vx"] ** 2 + pod["vy"] ** 2)

        # Distance au checkpoint
        dx   = cp_x - pod["x"]
        dy   = cp_y - pod["y"]
        dist = math.sqrt(dx * dx + dy * dy)

        # Freinage simple : ralentir si on va trop vite et qu'on est proche
        if dist < speed * 3:
            thrust = 0
        else:
            thrust = 200

        actions.append((cp_x, cp_y, thrust))

    return actions
