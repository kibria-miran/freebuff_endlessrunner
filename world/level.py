"""Tile colliders, one-way platforms, ladders, crumbling floors and shadow zones."""
from __future__ import annotations

import math

TILE = 32


class Level:
    def __init__(self, data: dict) -> None:
        self.name: str = data.get("name", "Unknown")
        self.stage: int = int(data.get("stage", 1))
        self.theme: str = data.get("theme", "dungeon")
        self.music: str = data.get("music", "bgm_dungeon")
        self.width: int = int(data["width"])
        self.height: int = int(data["height"])
        self.tile = TILE
        self.grid: list[list[str]] = [list(row.ljust(self.width, ".")) for row in data["tiles"]]
        while len(self.grid) < self.height:
            self.grid.append(["."] * self.width)
        self.shadows: list[tuple[float, float, float, float]] = [tuple(map(float, r)) for r in data.get("shadows", [])]
        self.entity_specs: list[dict] = data.get("entities", [])
        self.crumble_cfg = data.get("crumble_cfg", {"shake": 0.5, "respawn": 3.0})
        self.crumble: dict[tuple[int, int], dict] = {}
        for r in range(self.height):
            for c in range(self.width):
                if self.grid[r][c] == "~":
                    self.crumble[(c, r)] = {"timer": 0.0, "active": True, "respawn": 0.0, "shake": False}
        self.arena_center_x = data.get("arena_center_x")
        self.arena_bounds = tuple(data["arena_bounds"]) if data.get("arena_bounds") else None
        self.exit_x = data.get("exit_x")
        self.total_shards = sum(row.count("^") for row in self.grid)

    @property
    def pixel_width(self) -> int:
        return self.width * TILE

    @property
    def pixel_height(self) -> int:
        return self.height * TILE

    # ---- tile queries ------------------------------------------------------
    def in_bounds(self, c: int, r: int) -> bool:
        return 0 <= c < self.width and 0 <= r < self.height

    def tile_char(self, c: int, r: int) -> str:
        if not self.in_bounds(c, r):
            return "."
        return self.grid[r][c]

    def crumble_active(self, c: int, r: int) -> bool:
        st = self.crumble.get((c, r))
        return True if st is None else bool(st["active"])

    def support_at(self, c: int, r: int, oneway_only: bool = False) -> bool:
        ch = self.tile_char(c, r)
        if ch == "#":
            return not oneway_only
        if ch == "-":
            return True
        if ch == "~":
            return self.crumble_active(c, r)
        return False

    def solid_tile_at(self, px: float, py: float) -> bool:
        c, r = int(px // TILE), int(py // TILE)
        return self.tile_char(c, r) == "#"

    def rect_hits_solid(self, x: float, y: float, w: float, h: float) -> bool:
        c0, c1 = int(math.floor(x / TILE)), int(math.floor((x + w - 0.01) / TILE))
        r0, r1 = int(math.floor(y / TILE)), int(math.floor((y + h - 0.01) / TILE))
        for r in range(max(0, r0), min(self.height - 1, r1) + 1):
            for c in range(max(0, c0), min(self.width - 1, c1) + 1):
                if self.grid[r][c] == "#":
                    return True
        return False

    def hazard_rect(self, rect) -> bool:
        c0, c1 = int(rect.left // TILE), int((rect.right - 0.01) // TILE)
        r0, r1 = int(rect.top // TILE), int((rect.bottom - 0.01) // TILE)
        for r in range(max(0, r0), min(self.height - 1, r1) + 1):
            for c in range(max(0, c0), min(self.width - 1, c1) + 1):
                if self.grid[r][c] == "^":
                    return True
        return False

    def support_tile_below(self, x: float, feet_y: float):
        c = int(x // TILE)
        r = int((feet_y + 4.0) // TILE)
        if self.support_at(c, r):
            return c, r
        return None

    def surface_below(self, x: float, from_y: float):
        c = int(x // TILE)
        if c < 0 or c >= self.width:
            return None
        start = max(0, int(math.floor(from_y / TILE)))
        for r in range(start, self.height):
            if self.support_at(c, r) and r * TILE >= from_y - 4.0:
                if self.grid[r][c] == "^":
                    continue
                return float(r * TILE)
        return None

    def ladder_info(self, rect):
        c0, c1 = int(rect.left // TILE), int((rect.right - 0.01) // TILE)
        r0, r1 = int(rect.top // TILE), int((rect.bottom - 0.01) // TILE)
        options = []
        for r in range(max(0, r0), min(self.height - 1, r1) + 1):
            for c in range(max(0, c0), min(self.width - 1, c1) + 1):
                if self.grid[r][c] == "H":
                    options.append((abs((c + 0.5) * TILE - (rect.left + rect.width / 2)), c, r))
        if not options:
            return None
        _, c, r = min(options)
        top = r
        while top - 1 >= 0 and self.grid[top - 1][c] == "H":
            top -= 1
        bottom = r
        while bottom + 1 < self.height and self.grid[bottom + 1][c] == "H":
            bottom += 1
        return {"col": c, "center_x": (c + 0.5) * TILE, "top_limit": top * TILE - 2.0,
                "bottom_y": (bottom + 1) * TILE, "top_row": top, "bottom_row": bottom}

    # ---- movement ----------------------------------------------------------
    def move_body(self, x: float, y: float, w: float, h: float, dx: float, dy: float,
                  ignore_oneway: bool = False):
        """Move a body (x = center, y = feet). Returns
        (x, y, on_ground, hit_wall, hit_ceiling, on_oneway)."""
        hit_wall = False
        hit_ceiling = False
        on_ground = False
        on_oneway = False
        # Horizontal pass against full solids.
        if dx:
            nx = x + dx
            r0 = int(math.floor((y - h + 0.001) / TILE))
            r1 = int(math.floor((y - 0.001) / TILE))
            if dx > 0:
                c = int(math.floor((nx + w / 2 - 0.001) / TILE))
                if any(self.tile_char(c, r) == "#" for r in range(r0, r1 + 1)):
                    nx = c * TILE - w / 2
                    hit_wall = True
            else:
                c = int(math.floor((nx - w / 2 + 0.001) / TILE))
                if any(self.tile_char(c, r) == "#" for r in range(r0, r1 + 1)):
                    nx = (c + 1) * TILE + w / 2
                    hit_wall = True
            x = nx
        # Vertical pass.
        if dy > 0:
            ny = y + dy
            r = int(math.floor(ny / TILE + 1e-9))
            c0 = int(math.floor((x - w / 2 + 0.001) / TILE))
            c1 = int(math.floor((x + w / 2 - 0.001) / TILE))
            best = ny
            best_kind = None
            for c in range(c0, c1 + 1):
                ch = self.tile_char(c, r)
                if ch == "#":
                    cand = r * TILE
                elif ch == "-" and not ignore_oneway and y <= r * TILE + 2.0:
                    cand = r * TILE
                elif ch == "~" and not ignore_oneway and self.crumble_active(c, r) and y <= r * TILE + 2.0:
                    cand = r * TILE
                else:
                    continue
                if cand < best - 1e-9:
                    best = cand
                    best_kind = "solid" if ch == "#" else "oneway"
                elif abs(cand - best) <= 1e-9 and best_kind == "solid" and ch != "#":
                    pass
            if best_kind is not None and best <= ny + 1e-9:
                ny = best
                on_ground = True
                on_oneway = best_kind == "oneway"
            y = ny
        elif dy < 0:
            ny = y + dy
            top = ny - h
            r = int(math.floor(top / TILE + 1e-9))
            c0 = int(math.floor((x - w / 2 + 0.001) / TILE))
            c1 = int(math.floor((x + w / 2 - 0.001) / TILE))
            if any(self.tile_char(c, r) == "#" for c in range(c0, c1 + 1)):
                ny = (r + 1) * TILE + h
                hit_ceiling = True
            y = ny
        return x, y, on_ground, hit_wall, hit_ceiling, on_oneway

    # ---- crumbling platforms ----------------------------------------------
    def touch_crumble(self, c: int, r: int, game) -> None:
        st = self.crumble.get((c, r))
        if st is None or not st["active"]:
            return
        st["shake"] = True

    def update(self, game, dt: float) -> None:
        cfg = game.config["hazards"]
        shake = float(self.crumble_cfg.get("shake", cfg["crumbling_shake"]))
        respawn_time = float(self.crumble_cfg.get("respawn", cfg["crumbling_respawn"]))
        for (c, r), st in self.crumble.items():
            if not st["active"]:
                st["respawn"] -= dt
                if st["respawn"] <= 0:
                    st["active"] = True
                    st["timer"] = 0.0
                    st["shake"] = False
                continue
            if st["shake"]:
                st["timer"] += dt
                if st["timer"] >= shake:
                    st["active"] = False
                    st["shake"] = False
                    st["respawn"] = respawn_time
                    game.effects.dust((c + 0.5) * TILE, r * TILE + 4, 8, color=(150, 120, 95))
                    game.effects.burst((c + 0.5) * TILE, r * TILE + 8, [(120, 95, 80), (90, 75, 70), (170, 140, 110)],
                                       10, speed=110, life=0.6, size=4, gravity=500)
                    game.audio.play("crumble")
