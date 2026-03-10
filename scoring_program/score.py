"""
Programme de scoring — Dual Pod Racing Challenge.

Ce script fait TOUT : charge submission.py du participant,
lance la simulation sur les 20 cartes, puis calcule et écrit les scores.

Usage CodaBench :
    python3 score.py <input_dir> <output_dir>
"""

import importlib.util
import json
import os
import sys
import traceback
from pathlib import Path

# Le simulateur est dans le même répertoire
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from simulator import Simulation


# ── Chargement soumission ─────────────────────────────────────────────────────
def load_submission(path: Path):
    spec   = importlib.util.spec_from_file_location("submission", str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not hasattr(module, "get_actions"):
        raise AttributeError("submission.py doit définir get_actions(state)")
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
            return {"map_id": map_id, "finished": False,
                    "checkpoints_reached": sim.checkpoints_reached,
                    "n_checkpoints": sim.n_checkpoints,
                    "finish_turn": None, "error": str(e)}

        if not (isinstance(actions, (list, tuple)) and len(actions) == 2):
            return {"map_id": map_id, "finished": False,
                    "checkpoints_reached": sim.checkpoints_reached,
                    "n_checkpoints": sim.n_checkpoints,
                    "finish_turn": None,
                    "error": f"2 actions requises, reçu : {actions!r}"}

        try:
            actions = [(float(a[0]), float(a[1]), float(a[2])) for a in actions]
        except Exception:
            return {"map_id": map_id, "finished": False,
                    "checkpoints_reached": sim.checkpoints_reached,
                    "n_checkpoints": sim.n_checkpoints,
                    "finish_turn": None,
                    "error": "Chaque action doit être (target_x, target_y, thrust)."}

        _, done, info = sim.step(actions)
        if done:
            return {"map_id": map_id, "finished": info["finished"],
                    "checkpoints_reached": info["checkpoints_reached"],
                    "n_checkpoints": info["n_checkpoints"],
                    "finish_turn": info["finish_turn"], "error": None}

    return {"map_id": map_id, "finished": False,
            "checkpoints_reached": sim.checkpoints_reached,
            "n_checkpoints": sim.n_checkpoints,
            "finish_turn": None, "error": None}


# ── Formule de score ──────────────────────────────────────────────────────────
def map_score(result: dict, ref_time: int, timeout: int) -> float:
    if result.get("error"):
        return 0.0
    if result["finished"] and result["finish_turn"]:
        return min(2.0, ref_time / result["finish_turn"])
    else:
        seuil = min(2.0, ref_time / timeout) * 0.9
        ratio = result["checkpoints_reached"] / max(1, result["n_checkpoints"])
        return ratio * seuil


# ── Point d'entrée ────────────────────────────────────────────────────────────
def score(input_dir: Path, output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    print("=== Dual Pod Racing — Scoring ===")

    # Trouver submission.py
    candidates = [
        input_dir / "res" / "submission.py",
        input_dir / "submission.py",
    ]
    submission_path = next((p for p in candidates if p.exists()), None)
    if submission_path is None:
        _write_error(output_dir,
                     f"submission.py introuvable. Cherché dans : {[str(p) for p in candidates]}")
        return

    print(f"\nSoumission trouvée : {submission_path}")

    try:
        submission = load_submission(submission_path)
    except Exception as e:
        _write_error(output_dir, f"Erreur chargement submission.py : {e}")
        return

    # Trouver les cartes de référence
    ref_candidates = [
        input_dir / "ref" / "maps",
        input_dir / "maps",
    ]
    maps_dir = next((p for p in ref_candidates if p.exists()), None)
    if maps_dir is None:
        _write_error(output_dir, "Dossier maps/ introuvable.")
        return

    map_files = sorted(maps_dir.glob("map_*.json"))
    print(f"{len(map_files)} cartes trouvées dans {maps_dir}\n")

    # Simulation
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
            print(f"Terminée en {result['finish_turn']} tours (réf. {map_data['reference_time']})")
        else:
            print(f"Timeout — {result['checkpoints_reached']}/{result['n_checkpoints']} cp")

    # Calcul des scores
    map_scores = []
    for result in results:
        mf = maps_dir / f"{result['map_id']}.json"
        with open(mf) as f:
            map_data = json.load(f)
        sc = map_score(result, map_data["reference_time"], map_data["timeout"])
        map_scores.append({**result, "score": sc,
                           "ref_time": map_data["reference_time"]})

    global_score = sum(s["score"] for s in map_scores) / len(map_scores)
    print(f"\nScore global : {global_score:.4f}")

    with open(output_dir / "scores.txt", "w") as f:
        f.write(f"Score: {global_score:.6f}\n")

    _write_html(output_dir, global_score, map_scores)
    print("Scoring terminé.")


def _write_error(output_dir: Path, msg: str):
    print(f"ERREUR : {msg}")
    with open(output_dir / "scores.txt", "w") as f:
        f.write("Score: 0.000000\n")
    with open(output_dir / "scores.html", "w") as f:
        f.write(f"<p style='color:red'><b>Erreur :</b> {msg}</p>")


def _write_html(output_dir: Path, global_score: float, map_scores: list):
    rows = ""
    for ms in map_scores:
        status = (f"Terminée en {ms['finish_turn']} tours (réf. {ms['ref_time']})"
                  if ms.get("finished")
                  else f"Timeout — {ms.get('checkpoints_reached',0)}/{ms.get('n_checkpoints',0)} cp")
        rows += (f"<tr><td>{ms['map_id']}</td><td>{ms['score']:.4f}</td>"
                 f"<td>{status}</td></tr>\n")

    with open(output_dir / "scores.html", "w") as f:
        f.write(f"""<!DOCTYPE html><html><head><meta charset='utf-8'>
<style>body{{font-family:sans-serif;padding:1em}}
table{{border-collapse:collapse;width:100%}}
th,td{{border:1px solid #ccc;padding:6px 10px;text-align:left}}
th{{background:#f0f0f0}}</style></head><body>
<h2>Dual Pod Racing</h2>
<p><b>Score global : {global_score:.4f}</b> &nbsp; (1.0 = référence, >1.0 = plus rapide)</p>
<table><tr><th>Carte</th><th>Score</th><th>Statut</th></tr>
{rows}</table></body></html>""")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage : python3 score.py <input_dir> <output_dir>")
        sys.exit(1)
    try:
        score(Path(sys.argv[1]), Path(sys.argv[2]))
    except Exception:
        print(traceback.format_exc())
        sys.exit(1)
