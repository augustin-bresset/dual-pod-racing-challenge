"""
Moteur de simulation 2D pour le challenge Dual Pod Racing.
Physique inspirée de CodinGame Mad Pod Racing.
"""

import math
from typing import List, Tuple, Dict, Any

# ── Constantes ──────────────────────────────────────────────────────────────
POD_RADIUS        = 400
CHECKPOINT_RADIUS = 600
MAX_THRUST        = 200
MAX_ROTATION      = 18      # degrés/tour
FRICTION          = 0.85
MIN_IMPULSE       = 120.0
ARENA_W           = 16000
ARENA_H           = 9000


# ── Détection continue segment → cercle ──────────────────────────────────────
def _segment_hits_circle(ax: float, ay: float,
                         bx: float, by: float,
                         cx: float, cy: float, r: float) -> bool:
    """Vrai si le segment AB passe à moins de r du centre C."""
    dx, dy = bx - ax, by - ay
    fx, fy = ax - cx, ay - cy
    a = dx * dx + dy * dy
    if a < 1e-9:
        return math.sqrt(fx * fx + fy * fy) < r
    b = 2 * (fx * dx + fy * dy)
    c = fx * fx + fy * fy - r * r
    disc = b * b - 4 * a * c
    if disc < 0:
        return False
    disc_sqrt = math.sqrt(disc)
    t1 = (-b - disc_sqrt) / (2 * a)
    t2 = (-b + disc_sqrt) / (2 * a)
    return (0 <= t1 <= 1) or (0 <= t2 <= 1) or (t1 < 0 < 1 < t2)


# ── Pod ──────────────────────────────────────────────────────────────────────
class Pod:
    def __init__(self, x: float, y: float, vx: float = 0.0,
                 vy: float = 0.0, angle: float = 0.0):
        self.x     = float(x)
        self.y     = float(y)
        self.vx    = float(vx)
        self.vy    = float(vy)
        self.angle = float(angle)   # degrés, 0 = droite

    # ── Action ───────────────────────────────────────────────────────────────
    def apply_action(self, target_x: float, target_y: float, thrust: int):
        thrust = max(0, min(MAX_THRUST, int(thrust)))

        dx = target_x - self.x
        dy = target_y - self.y
        if abs(dx) < 1e-9 and abs(dy) < 1e-9:
            desired = self.angle
        else:
            desired = math.degrees(math.atan2(dy, dx))

        diff = (desired - self.angle + 180.0) % 360.0 - 180.0
        diff = max(-MAX_ROTATION, min(MAX_ROTATION, diff))
        self.angle = (self.angle + diff) % 360.0

        rad = math.radians(self.angle)
        self.vx += thrust * math.cos(rad)
        self.vy += thrust * math.sin(rad)

    # ── Mouvement + friction ─────────────────────────────────────────────────
    def move(self):
        self.x  += self.vx
        self.y  += self.vy
        self.vx *= FRICTION
        self.vy *= FRICTION
        # Troncature entière (comme CodinGame)
        self.x  = round(self.x)
        self.y  = round(self.y)
        self.vx = math.trunc(self.vx)
        self.vy = math.trunc(self.vy)

    def distance_to(self, x: float, y: float) -> float:
        return math.sqrt((self.x - x) ** 2 + (self.y - y) ** 2)

    def to_dict(self) -> Dict[str, Any]:
        return {"x": self.x, "y": self.y,
                "vx": self.vx, "vy": self.vy, "angle": self.angle}


# ── Collision élastique ───────────────────────────────────────────────────────
def elastic_collision(p1: Pod, p2: Pod):
    dx = p2.x - p1.x
    dy = p2.y - p1.y
    dist = math.sqrt(dx * dx + dy * dy)
    if dist < 1e-9:
        dx, dy, dist = 1.0, 0.0, 1.0

    nx = dx / dist
    ny = dy / dist

    dot = (p1.vx - p2.vx) * nx + (p1.vy - p2.vy) * ny
    if dot <= 0:
        return  # pods qui s'éloignent

    impulse = max(MIN_IMPULSE, dot)
    p1.vx -= impulse * nx;  p1.vy -= impulse * ny
    p2.vx += impulse * nx;  p2.vy += impulse * ny


