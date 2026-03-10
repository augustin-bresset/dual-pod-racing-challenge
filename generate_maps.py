"""
Génère les 20 cartes du challenge Dual Pod Racing et calcule les temps de référence.
Usage : python3 generate_maps.py

Produit :
  ingestion_program/maps/map_001.json … map_020.json
  reference_data/maps/map_001.json    … map_020.json   (même contenu)
  public_data/maps/map_001.json       … map_005.json   (cartes publiques)
"""

import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "ingestion_program"))
from simulator import Simulation, MAX_THRUST

# ── Paramètres ────────────────────────────────────────────────────────────────
N_MAPS          = 20
N_PUBLIC        = 5
N_CHECKPOINTS   = 10
ARENA_W         = 16000
ARENA_H         = 9000
MARGIN          = 1200
MIN_CP_DIST     = 2800
CHECKPOINT_RAD  = 600
# timeout = N_CHECKPOINTS * TURNS_PER_CP
TURNS_PER_CP    = 80


# ── Génération d'une carte ────────────────────────────────────────────────────
def generate_map(map_id: str, seed: int) -> dict:
    rng = random.Random(seed)

    # Checkpoints bien espacés
    checkpoints = []
    attempts = 0
    while len(checkpoints) < N_CHECKPOINTS and attempts < 50_000:
        x = rng.randint(MARGIN, ARENA_W - MARGIN)
        y = rng.randint(MARGIN, ARENA_H - MARGIN)
        if all(math.dist((x, y), (cx, cy)) >= MIN_CP_DIST
               for cx, cy in checkpoints):
            checkpoints.append((x, y))
        attempts += 1

    if len(checkpoints) < N_CHECKPOINTS:
        raise RuntimeError(f"Impossible de placer {N_CHECKPOINTS} checkpoints "
                           f"avec seed={seed}")

    # Départs joueurs (centre, légèrement décalés)
    cx, cy = ARENA_W // 2, ARENA_H // 2
    pod1_start   = {"x": cx - 300, "y": cy,  "angle": 0}
    pod2_start   = {"x": cx + 300, "y": cy,  "angle": 0}

    # Ennemis dans des coins opposés
    ex1 = rng.randint(MARGIN, MARGIN + 2000)
    ey1 = rng.randint(MARGIN, MARGIN + 2000)
    ex2 = rng.randint(ARENA_W - MARGIN - 2000, ARENA_W - MARGIN)
    ey2 = rng.randint(ARENA_H - MARGIN - 2000, ARENA_H - MARGIN)
    enemy1_start = {"x": ex1, "y": ey1, "angle": 0}
    enemy2_start = {"x": ex2, "y": ey2, "angle": 0}

    timeout = N_CHECKPOINTS * TURNS_PER_CP

    map_data = {
        "map_id":           map_id,
        "width":            ARENA_W,
        "height":           ARENA_H,
        "checkpoints":      [{"x": x, "y": y} for x, y in checkpoints],
        "checkpoint_radius": CHECKPOINT_RAD,
        "pod1_start":       pod1_start,
        "pod2_start":       pod2_start,
        "enemy1_start":     enemy1_start,
        "enemy2_start":     enemy2_start,
        "timeout":          timeout,
        "reference_time":   None,   # rempli après
    }

    ref_time = compute_reference_time(map_data)
    map_data["reference_time"] = ref_time
    return map_data


# ── Agent de référence (omniscient, sans ennemis) ─────────────────────────────
def _ref_action(pod_dict: dict, cp_x: float, cp_y: float) -> tuple:
    """
    Stratégie : plein gaz, mais freine si la vitesse projetée vers le
    checkpoint est négative (orbite imminente) ou si on s'en approche
    trop vite sans pouvoir s'arrêter.
    """
    px, py   = pod_dict["x"],  pod_dict["y"]
    vx, vy   = pod_dict["vx"], pod_dict["vy"]
    dx, dy   = cp_x - px, cp_y - py
    dist     = math.sqrt(dx * dx + dy * dy)
    speed    = math.sqrt(vx * vx + vy * vy)

    # Projection de la vitesse sur la direction checkpoint
    vel_toward = (vx * dx + vy * dy) / dist if dist > 1 else 0

    # Freine si :
    # – le pod s'éloigne (vel_toward < 0)
    # – ou il va trop vite pour s'arrêter dans la distance restante
    braking_dist = speed * 4   # marge conservative
    if vel_toward < 0 or (dist < braking_dist and vel_toward > dist * 0.3):
        thrust = 0
    else:
        thrust = MAX_THRUST

    return (cp_x, cp_y, thrust)


def compute_reference_time(map_data: dict) -> int:
    """
    Agent omniscient : connaît tous les checkpoints à l'avance, freine
    intelligemment. Pas d'ennemis.
    """
    sim = Simulation(map_data, with_enemies=False)
    timeout = map_data["timeout"]

    for _ in range(timeout * 3):
        state   = sim.get_state()
        cp      = state["checkpoint"]
        actions = [_ref_action(state["pods"][0], cp["x"], cp["y"]),
                   _ref_action(state["pods"][1], cp["x"], cp["y"])]
        _, done, info = sim.step(actions)
        if done:
            if info["finished"]:
                return info["finish_turn"]
            break

    return timeout   # fallback : n'a pas fini


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    base = os.path.dirname(os.path.abspath(__file__))
    dirs = {
        "ingestion": os.path.join(base, "ingestion_program", "maps"),
        "reference": os.path.join(base, "reference_data", "maps"),
        "public":    os.path.join(base, "public_data", "maps"),
    }
    for d in dirs.values():
        os.makedirs(d, exist_ok=True)

    for i in range(1, N_MAPS + 1):
        map_id = f"map_{i:03d}"
        print(f"Génération {map_id}…", end=" ", flush=True)
        data = generate_map(map_id, seed=1000 + i)
        print(f"ref_time={data['reference_time']} tours")

        payload = json.dumps(data, indent=2)

        # Toutes les cartes → ingestion + reference
        for key in ("ingestion", "reference"):
            with open(os.path.join(dirs[key], f"{map_id}.json"), "w") as f:
                f.write(payload)

        # Seulement les N_PUBLIC premières → public
        if i <= N_PUBLIC:
            with open(os.path.join(dirs["public"], f"{map_id}.json"), "w") as f:
                f.write(payload)

    print(f"\n{N_MAPS} cartes générées ({N_PUBLIC} publiques).")


if __name__ == "__main__":
    main()
