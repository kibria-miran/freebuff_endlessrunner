"""Locomotion: run, crouch, jump, one-way drop, ladders and dodge roll."""
from __future__ import annotations


def _try_ladder(player, game, inp) -> None:
    if player.ladder is not None or player.ladder_lock > 0:
        return
    if not (inp.down("up") or inp.down("down")):
        return
    info = game.level.ladder_info(player.rect())
    if info is None:
        return
    if player.on_ground and inp.down("down") and not inp.down("up"):
        return
    player.ladder = info
    player.x = info["center_x"]
    player.vx = 0.0
    player.vy = 0.0
    player.on_ground = False
    player.crouching = False
    player.on_oneway = False
    player.parry.stop()


def _update_ladder(player, game, inp, dt) -> bool:
    """Returns True while still climbing."""
    info = player.ladder
    if inp.just("jump"):
        player.ladder = None
        player.ladder_lock = 8
        player.jump_buffer = 0
        player.coyote = 0
        player.vy = -430.0
        player.on_ground = False
        player.jump_cut_done = False
        player.audio_play("jump")
        return False
    axis = inp.axis()
    player.vx = 0.0
    player.x += (info["center_x"] - player.x) * 0.4
    climb = (1 if inp.down("up") else 0) - (1 if inp.down("down") else 0)
    if axis != 0:
        player.ladder = None
        player.ladder_lock = 8
        player.facing = 1 if axis > 0 else -1
        player.vx = axis * player.run_speed * 0.7
        player.on_ground = False
        player.crouching = False
        return False
    if climb:
        player.y += climb * player.ladder_speed * dt
    if player.y <= info["top_limit"]:
        player.y = info["top_limit"]
    if player.y >= info["bottom_y"]:
        player.y = info["bottom_y"]
        player.on_ground = True
        if climb >= 0 or not inp.down("up"):
            player.ladder = None
            player.ladder_lock = 4
            return False
    player.noise_radius = 0
    return True


def update_move(player, game, inp, dt) -> None:
    cfg = game.config["player"]
    if player.ladder_lock > 0:
        player.ladder_lock -= 1

    _try_ladder(player, game, inp)
    if player.ladder is not None:
        if _update_ladder(player, game, inp, dt):
            player.jump_buffer = max(0, player.jump_buffer - 1)
            return

    # --- Parry / guard -----------------------------------------------------
    if inp.just("parry"):
        if player.parry.start():
            player.audio_play("parry_std")
    elif player.parry.active:
        player.parry.advance(player, inp.down("parry"))
    if player.parry.active and not inp.down("parry"):
        player.parry.stop()
    guarded = player.parry.phase(player) is not None

    axis = inp.axis() if player.knock_timer <= 0 else 0.0
    if axis != 0 and not guarded:
        player.facing = 1 if axis > 0 else -1

    if inp.just("jump"):
        player.jump_buffer = int(cfg["jump_buffer_frames"])

    want_crouch = inp.down("down") and player.on_ground and player.knock_timer <= 0
    # Drop through a one-way platform with Down + Jump.
    dropped = False
    if (want_crouch and inp.just("jump") and player.on_oneway and player.drop_timer <= 0):
        player.drop_timer = int(cfg["drop_frames"])
        player.jump_buffer = 0
        player.on_ground = False
        player.on_oneway = False
        player.coyote = 0
        player.crouching = False
        player.y += 3.0
        player.vy = 40.0
        dropped = True
        player.audio_play("jump")

    # Jump with coyote time and input buffering.
    if not dropped and player.jump_buffer > 0 and player.knock_timer <= 0 and (player.on_ground or player.coyote > 0):
        player.vy = float(cfg["jump_velocity"])
        player.on_ground = False
        player.coyote = 0
        player.jump_buffer = 0
        player.jump_cut_done = False
        player.crouching = False
        player.parry.stop()
        game.effects.dust(player.x, player.y, 4)
        player.audio_play("jump")

    # Variable jump height: release jump early to cut the rise by 50%.
    if not inp.down("jump") and player.vy < 0 and not player.jump_cut_done and player.ladder is None:
        player.vy *= float(cfg["jump_cut"])
        player.jump_cut_done = True

    player.crouching = want_crouch and player.on_ground and player.knock_timer <= 0

    if player.knock_timer > 0:
        player.knock_timer -= 1
        player.vx *= 0.88
    else:
        speed = float(cfg["crouch_speed"] if player.crouching else cfg["run_speed"])
        if guarded:
            speed *= 0.35
        if not player.on_ground and not player.crouching:
            speed = float(cfg["run_speed"]) * float(cfg["air_control"])
            if guarded:
                speed *= 0.35
        player.vx = axis * speed

    ignore_oneway = player.drop_timer > 0
    if player.drop_timer > 0:
        player.drop_timer -= 1
    apply_physics(player, game, dt, ignore_oneway=ignore_oneway, allow_land_dust=True)

    player.jump_buffer = max(0, player.jump_buffer - 1)


