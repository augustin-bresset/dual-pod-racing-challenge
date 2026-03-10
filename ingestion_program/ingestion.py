"""
Programme d'ingestion — Dual Pod Racing Challenge.

Lance la simulation sur chaque carte avec le code du participant
et enregistre les résultats dans output/results.json.

Usage CodaBench :
    python3 ingestion.py <input_dir> <output_dir> <program_dir> <ingestion_dir>
"""

import importlib.util
import json
import os
import sys
import traceback
from pathlib import Path

# Le simulateur est dans le même répertoire que ce script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from simulator import Simulation

MAX_TURNS_OVERRIDE = None   # None = utiliser le timeout de la carte


# ── Chargement de la soumission ───────────────────────────────────────────────
def load_submission(path: str):
    spec   = importlib.util.spec_from_file_location("submission", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not hasattr(module, "get_actions"):
        raise AttributeError("submission.py doit définir une fonction get_actions(state)")
    return module


# ── Simulation d'une carte ────────────────────────────────────────────────────
def run_map(submission, map_data: dict) -> dict:
    map_id  = map_data["map_id"]
    timeout = map_data["timeout"]
    sim     = Simulation(map_data, with_enemies=True)

    for _ in range(timeout):
        state = sim.get_state()

        try:
            actions = submission.get_actions(state)
        except Exception as e:
            return {
                "map_id":              map_id,
                "finished":            False,
                "checkpoints_reached": sim.checkpoints_reached,
                "n_checkpoints":       sim.n_checkpoints,
                "finish_turn":         None,
                "error":               f"Exception dans get_actions : {e}",
            }

        # Validation du format
        if not (isinstance(actions, (list, tuple)) and len(actions) == 2):
            return {
                "map_id":              map_id,
                "finished":            False,
                "checkpoints_reached": sim.checkpoints_reached,
                "n_checkpoints":       sim.n_checkpoints,
                "finish_turn":         None,
                "error":               f"get_actions doit retourner une liste de 2 actions, reçu : {actions!r}",
            }

        try:
            actions = [(float(a[0]), float(a[1]), float(a[2])) for a in actions]
        except Exception:
            return {
                "map_id":              map_id,
                "finished":            False,
                "checkpoints_reached": sim.checkpoints_reached,
                "n_checkpoints":       sim.n_checkpoints,
                "finish_turn":         None,
                "error":               "Chaque action doit être (target_x, target_y, thrust).",
            }

        _, done, info = sim.step(actions)

        if done:
            return {
                "map_id":              map_id,
                "finished":            info["finished"],
                "checkpoints_reached": info["checkpoints_reached"],
                "n_checkpoints":       info["n_checkpoints"],
                "finish_turn":         info["finish_turn"],
                "error":               None,
            }

    # Timeout atteint
    return {
        "map_id":              map_id,
        "finished":            False,
        "checkpoints_reached": sim.checkpoints_reached,
        "n_checkpoints":       sim.n_checkpoints,
        "finish_turn":         None,
        "error":               None,
    }


# ── Point d'entrée ────────────────────────────────────────────────────────────
def main(input_dir: Path, output_dir: Path, program_dir: Path, ingestion_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=== Dual Pod Racing — Ingestion ===")

    # Chargement de la soumission
    # CodaBench place le code participant dans program_dir ($program)
    submission_path = program_dir / "submission.py"
    if not submission_path.exists():
        # Fallback : certaines versions placent dans input/res/
        submission_path = input_dir / "res" / "submission.py"
    if not submission_path.exists():
        print(f"ERREUR : submission.py introuvable.")
        print(f"  Cherché dans : {program_dir / 'submission.py'}")
        print(f"  Cherché dans : {input_dir / 'res' / 'submission.py'}")
        print(f"  Contenu de program_dir ({program_dir}) : {list(program_dir.iterdir()) if program_dir.exists() else 'DOSSIER ABSENT'}")
        print(f"  Contenu de input/res ({input_dir / 'res'}) : {list((input_dir / 'res').iterdir()) if (input_dir / 'res').exists() else 'DOSSIER ABSENT'}")
        sys.exit(1)

    try:
        submission = load_submission(str(submission_path))
        print(f"Soumission chargée : {submission_path}")
    except Exception as e:
        print(f"ERREUR lors du chargement de la soumission : {e}")
        sys.exit(1)

    # Chargement des cartes
    maps_dir  = ingestion_dir / "maps"
    map_files = sorted(maps_dir.glob("map_*.json"))
    if not map_files:
        print(f"ERREUR : aucune carte trouvée dans {maps_dir}")
        sys.exit(1)

    print(f"{len(map_files)} cartes à simuler.\n")

    results = []
    for mf in map_files:
        with open(mf) as f:
            map_data = json.load(f)

        print(f"Carte {map_data['map_id']}…", end=" ", flush=True)
        result = run_map(submission, map_data)
        results.append(result)

        if result["error"]:
            print(f"ERREUR — {result['error']}")
        elif result["finished"]:
            print(f"Terminée en {result['finish_turn']} tours "
                  f"(réf. {map_data['reference_time']})")
        else:
            reached = result["checkpoints_reached"]
            total   = result["n_checkpoints"]
            print(f"Timeout — {reached}/{total} checkpoints")

    # Sauvegarde
    out_path = output_dir / "results.json"
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nRésultats écrits dans {out_path}")


if __name__ == "__main__":
    if len(sys.argv) < 5:
        print("Usage : python3 ingestion.py <input> <output> <program> <ingestion>")
        sys.exit(1)

    try:
        main(Path(sys.argv[1]), Path(sys.argv[2]),
             Path(sys.argv[3]), Path(sys.argv[4]))
    except SystemExit:
        raise
    except Exception:
        print(traceback.format_exc())
        sys.exit(1)
