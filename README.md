# Prince of the Palace

A small endless runner in a Prince of Persia style. Leap over spike traps and glowing chasms, slide under hanging iron gates, and collect palace gems while the night turns to dawn and then to fire.

This is the pygame version. It opens a 960 x 640 game window with animated pixel-style art and small sound effects.

## Run it

You need Python 3 and pygame 2 (tested with pygame 2.6).

```bash
pip install -r requirements.txt
python3 prince_runner.py
```

Or install pygame directly:

```bash
pip install pygame
python3 prince_runner.py
```

The game needs a desktop display. Sound is optional: the game still runs if no audio device is found.

## Controls

| Key | Action |
| --- | --- |
| `Space`, `↑`, or `W` | Jump over spikes and chasms |
| `↓` or `S` | Slide under iron gates |
| `P` or `Esc` | Pause and resume |
| `Space` / `Enter` | Start a run, or run again after a fall |
| `R` | Run again after a fall |
| `Q` | Quit |

## How to play

- **Spikes** and **chasms** must be jumped. You clear them when your feet are above the trap.
- **Iron gates** hang from above. Slide under them. Jumping into a gate hurts.
- **Gems** give +50 points.
- **Hearts** restore one heart. If you already have three hearts, they give +100 points instead.
- You start with three hearts. After a hit you are safe for a moment and blink.
- The run gets faster the farther you go. The palace changes mood as you run: **The Moonlit Palace**, **The Golden Courtyard**, and **The Crimson Gates**.
- Your best score is saved next to the game in `.prince_palace_best`.

## Tips

- A jump clears the traps in the middle of its arc. Jump a little before a trap, not on top of it.
- Gems over a trap trace the safe jump path. The third row of gems needs a full jump.
- Two gems sit under each gate. Slide to collect them.
- After a hit you blink for a moment. Use that moment to get past the trap you touched.
- Watch for a heart floating in a gap after a trap when you have lost a heart.