def start_roll(player, game) -> bool:
    cfg = game.config["player"]
    cost = player.roll_cost
    if not player.on_ground or player.ladder is not None:
        return False
    if player.stamina.value + 1e-9 < cost:
        game.add_float(player.x, player.y - 58, "EXHAUSTED", (185, 190, 210))
        return False
    player.stamina.spend(cost)
    player.parry.stop()
    player.attack.cancel()
    player.crouching = False
    player.facing = 1 if player.facing >= 0 else -1
    player.roll_frame = 0
    player.roll_dir = player.facing
    player.set_state("roll")
    game.effects.dust(player.x, player.y, 6)
    player.audio_play("roll")
    return True


def update_roll(player, game, inp, dt) -> None:
    cfg = game.config["player"]
    player.roll_frame += 1
    player.vx = player.roll_dir * float(cfg["roll_speed"])
    player.crouching = False
    apply_physics(player, game, dt, ignore_oneway=False, allow_land_dust=False)
    if player.roll_frame >= int(cfg["roll_frames"]) or player.hit_wall:
        player.vx = 0.0
        player.set_state("move")


def start_stun(player, frames: int, kind: str = "guard_break") -> None:
    player.stun_frames = int(frames)
    player.stun_kind = kind
    player.parry.on_guard_break()
    player.attack.cancel()
    player.vx = 0.0
    player.crouching = False
    player.set_state("stunned")


def update_stunned(player, game, inp, dt) -> None:
    player.vx = 0.0
    apply_physics(player, game, dt, allow_land_dust=False)
    player.stun_frames -= 1
    if player.stun_frames <= 0:
        player.set_state("move")


def apply_physics(player, game, dt: float, ignore_oneway: bool = False,
                  allow_land_dust: bool = False) -> None:
    cfg = game.config["player"]
    was_ground = player.on_ground
    pre_fall_speed = player.vy
    player.vy = min(float(cfg["max_fall"]), player.vy + float(cfg["gravity"]) * dt)
    x, y, on_ground, hit_wall, hit_ceiling, on_oneway = game.level.move_body(
        player.x, player.y, player.body_w, player.body_h, player.vx * dt, player.vy * dt,
        ignore_oneway=ignore_oneway)
    player.x, player.y = x, y
    player.hit_wall = hit_wall
    if hit_wall:
        player.vx = 0.0
    if hit_ceiling and player.vy < 0:
        player.vy = 0.0
    player.on_ground = on_ground
    player.on_oneway = on_oneway
    if on_ground:
        player.vy = 0.0
        player.coyote = int(cfg["coyote_frames"])
        if not was_ground and pre_fall_speed > 220 and allow_land_dust:
            game.effects.dust(player.x, player.y, 5)
    elif player.coyote > 0 and not (hit_ceiling and player.vy == 0):
        player.coyote -= 1
