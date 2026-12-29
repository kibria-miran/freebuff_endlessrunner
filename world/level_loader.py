"""JSON level parser, stage loader and entity spawner."""
from __future__ import annotations

from pathlib import Path

from core.platform import resource_path
from entities.archer import Archer
from entities.iron_warden import IronWarden
from entities.npc import (Altar, Breakable, Chronicler, CrackedWall, LockedGate, LoreNote,
                          Merchant, RoyalSeal)
from entities.sand_wraith import SandWraith
from entities.shield_bearer import ShieldBearer
from entities.swordsman import Swordsman
from entities.vizier import Vizier
from systems.save_manager import SEAL_COUNT
from world.hazards import Chandelier, Pendulum, SandHand
from world.level import TILE, Level

TILE = 32

ENEMY_CLASSES = {
    "swordsman": Swordsman,
    "archer": Archer,
    "shield_bearer": ShieldBearer,
    "sand_wraith": SandWraith,
    "iron_warden": IronWarden,
    "vizier": Vizier,
}

LEVEL_NAMES = {
    1: "The Sunken Dungeons",
    2: "The Palace Courtyard",
    3: "The Sunken Cloister",
    4: "The Royal Archives",
    5: "The Hourglass Sanctum",
}


def level_path(stage: int) -> Path:
    return resource_path("data", "levels", f"stage_{stage:02d}.json")


def load_level_data(stage: int) -> dict:
    import json
    path = level_path(stage)
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    data.setdefault("stage", stage)
    data.setdefault("name", LEVEL_NAMES.get(stage, f"Stage {stage}"))
    return data


def load_level(stage: int) -> Level:
    return Level(load_level_data(stage))


def player_spawn(level: Level) -> tuple[float, float]:
    for spec in level.entity_specs:
        if spec["type"] == "player":
            return (spec["col"] + 0.5) * TILE, (spec["row"] + 1) * TILE
    return 1.5 * TILE, 15 * TILE


def populate(game, level: Level, seal_base: int | None = None) -> None:
    """Create all entities from level.entity_specs into the GameScene."""
    cfg = game.config
    stage = level.stage
    seal_counter = (stage - 1) * 3 if seal_base is None else seal_base
    for spec in level.entity_specs:
        etype = spec["type"]
        col, row = int(spec["col"]), int(spec["row"])
        x = (col + 0.5) * TILE
        foot_y = (row + 1) * TILE
        center_y = (row + 0.5) * TILE
        facing = spec.get("facing")
        if etype == "player":
            continue
        if etype in ENEMY_CLASSES:
            cls = ENEMY_CLASSES[etype]
            enemy = cls(game, cfg["enemies"][etype], x, foot_y, facing)
            if etype in ("iron_warden", "vizier") and level.arena_bounds is not None:
                enemy.bounds = (float(level.arena_bounds[0]), float(level.arena_bounds[1]))
                enemy.spawn_x, enemy.spawn_y = x, foot_y
            game.enemies.append(enemy)
        elif etype == "altar":
            game.altars.append(Altar(len(game.altars), x, foot_y))
        elif etype == "merchant":
            game.merchants.append(Merchant(x, foot_y, stage))
        elif etype == "chronicler":
            game.chroniclers.append(Chronicler(x, foot_y, stage))
        elif etype == "note":
            game.notes.append(LoreNote(min(4, max(0, stage - 1)), x, foot_y))
        elif etype == "seal":
            sid = seal_counter
            seal_counter += 1
            if sid < SEAL_COUNT and not game.slot["seals"][sid]:
                game.seals.append(RoyalSeal(sid, x, center_y))
        elif etype == "cracked_wall":
            bonus = int(cfg["shards"]["chest_bonus_stage2"]) if stage == 2 else int(cfg["shards"]["cracked_bonus"])
            wall = CrackedWall(x, foot_y, bonus)
            game.blockers.append(wall)
        elif etype == "locked_gate":
            gate = LockedGate(x, foot_y)
            game.blockers.append(gate)
            game.gates.append(gate)
        elif etype == "breakable":
            obj = Breakable(x, foot_y)
            game.blockers.append(obj)
            game.breakables.append(obj)
        elif etype == "pendulum":
            game.pendulums.append(Pendulum(x, center_y, phase_offset=(col * 17) % 120))
        elif etype == "chandelier":
            game.chandeliers.append(Chandelier(x, foot_y))
        elif etype == "sand_hand":
            game.sand_hands.append(SandHand(x, foot_y, summoned=False))
    game.level_seal_total = seal_counter - (stage - 1) * 3
