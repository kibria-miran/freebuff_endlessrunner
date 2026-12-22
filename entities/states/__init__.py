"""Enemy FSM state modules. Each module exposes update(enemy, game, dt)."""
from . import active, alert, approach, dead, hurt, idle, patrol, recovery, stunned, windup

HANDLERS = {
    "idle": idle.update,
    "patrol": patrol.update,
    "alert": alert.update,
    "approach": approach.update,
    "windup": windup.update,
    "active": active.update,
    "recovery": recovery.update,
    "stunned": stunned.update,
    "hurt": hurt.update,
    "dead": dead.update,
}