def resolve_collisions(pods: List[Pod]):
    n = len(pods)
    for i in range(n):
        for j in range(i + 1, n):
            if pods[i].distance_to(pods[j].x, pods[j].y) < 2 * POD_RADIUS:
                elastic_collision(pods[i], pods[j])


# ── Simulation ────────────────────────────────────────────────────────────────
class Simulation:
    def __init__(self, map_data: Dict[str, Any], with_enemies: bool = True):
        self.map_data          = map_data
        self.checkpoints       = [(cp["x"], cp["y"]) for cp in map_data["checkpoints"]]
        self.n_checkpoints     = len(self.checkpoints)
        self.checkpoint_radius = map_data.get("checkpoint_radius", CHECKPOINT_RADIUS)
        self.timeout           = map_data.get("timeout", 500)
        self.with_enemies      = with_enemies

        s1 = map_data["pod1_start"]
        s2 = map_data["pod2_start"]
        self.pods = [
            Pod(s1["x"], s1["y"], angle=s1.get("angle", 0)),
            Pod(s2["x"], s2["y"], angle=s2.get("angle", 0)),
        ]

        if with_enemies:
            e1 = map_data["enemy1_start"]
            e2 = map_data["enemy2_start"]
            self.enemies = [
                Pod(e1["x"], e1["y"], angle=e1.get("angle", 0)),
                Pod(e2["x"], e2["y"], angle=e2.get("angle", 0)),
            ]
        else:
            self.enemies = []

        self.current_checkpoint   = 0
        self.checkpoints_reached  = 0
        self.turn                 = 0
        self.finished             = False
        self.finish_turn          = None

    # ── État exposé au participant ────────────────────────────────────────────
    def get_state(self) -> Dict[str, Any]:
        idx = min(self.current_checkpoint, self.n_checkpoints - 1)
        cp_x, cp_y = self.checkpoints[idx]
        return {
            "pods":              [p.to_dict() for p in self.pods],
            "enemies":           [e.to_dict() for e in self.enemies],
            "checkpoint":        {"x": cp_x, "y": cp_y,
                                  "radius": self.checkpoint_radius},
            "checkpoint_index":  self.current_checkpoint,
            "checkpoints_total": self.n_checkpoints,
            "turn":              self.turn,
            "timeout":           self.timeout,
        }

    # ── IA ennemie ────────────────────────────────────────────────────────────
    def _enemy_actions(self) -> List[Tuple]:
        return [(self.pods[i].x, self.pods[i].y, MAX_THRUST)
                for i in range(len(self.enemies))]

    # ── Un tour ───────────────────────────────────────────────────────────────
    def step(self, player_actions: List[Tuple]) -> Tuple[Dict, bool, Dict]:
        """
        player_actions : [(tx1,ty1,thrust1), (tx2,ty2,thrust2)]
        Retourne : (state, done, info)
        """
        for i, pod in enumerate(self.pods):
            tx, ty, thrust = player_actions[i]
            pod.apply_action(tx, ty, thrust)

        if self.with_enemies:
            for i, enemy in enumerate(self.enemies):
                tx, ty, thrust = self._enemy_actions()[i]
                enemy.apply_action(tx, ty, thrust)

        # Positions avant mouvement (pour détection de traversée)
        pre_pos = [(pod.x, pod.y) for pod in self.pods]

        all_pods = self.pods + self.enemies
        for pod in all_pods:
            pod.move()

        resolve_collisions(all_pods)

        self.turn += 1

        # Validation checkpoint — détection continue (segment vs cercle)
        cp_x, cp_y = self.checkpoints[self.current_checkpoint]
        for i, pod in enumerate(self.pods):
            if _segment_hits_circle(pre_pos[i][0], pre_pos[i][1],
                                    pod.x, pod.y,
                                    cp_x, cp_y, self.checkpoint_radius):
                self.current_checkpoint  += 1
                self.checkpoints_reached += 1
                if self.current_checkpoint >= self.n_checkpoints:
                    self.finished    = True
                    self.finish_turn = self.turn
                break

        done = self.finished or (self.turn >= self.timeout)
        info = {
            "checkpoints_reached": self.checkpoints_reached,
            "n_checkpoints":       self.n_checkpoints,
            "finished":            self.finished,
            "finish_turn":         self.finish_turn,
            "turn":                self.turn,
        }
        return self.get_state(), done, info
