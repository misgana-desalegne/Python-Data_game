Project launcher and split modules

Files created:
- `game.py` — main game loop and setup
- `constants.py` — configuration values and colors
- `state.py` — shared mutable game state
- `utils.py` — helpers (pathfinding, coordinate conversions)
- `world.py` — map generation and drawing
- `entities.py` — entity classes, projectiles, AI, spawning
- `sprites.py` — character sprite rendering
- `ui.py` — HUD, buttons, floating text, game over UI
- `GameMagicieGemni.py` — small launcher for backward compatibility

Run locally
1. Create/activate your Python environment (conda/venv).
2. Install dependencies:

```powershell
& 'C:\Users\misga\anaconda3\python.exe' -m pip install -r requirements.txt
```

3. Run:

```powershell
& 'C:\Users\misga\anaconda3\python.exe' 'C:\Users\misga\pythonClass\PyGame\GameMagicieGemni.py'
```

Notes
- If you prefer, run `game.py` directly: `python game.py`.
- If the game immediately exits with a message about pygame, install `pygame` into the same Python interpreter used to run the script.
- If you see tracebacks, paste them here and I'll fix them fast.
